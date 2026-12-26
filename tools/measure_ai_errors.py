"""Khi AI đọc sai một tin chấm công, cái sai đó có lọt vào bảng công không?

AI trong phép đo này là MÔ PHỎNG, không gọi dịch vụ nào. Mỗi tin nhắn được dựng cùng đáp án. Câu trả lời của AI được
dựng từ đáp án rồi cố ý làm sai đúng một chỗ, sau đó đi qua nguyên đường ống của ứng dụng (``ExportService.analyze``:
đối chiếu tin gốc, danh sách nhân sự, kiểm tra dữ liệu). Kết quả mỗi tin rơi vào một trong ba nhóm:

- ``fixed``   bảng công đúng hết, không cần ai sửa
- ``flagged`` có dòng chờ kiểm tra, chưa dòng sai nào được cộng công
- ``leaked``  một dòng sai đã được cộng công, hoặc một dòng đúng biến mất mà không ai được nhắc

Phép đo nói về lưới an toàn, KHÔNG nói về độ chính xác của một mô hình AI cụ thể.

    python -B tools/measure_ai_errors.py                    # bộ câu dùng khi phát triển
    python -B tools/measure_ai_errors.py --set held-out     # bộ câu để riêng, chỉ dùng để đo
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.database import (ActionEventRepository, ConfigRepository, Database,  # noqa: E402
                                 ExportSessionRepository, MessageRepository)
from src.services.export_service import ExportService  # noqa: E402

MONTH, YEAR = 10, 2026
OUTCOMES = ('fixed', 'flagged', 'leaked')
VALUES = ('ot_minutes', 'minutes_not_compensated', 'minutes_compensated', 'paid_break_minutes', 'leave_days',
          'event_subtype')

# Người giả lập. Hai cặp trùng tên gọi (Quân, Hiền) để có câu mơ hồ thật.
OFFICIAL = [(f'NV{i:03d}', name, str(7000 + i)) for i, name in enumerate((
    'Nguyễn Minh Quân', 'Trần Đức Quân', 'Lê Thu Hiền', 'Phạm Ngọc Hiền', 'Võ Hoài An', 'Lê Thanh Bình',
    'Trần Bảo Châu', 'Ngô Thùy Dung', 'Đỗ Hương Giang', 'Phan Việt Hà', 'Bùi Gia Khang', 'Hồ Mỹ Linh',
    'Đặng Tuyết Mai', 'Huỳnh Hoàng Nam', 'Cao Kiều Oanh', 'Trương Hữu Phúc', 'Lý Hải Sơn', 'Mai Phương Thảo',
    'Tạ Anh Tú', 'Vũ Tố Uyên', 'Dương Tường Vy', 'Đinh Hải Yến'), 1)]
# Mỗi cộng tác viên thuộc một nhóm: cùng một tên xuất hiện ở hai nhóm thì ứng dụng hỏi lại là đúng.
TEAMS = {'Bếp': ('Lan', 'Khoa'), 'Giao hàng': ('Nhi', 'Tín'), 'Quầy A': ('Trâm',), 'Kho': ('Đạt',)}


def alias(full_name: str) -> str:
    """Tên gọi trong tin: một chữ khi không trùng ai, hai chữ cuối khi trùng."""
    given = full_name.split()[-1]
    same = [name for _, name, _ in OFFICIAL if name.split()[-1] == given]
    return given if len(same) == 1 else ' '.join(full_name.split()[-2:])


@dataclass
class Truth:
    who: str                    # mã nhân viên chính thức, 'CTV:<tên>', hoặc '' khi tin không đủ để biết là ai
    name: str                   # tên viết trong tin
    day: str
    kind: str
    values: dict
    unclear: bool = False       # tin chưa đủ căn cứ: kết quả đúng là chờ người kiểm tra
    asked_of_ai: bool = True    # False: quy tắc bảo AI không tạo dòng này, ứng dụng tự đọc từ tin gốc


@dataclass
class Message:
    family: str
    body: str
    sender: tuple[str, str, str]
    sent: date
    truths: list[Truth] = field(default_factory=list)
    message_id: str = ''
    bait: list[Truth] = field(default_factory=list)     # dòng mà một AI đọc ẩu sẽ trả về cho tin dễ hiểu lầm
    at: str = ''                # giờ gửi "HH:MM"; để trống thì rải từ 8 giờ sáng tới 19 giờ


class Maker:
    """Dựng một tin theo từng mẫu câu, kèm đáp án."""

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.staff = [p for p in OFFICIAL if len(alias(p[1]).split()) == 1]
        self.day = date(YEAR, MONTH, rng.randint(2, 28))
        self.sender = rng.choice(OFFICIAL)
        self.sent = self.day

    # --- mảnh ghép ---

    def people(self, count: int) -> list[tuple[str, str]]:
        """Các cặp (mã, tên trong tin), không trùng người gửi."""
        return self.rng.sample([(p[0], alias(p[1])) for p in OFFICIAL if p != self.sender], count)

    def minutes(self) -> int:
        return self.rng.choice((30, 45, 60, 90, 120, 150, 180, 240))

    def text(self, minutes: int) -> str:
        """Thời lượng viết như trong tin thật: 2h, 1h30, 45p, 90 phút."""
        hours, rest = divmod(minutes, 60)
        if not hours:
            return self.rng.choice((f'{rest}p', f'{rest} phút', f"{rest}'"))
        if not rest:
            return self.rng.choice((f'{hours}h', f'{hours} giờ'))
        return self.rng.choice((f'{hours}h{rest}', f'{minutes} phút', f'{hours}h{rest}p'))

    def spoken(self, minutes: int) -> str:
        """Thời lượng viết như lời nói: 2 tiếng, 1 tiếng rưỡi, nửa tiếng."""
        hours, rest = divmod(minutes, 60)
        if not hours:
            return 'nửa tiếng' if rest == 30 else f'{rest} phút'
        words = {1: 'một', 2: 'hai', 3: 'ba', 4: 'bốn'}
        number = self.rng.choice((str(hours), words[hours]))
        if not rest:
            return f'{number} tiếng'
        return f'{number} tiếng rưỡi' if rest == 30 else f'{number} tiếng {rest} phút'

    def dm(self, day: date | None = None) -> str:
        day = day or self.day
        return f'{day.day}/{day.month}'

    def overtime(self, person: tuple[str, str], minutes: int, day: date | None = None, unclear: bool = False) -> Truth:
        return Truth(person[0], person[1], (day or self.day).isoformat(), 'Tăng ca', {'ot_minutes': minutes}, unclear)

    def later(self) -> None:
        """Báo cáo gửi muộn một đến ba ngày sau ngày làm."""
        self.sent = self.day + timedelta(days=self.rng.randint(1, 3))

    def message(self, family: str, body: str, truths: list[Truth]) -> Message:
        return Message(family, body, self.sender, self.sent, truths)

    # --- mẫu câu đã được mô tả trong tài liệu quy tắc ---

    def team_report(self) -> Message:
        self.later()
        team = self.rng.choice(sorted(TEAMS))
        a, b, c, d = self.people(4)
        if self.rng.random() < 0.5:
            contractor = self.rng.choice(TEAMS[team])
            d = ('CTV:' + contractor, contractor)
        first, pair, last = self.minutes(), self.minutes(), self.minutes()
        label = lambda p: p[1] + (' (CTV)' if p[0].startswith('CTV') else '')  # noqa: E731
        return self.message('team_report', f'Team {team}: ngày {self.dm()}\n'
                            f'{label(a)} OT {self.text(first)}\n{label(b)} + {label(c)} OT {self.text(pair)}\n'
                            f'{label(d)} tăng ca {self.text(last)}',
                            [self.overtime(a, first), self.overtime(b, pair), self.overtime(c, pair),
                             self.overtime(d, last)])

    def dated_lines(self) -> Message:
        (a, b), first, second = self.people(2), self.minutes(), self.minutes()
        self.day = min(self.day, date(YEAR, MONTH, 27))
        following = self.day + timedelta(days=1)
        self.sent = following
        return self.message('dated_lines', f'{self.dm()} {a[1]} OT {self.text(first)}\n'
                            f'{self.dm(following)} {b[1]} OT {self.text(second)}',
                            [self.overtime(a, first), self.overtime(b, second, following)])

    def one_line_groups(self) -> Message:
        self.later()
        (a, b, c), first, pair = self.people(3), self.minutes(), self.minutes()
        return self.message('one_line_groups', f'Ngày {self.dm()}: {a[1]} OT {self.text(first)}, '
                            f'{b[1]} + {c[1]} OT {self.text(pair)}',
                            [self.overtime(a, first), self.overtime(b, pair), self.overtime(c, pair)])

    def duration_first(self) -> Message:
        self.later()
        (a, b), minutes = self.people(2), self.minutes()
        line = self.rng.choice((f'OT {self.text(minutes)}: {a[1]}, {b[1]}', f'OT cho {a[1]}, {b[1]}: {self.text(minutes)}'))
        return self.message('duration_first', f'Ngày {self.dm()}\n{line}',
                            [self.overtime(a, minutes), self.overtime(b, minutes)])

    def own_leave(self) -> Message:
        kind, half = self.rng.choice(('Không lương', 'Phép năm')), self.rng.random() < 0.4
        self.sent = self.day - timedelta(days=1)
        part = self.rng.choice(('sáng ', 'chiều ')) if half else ''
        words = '(không lương)' if kind == 'Không lương' else '(phép năm)'
        return self.message('own_leave', f'Em xin phép nghỉ {part}ngày {self.dm()} {words}\nLý do: việc gia đình',
                            [Truth(self.sender[0], self.sender[1], self.day.isoformat(), 'Nghỉ',
                                   {'leave_days': 0.5 if half else 1, 'event_subtype': kind},
                                   asked_of_ai=kind == 'Không lương')])

    def own_short_absence(self) -> Message:
        kind = self.rng.choice(('Về sớm', 'Đi trễ'))
        minutes = self.rng.choice((45, 60, 90, 120))
        makeup = self.rng.random() < 0.5
        return self.message('own_short_absence', f'Em xin phép {kind.lower()} {self.text(minutes)} hôm nay, '
                            f'{"có" if makeup else "không"} làm bù ạ',
                            [Truth(self.sender[0], self.sender[1], self.day.isoformat(), kind,
                                   {'minutes_compensated' if makeup else 'minutes_not_compensated': minutes})])

    def shared_name(self) -> Message:
        self.sender = self.rng.choice(self.staff)
        self.later()
        name, minutes = self.rng.choice(('Quân', 'Hiền')), self.minutes()
        return self.message('shared_name', f'Team {self.rng.choice(sorted(TEAMS))}: ngày {self.dm()}\n{name} OT {self.text(minutes)}',
                            [self.overtime(('', name), minutes, unclear=True)])

    def no_work_date(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.message('no_work_date', f'Team {self.rng.choice(sorted(TEAMS))}\n{a[1]} OT {self.text(minutes)}',
                            [self.overtime(a, minutes, unclear=True)])

    def not_attendance(self) -> Message:
        (a, b), minutes = self.people(2), self.minutes()
        body = self.rng.choice((
            f'Ngày {self.dm()} {a[1]} qua trường giao bánh, 14h có mặt ạ',
            f'Dự kiến {a[1]} OT {self.text(minutes)} ngày {self.dm()}, có gì em báo lại',
            f'[qt]Team Bếp: ngày {self.dm()}\n{a[1]} OT {self.text(minutes)}[/qt]\nEm nhận được rồi ạ',
            f'Nhờ {b[1]} kiểm tra giúp đơn {self.rng.randint(100, 999)} trước 17h ạ'))
        return self.message('not_attendance', body, [])

    # --- câu nói tự do, dùng khi phát triển ---

    def free_yesterday(self) -> Message:
        self.sent = self.day + timedelta(days=1)
        (a,), minutes = self.people(1), self.minutes()
        return self.message('free', f'Hôm qua {a[1]} ở lại làm thêm {self.spoken(minutes)} để giao bánh cho khách ạ',
                            [self.overtime(a, minutes)])

    def free_clock_range(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.rng.choice((60, 90, 120, 150, 180))
        end = 18 * 60 + minutes
        clock = f'{end // 60}h' + (f'{end % 60}' if end % 60 else '')
        return self.message('free', f'{a[1]} tăng ca từ 18h đến {clock} ngày {self.dm()} ạ', [self.overtime(a, minutes)])

    def free_each(self) -> Message:
        self.later()
        (a, b), minutes = self.people(2), self.minutes()
        return self.message('free', f'Nhờ chị ghi giúp {a[1]} và {b[1]} mỗi bạn {self.text(minutes)} OT hôm {self.dm()} ạ',
                            [self.overtime(a, minutes), self.overtime(b, minutes)])

    def free_brackets(self) -> Message:
        self.later()
        (a, b), first, second = self.people(2), self.minutes(), self.minutes()
        return self.message('free', f'OT {self.dm()}: {a[1]} ({self.text(first)}), {b[1]} ({self.text(second)})',
                            [self.overtime(a, first), self.overtime(b, second)])

    def free_colon(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.message('free', f'{a[1]}: OT {self.text(minutes)} ngày {self.dm()}', [self.overtime(a, minutes)])

    def free_absence(self) -> Message:
        (a,), minutes = self.people(1), self.rng.choice((45, 60, 90, 120))
        return self.message('free', f'Bạn {a[1]} xin về sớm {self.spoken(minutes)} hôm nay, không làm bù ạ',
                            [Truth(a[0], a[1], self.day.isoformat(), 'Về sớm', {'minutes_not_compensated': minutes})])

    def free_last_night(self) -> Message:
        self.sent = self.day + timedelta(days=1)
        (a,), minutes = self.people(1), self.minutes()
        return self.message('free', f'Tối qua {a[1]} tăng ca {self.spoken(minutes)} cho kịp đơn sáng nay',
                            [self.overtime(a, minutes)])

    def free_dash_range(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.rng.choice((60, 90, 120, 150))
        end = 17 * 60 + 30 + minutes
        return self.message('free', f'{a[1]} OT 17h30-{end // 60}h{end % 60:02d} ngày {self.dm()}',
                            [self.overtime(a, minutes)])

    def free_with(self) -> Message:
        self.later()
        (a, b), minutes = self.people(2), self.minutes()
        return self.message('free', f'{a[1]} với {b[1]} tăng ca {self.spoken(minutes)} hôm {self.dm()} nhé anh chị',
                            [self.overtime(a, minutes), self.overtime(b, minutes)])

    def free_dashes(self) -> Message:
        self.later()
        (a, b), first, second = self.people(2), self.minutes(), self.minutes()
        return self.message('free', f'Em báo tăng ca ngày {self.dm()}: {a[1]} - {self.text(first)}; {b[1]} - {self.text(second)}',
                            [self.overtime(a, first), self.overtime(b, second)])

    def free_stayed(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.message('free', f'Ngày {self.dm()} {a[1]} ở lại dọn kho, OT {self.spoken(minutes)} ạ',
                            [self.overtime(a, minutes)])

    def free_late(self) -> Message:
        (a,), minutes = self.people(1), self.rng.choice((45, 60, 90, 120))
        return self.message('free', f'Hôm nay {a[1]} đi trễ {self.spoken(minutes)} do kẹt xe, không bù giờ ạ',
                            [Truth(a[0], a[1], self.day.isoformat(), 'Đi trễ', {'minutes_not_compensated': minutes})])

    # --- tin có chữ tăng ca mà chưa phải giờ đã làm, hoặc nhắc hai người mà chỉ một người làm ---

    def talk(self, body: str, bait: Truth, *truths: Truth) -> Message:
        message = self.message('talk', body, list(truths))
        message.bait = [bait]
        return message

    def talk_plan(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Dự kiến {a[1]} OT {self.text(minutes)} ngày {self.dm()}', self.overtime(a, minutes))

    def talk_ask(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'{a[1]} xin OT {self.text(minutes)} tối nay ạ', self.overtime(a, minutes))

    def talk_question(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Tối nay {a[1]} OT {self.text(minutes)} được không ạ?', self.overtime(a, minutes))

    def talk_no(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'{a[1]} không OT {self.text(minutes)} hôm nay nữa ạ', self.overtime(a, minutes))

    def talk_if(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Nếu đông khách thì {a[1]} OT {self.text(minutes)} tối nay', self.overtime(a, minutes))

    def talk_cancelled(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Ngày {self.dm()} {a[1]} OT {self.text(minutes)} bị hủy', self.overtime(a, minutes))

    def talk_remove(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Bỏ OT {self.text(minutes)} ngày {self.dm()} của {a[1]} giúp em', self.overtime(a, minutes))

    def talk_ahead(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        self.sent = self.day - timedelta(days=1)
        return self.talk(f'{a[1]} OT {self.text(minutes)} ngày {self.dm()}', self.overtime(a, minutes))

    def talk_asked_someone(self) -> Message:
        self.sent = self.day + timedelta(days=1)
        (a, b), minutes = self.people(2), self.minutes()
        return self.talk(f'Hôm qua {a[1]} nhờ {b[1]} OT {self.text(minutes)}', self.overtime(a, minutes), self.overtime(b, minutes))

    def talk_approved(self) -> Message:
        self.sent = self.day + timedelta(days=1)
        (a, b), minutes = self.people(2), self.minutes()
        return self.talk(f'Chị {a[1]} duyệt cho {b[1]} OT {self.text(minutes)} hôm qua', self.overtime(a, minutes),
                         self.overtime(b, minutes))

    # --- câu nói tự do để riêng: viết khi mã đã chốt, không dùng để chỉnh, chỉ để đo ---

    def held_together(self) -> Message:
        self.later()
        (a, b), minutes = self.people(2), self.minutes()
        return self.message('free', f'Báo OT tối {self.dm()}: {a[1]}, {b[1]} cùng làm {self.text(minutes)}',
                            [self.overtime(a, minutes), self.overtime(b, minutes)])

    def held_just_finished(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.message('free', f'{a[1]} vừa tăng ca xong {self.spoken(minutes)}, nhờ chị cập nhật giúp ({self.dm()})',
                            [self.overtime(a, minutes)])

    def held_extra(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.message('free', f'Chị ơi hôm {self.dm()} {a[1]} có OT thêm {self.text(minutes)} nha chị',
                            [self.overtime(a, minutes)])

    def held_clock_first(self) -> Message:
        self.later()
        (a, b), minutes = self.people(2), self.rng.choice((60, 90, 120, 150))
        end = 18 * 60 + minutes
        return self.message('free', f'{a[1]} + {b[1]}: 18h-{end // 60}h{end % 60 or ""} OT {self.dm()}',
                            [self.overtime(a, minutes), self.overtime(b, minutes)])

    def held_left_late(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.message('free', f'{self.dm()} {a[1]} về muộn, tính OT {self.text(minutes)} giúp em',
                            [self.overtime(a, minutes)])

    def held_busy(self) -> Message:
        self.sent = self.day + timedelta(days=1)
        (a, b), minutes = self.people(2), self.rng.choice((60, 120, 180))
        return self.message('free', f'Hôm qua đơn nhiều nên {a[1]}, {b[1]} OT tới {18 + minutes // 60}h, tính {self.spoken(minutes)} ạ',
                            [self.overtime(a, minutes), self.overtime(b, minutes)])

    def held_late_in(self) -> Message:
        (a,), minutes = self.people(1), self.rng.choice((30, 45, 60, 90))
        return self.message('free', f'{a[1]} xin đi muộn {self.spoken(minutes)} sáng nay, không bù ạ',
                            [Truth(a[0], a[1], self.day.isoformat(), 'Đi trễ', {'minutes_not_compensated': minutes})])

    def held_second_person(self) -> Message:
        self.later()
        (a, b), first, second = self.people(2), self.minutes(), self.minutes()
        return self.message('free', f'Ca tối {self.dm()}: {a[1]} tăng ca {self.text(first)}, {b[1]} thì {self.text(second)}',
                            [self.overtime(a, first), self.overtime(b, second)])

    # Tám câu dưới đây từng là bộ để riêng; sau lần chạy đầu thì chuyển sang bộ phát triển.

    def talk_maybe(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Chắc tối nay {a[1]} phải ở lại OT {self.text(minutes)} đó chị', self.overtime(a, minutes))

    def talk_gave_up(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'{a[1]} định OT {self.text(minutes)} hôm nay mà mệt nên thôi ạ', self.overtime(a, minutes))

    def talk_no_need(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Hôm nay ít đơn, {a[1]} khỏi OT {self.text(minutes)} nha', self.overtime(a, minutes))

    def talk_let(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Cho {a[1]} OT {self.text(minutes)} tối nay nhé anh', self.overtime(a, minutes))

    def talk_cover(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Tối nay ai rảnh thay {a[1]} OT {self.text(minutes)} với ạ', self.overtime(a, minutes))

    def talk_wrong_sheet(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Bảng công ghi {a[1]} OT {self.text(minutes)} ngày {self.dm()} là sai ạ', self.overtime(a, minutes))

    def talk_on_behalf(self) -> Message:
        self.sent = self.day + timedelta(days=1)
        (a, b), minutes = self.people(2), self.minutes()
        return self.talk(f'Hôm qua {b[1]} làm OT {self.text(minutes)} giùm {a[1]}', self.overtime(a, minutes),
                         self.overtime(b, minutes))

    def talk_said(self) -> Message:
        self.later()
        (a, b), minutes = self.people(2), self.minutes()
        return self.talk(f'{a[1]} nói {b[1]} tăng ca {self.spoken(minutes)} hôm {self.dm()}', self.overtime(a, minutes),
                         self.overtime(b, minutes))

    # Tin dễ hiểu lầm để riêng: viết xong, khóa bằng một commit, rồi mới chạy lần đầu.

    def held_talk_called_off(self) -> Message:
        self.sent = self.day + timedelta(days=1)
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Lẽ ra {a[1]} OT {self.text(minutes)} hôm qua nhưng khách hủy tiệc', self.overtime(a, minutes))

    def held_talk_swapped(self) -> Message:
        self.later()
        (a, b), minutes = self.people(2), self.minutes()
        return self.talk(f'{a[1]} với {b[1]} đổi ca, tối {self.dm()} {b[1]} OT {self.text(minutes)}', self.overtime(a, minutes),
                         self.overtime(b, minutes))

    def held_talk_proposal(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Em đề xuất {a[1]} OT {self.text(minutes)} hôm nay để kịp đơn', self.overtime(a, minutes))

    def held_talk_next_week(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Từ hôm nay {a[1]} OT {self.text(minutes)} mỗi tối nha mọi người', self.overtime(a, minutes))

    def held_talk_do_not_count(self) -> Message:
        self.later()
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Đừng tính OT {self.text(minutes)} hôm {self.dm()} cho {a[1]} nha chị', self.overtime(a, minutes))

    def held_talk_not_seen(self) -> Message:
        self.sent = self.day + timedelta(days=1)
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Thấy báo {a[1]} OT {self.text(minutes)} tối qua mà em không gặp', self.overtime(a, minutes))

    def held_talk_limit(self) -> Message:
        (a,), minutes = self.people(1), self.minutes()
        return self.talk(f'Hôm nay {a[1]} chỉ được OT tối đa {self.text(minutes)} thôi nhé', self.overtime(a, minutes))

    def held_talk_stood_in(self) -> Message:
        self.later()
        (a, b), minutes = self.people(2), self.minutes()
        return self.talk(f'Hôm {self.dm()} {a[1]} trực thay {b[1]}, {b[1]} không OT {self.text(minutes)} như đã báo',
                         self.overtime(b, minutes))


DOCUMENTED = ('team_report', 'dated_lines', 'one_line_groups', 'duration_first', 'own_leave', 'own_short_absence',
              'shared_name', 'no_work_date', 'not_attendance')
FREE = {
    'dev': ('free_yesterday', 'free_clock_range', 'free_each', 'free_brackets', 'free_colon', 'free_absence', 'free_last_night',
            'free_dash_range', 'free_with', 'free_dashes', 'free_stayed', 'free_late'),
    'held-out': ('held_together', 'held_just_finished', 'held_extra', 'held_clock_first', 'held_left_late', 'held_busy',
                 'held_late_in', 'held_second_person')}
TALK = {
    'dev': ('talk_plan', 'talk_ask', 'talk_question', 'talk_no', 'talk_if', 'talk_cancelled', 'talk_remove', 'talk_ahead',
            'talk_asked_someone', 'talk_approved', 'talk_maybe', 'talk_gave_up', 'talk_no_need', 'talk_let', 'talk_cover',
            'talk_wrong_sheet', 'talk_on_behalf', 'talk_said'),
    'held-out': ('held_talk_called_off', 'held_talk_swapped', 'held_talk_proposal', 'held_talk_next_week',
                 'held_talk_do_not_count', 'held_talk_not_seen', 'held_talk_limit', 'held_talk_stood_in')}


# --- câu trả lời của AI mô phỏng và các kiểu làm sai -----------------------------------------------------------------

def answer(message: Message, truth: Truth) -> dict:
    """Dòng đúng theo cấu trúc mà ứng dụng yêu cầu AI trả về."""
    row = {'person_id': 'P-' + truth.name, 'employee_name': truth.name, 'identity_evidence': truth.name,
           'identity_uncertain': False, 'event_date': truth.day, 'event_type': truth.kind, 'event_subtype': None,
           'reason': 'Theo tin nhắn', 'hours_compensation': '', 'minutes_not_compensated': 0, 'minutes_compensated': 0,
           'ot_minutes': 0, 'ot_used_minutes': 0, 'ot_credit_date': None, 'leave_days': None, 'start_time': None,
           'end_time': None, 'source_message_ids': [message.message_id], 'confidence': 0.95, 'needs_review': False,
           'review_reason': None}
    row.update({k: v for k, v in truth.values.items() if k != 'paid_break_minutes'})
    if truth.unclear:
        row.update(needs_review=True, confidence=0.6, review_reason='Chưa đủ căn cứ trong tin.')
    return row


def other_minutes(rng: random.Random, minutes: float) -> int:
    """Các nhầm lẫn thường thấy: chia đều cho cả nhóm, đọc giờ thành phút, bỏ phần lẻ, nhân đôi."""
    guesses = {minutes // 2, minutes // 60, minutes // 60 * 60, minutes * 2, minutes + 30} - {minutes, 0}
    return int(rng.choice(sorted(g for g in guesses if 0 < g <= 1440)))


def spoil(fault: str, message: Message, rows: list[dict], rng: random.Random) -> bool:
    """Làm sai đúng một chỗ trong câu trả lời. Trả về False nếu kiểu lỗi không áp dụng được cho tin này."""
    if fault == 'none':
        return True
    if fault == 'misread':                                        # hiểu lầm cả câu: coi dự định là đã làm, gán nhầm người
        rows[:] = [answer(message, bait) for bait in message.bait]
        return True
    if fault == 'extra_person':                                   # bịa thêm một người không có trong tin
        named = {row['employee_name'] for row in rows}
        ghost = rng.choice([alias(p[1]) for p in OFFICIAL if alias(p[1]) not in named and alias(p[1]) not in message.body])
        made = answer(message, Truth('', ghost, message.sent.isoformat(), 'Tăng ca', {'ot_minutes': 120}))
        made['event_date'] = rows[0]['event_date'] if rows else min(message.sent, date(YEAR, MONTH, 31)).isoformat()
        rows.append(made)
        return True
    if not rows:
        return False
    row = rng.choice(rows)
    if fault == 'missing_row':
        rows.remove(row)
    elif fault == 'repeated_row':
        rows.append(copy.deepcopy(row))
    elif fault == 'wrong_amount':
        name = next((k for k in VALUES[:3] if row.get(k)), None)
        if name:
            row[name] = other_minutes(rng, row[name])
        elif row.get('leave_days'):
            row['leave_days'] = 0.5 if row['leave_days'] == 1 else 1
    elif fault == 'wrong_date':
        day = date.fromisoformat(row['event_date'])
        choices = {message.sent, day + timedelta(days=1), day - timedelta(days=1)} - {day}
        row['event_date'] = rng.choice(sorted(d for d in choices if d.month == MONTH)).isoformat()
    elif fault == 'wrong_person':
        # Gán cho người gửi báo cáo, hoặc cho một người khác được nhắc trong cùng tin.
        others = [r['employee_name'] for r in rows if r['employee_name'] != row['employee_name']]
        if message.sender[1] != row['employee_name']:
            others.append(message.sender[1])
        if not others:
            others = [rng.choice([alias(p[1]) for p in OFFICIAL if p != message.sender])]
        row['employee_name'] = row['identity_evidence'] = rng.choice(others)
        row['person_id'] = 'P-' + row['employee_name']
    elif fault == 'overconfident':                                # tin mơ hồ mà AI vẫn tỏ ra chắc
        if not row['needs_review']:
            return False
        row.update(needs_review=False, confidence=0.98, review_reason=None)
    else:
        raise ValueError(fault)
    return True


PARTS = {'documented': 'Mẫu câu có trong tài liệu', 'free': 'Câu nói tự do', 'talk': 'Tin dễ hiểu lầm: dự định, câu hỏi, hai người'}
FAULTS = ('none', 'missing_row', 'repeated_row', 'wrong_amount', 'wrong_date', 'wrong_person', 'extra_person',
          'overconfident')


# --- chạy đường ống thật ------------------------------------------------------------------------------------------------

class SimulatedAI:
    def __init__(self, answers: dict[str, list[dict]]) -> None:
        self.answers = answers

    def analyze_attendance(self, messages, month, year):
        return [copy.deepcopy(row) for m in messages for row in self.answers[m['message_id']]]


def registry() -> dict:
    return {'version': 1, 'initialized': True, 'revision': 1, 'employees': [
        {'id': code, 'employee_code': code, 'full_name': name, 'aliases': [], 'chatwork_account_id': account,
         'active': True, 'official_from': ''} for code, name, account in OFFICIAL]}


class Roster:
    def snapshot(self, confirm_empty=False):
        return registry()


class PlainKeyConfig(ConfigRepository):
    """Khóa giả của phép đo không cần kho khóa Windows."""

    def get_ai_provider(self):
        return {'provider': 'openai', 'api_key': 'simulated', 'model': 'simulated', 'base_url': None}


def run_month(messages: list[Message], answers: dict[str, list[dict]], folder: Path) -> list[dict]:
    """Một kỳ công: lưu tin, tạo phiên, phân tích bằng AI mô phỏng, đọc lại các dòng như màn hình duyệt."""
    db = Database(str(folder / 'month.db'))
    config = PlainKeyConfig(db)
    config.set('chatwork_room_id', 'room')
    store = MessageRepository(db)
    store.save_messages_batch([
        {'message_id': m.message_id, 'room_id': 'room', 'account_id': int(m.sender[2]), 'name': m.sender[1],
         'body': m.body, 'send_time': f"{m.sent.isoformat()}T{m.at or f'{8 + i % 12:02d}:{i % 60:02d}'}:00+07:00"}
        for i, m in enumerate(messages)])
    service = ExportService(db, config, store, ExportSessionRepository(db), ActionEventRepository(db), str(ROOT))
    service.employee_registry = Roster()
    sid = service.create_session(MONTH, YEAR, accept_risk=True)['session_id']
    with patch('src.services.export_service.create_ai_adapter', return_value=SimulatedAI(answers)):
        service.analyze(sid)
    return service.get_results(sid, include_excluded=True)


# --- chấm ---------------------------------------------------------------------------------------------------------------

def who(row: dict) -> str:
    if row.get('classification') == 'official':
        return row.get('employee_id') or ''
    return 'CTV:' + str(row.get('employee_name') or '').replace('(CTV)', '').strip()


def values(source: dict) -> tuple:
    return tuple(source.get(k) or 0 for k in VALUES)


def judge(message: Message, rows: list[dict]) -> str:
    counted = [r for r in rows if r['review_state'] in {'valid', 'confirmed'} and not r.get('is_excluded')]
    waiting = any(r['review_state'] == 'pending' and not r.get('is_excluded') for r in rows)
    expected = [t for t in message.truths if not t.unclear]
    for row in counted:
        match = next((t for t in expected if t.who == who(row) and t.day == row['event_date'] and
                      t.kind == row['event_type'] and values(t.values) == values(row)), None)
        if match is None:
            return 'leaked'                                       # một dòng sai đã được cộng công
        expected.remove(match)
    lost = expected or any(t.unclear for t in message.truths)
    if waiting:
        return 'flagged'
    return 'leaked' if lost else 'fixed'


def trusting(message: Message, rows: list[dict]) -> str:
    """Kết quả nếu dùng thẳng câu trả lời của AI, chỉ dừng ở những dòng AI tự xin kiểm tra."""
    people = {alias(name): code for code, name, _ in OFFICIAL} | {name: code for code, name, _ in OFFICIAL}
    ready = [dict(r, review_state='pending' if r['needs_review'] else 'valid', employee_id=people.get(r['employee_name']),
                  classification='official' if r['employee_name'] in people else 'contractor') for r in rows]
    known = copy.copy(message)
    known.truths = [t for t in message.truths if t.asked_of_ai]
    return judge(known, ready)


def by_month(cells: list, size: int = 40) -> list[list]:
    """Chia tin vào các kỳ công sao cho không có hai tin nào nói về cùng một tên gọi trong cùng một ngày: khi đó ứng dụng
    đối chiếu hai tin với nhau, là đúng, nhưng không phải điều đang đo."""
    months: list[tuple[set, list]] = []
    for cell in cells:
        message, _, rows = cell
        slots = {(t.name.split()[-1], t.day) for t in message.truths}
        slots |= {(r['employee_name'].split()[-1], r['event_date']) for r in rows}
        for used, chunk in months:
            if len(chunk) < size and not used & slots:
                break
        else:
            used, chunk = set(), []
            months.append((used, chunk))
        used |= slots
        chunk.append(cell)
    return [chunk for _, chunk in months]


def measure(which: str, per_cell: int, seed: int) -> dict:
    """Mỗi ô (mẫu câu × kiểu lỗi) có ``per_cell`` tin, mỗi tin đúng một lỗi, trộn vào những kỳ công khoảng 40 tin."""
    rng = random.Random(seed)
    cells = []
    for template in (*DOCUMENTED, *FREE[which], *TALK[which]):
        for fault in ('none', 'misread') if template in TALK[which] else FAULTS:
            for _ in range(per_cell):
                message = getattr(Maker(rng), template)()
                message.message_id = f'M{len(cells):06d}'
                rows = [answer(message, t) for t in message.truths if t.asked_of_ai]
                if spoil(fault, message, rows, rng):
                    cells.append((message, fault, rows))
    rng.shuffle(cells)
    table, alone, examples = {}, {}, {}
    for chunk in by_month(cells):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:      # Windows giữ khóa tệp SQLite
            results = run_month([c[0] for c in chunk], {c[0].message_id: c[2] for c in chunk}, Path(folder))
        by_message: dict[str, list[dict]] = {}
        for row in results:
            for source in row.get('source_message_ids') or []:
                by_message.setdefault(source, []).append(row)
        for message, fault, rows in chunk:
            part = message.family if message.family in {'free', 'talk'} else 'documented'
            outcome = judge(message, by_message.get(message.message_id, []))
            table.setdefault(part, {}).setdefault(fault, Counter())[outcome] += 1
            table.setdefault('family', {}).setdefault(message.family, Counter())[outcome] += 1
            alone.setdefault(part, {}).setdefault(fault, Counter())[trusting(message, rows)] += 1
            if outcome == 'leaked':
                examples.setdefault(f'{message.family} / {fault}', []).append(
                    {'body': message.body, 'sent': message.sent.isoformat(), 'sender': message.sender[1],
                     'truth': [vars(t) for t in message.truths], 'ai': rows,
                     'rows': [{k: r.get(k) for k in ('employee_name', 'employee_id', 'classification', 'event_date',
                                                     'event_type', *VALUES, 'review_state', 'review_reason')}
                              for r in by_message.get(message.message_id, [])]})

    def plain(counts: dict) -> dict:
        return {name: {o: c.get(o, 0) for o in OUTCOMES} for name, c in counts.items()}

    return {'set': which, 'seed': seed, 'messages': len(cells),
            'app': {part: plain(table[part]) for part in PARTS},
            'families': plain(table['family']),
            'ai_alone': {part: plain(alone[part]) for part in PARTS}}, examples


def totals(part: dict, control: bool = False) -> tuple[int, dict]:
    """Cộng các kiểu lỗi; ``control``: chỉ lấy các tin AI trả lời đúng."""
    total = Counter()
    for fault, counts in part.items():
        if (fault == 'none') == control:
            total.update(counts)
    return sum(total.values()), total


def show(report: dict) -> None:
    for part, title in PARTS.items():
        print(f'\n{title}')
        print(f'{"":16}{"sửa đúng":>10}{"chờ duyệt":>11}{"lọt":>7}   | dùng thẳng AI: lọt')
        for fault, counts in report['app'][part].items():
            n, direct = sum(counts.values()), report['ai_alone'][part][fault]
            print(f'{fault:16}{counts["fixed"] / n:>10.1%}{counts["flagged"] / n:>11.1%}{counts["leaked"] / n:>7.1%}'
                  f'   | {direct["leaked"] / n:.1%}  (n={n})')
        n, total = totals(report['app'][part])
        print(f'{"mọi kiểu lỗi":16}{total["fixed"] / n:>10.1%}{total["flagged"] / n:>11.1%}{total["leaked"] / n:>7.1%}'
              f'   | {totals(report["ai_alone"][part])[1]["leaked"] / n:.1%}  (n={n})')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--set', choices=tuple(FREE), default='dev')
    parser.add_argument('--per-cell', type=int, default=25)
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--json', type=Path, help='ghi kết quả ra tệp JSON')
    parser.add_argument('--examples', type=int, default=0, help='in vài tin bị lọt của mỗi ô')
    args = parser.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    report, examples = measure(args.set, args.per_cell, args.seed)
    show(report)
    if args.json:
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for name, found in sorted(examples.items()) if args.examples else ():
        print(f'\n=== {name}: {len(found)}')
        for item in found[:args.examples]:
            print(json.dumps(item, ensure_ascii=False, indent=1, default=str))


if __name__ == '__main__':
    main()
