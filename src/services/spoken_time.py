"""Viết lại thời lượng và ngày nói miệng thành dạng gọn mà bộ đọc tin hiểu: ``2 tiếng rưỡi`` -> ``2h30``,
``hôm nay (14.10)`` -> ``ngày 14/10``.

Chỉ đổi cách viết, không đoán: cụm nào không chắc là thời lượng hay ngày làm thì để nguyên cho người kiểm tra.
"""
import re
from datetime import date, timedelta

WORDS = {'một': 1, 'hai': 2, 'ba': 3, 'bốn': 4, 'năm': 5, 'sáu': 6, 'bảy': 7, 'tám': 8}
_NUMBER = r'(?P<number>\d{1,2}(?:[.,]\d+)?|' + '|'.join(WORDS) + r')'
_OT = r'(?:OT|tăng\s+ca|làm\s+thêm)'
_FLAGS = re.IGNORECASE

HALF_HOUR = re.compile(r'(?<!\w)nửa\s+(?:tiếng|giờ)(?!\w)', _FLAGS)
AND_A_HALF = re.compile(rf'(?<!\w){_NUMBER}\s*(?:tiếng|giờ|h)\s+rưỡi(?!\w)', _FLAGS)
HOURS_MINUTES = re.compile(rf'(?<!\w){_NUMBER}\s*tiếng\s+(?P<minutes>\d{{1,2}})\s*(?:phút|ph|p)?(?![\w/])', _FLAGS)
# "2 tiếng Anh" là môn học, không phải hai giờ.
HOURS = re.compile(rf'(?<!\w){_NUMBER}\s*tiếng(?!\s+(?-i:Anh|Việt|Trung|Nhật|Hàn|Pháp))(?!\w)', _FLAGS)
# "2h 30p", "2 h 30", "2h và 30 phút" là một thời lượng. Không có chữ "phút" thì chỉ nhận 15, 30, 45 ở cuối vế câu,
# để "OT 2h 12 đơn" không thành 2 giờ 12 phút.
SPLIT_MINUTES = re.compile(r'(?<![\w/:])(?P<number>\d{1,2})\s*(?:h|giờ)(?:\s+(?:và\s+)?(?P<minutes>\d{1,2})\s*(?:phút|ph|p)(?!\w)'
                           r'|\s+(?P<bare>15|30|45)(?=\s*(?:$|[,;.)])))', _FLAGS)
WORD_HOURS_AFTER_OT = re.compile(rf'(?P<verb>{_OT})\s+(?P<number>{"|".join(WORDS)})\s+giờ(?!\w)', _FLAGS)
_CLOCK = r'(?P<{0}h>\d{{1,2}})\s*(?:h|giờ|:)\s*(?P<{0}m>\d{{2}})?'
CLOCK_RANGE = re.compile(r'(?:(?<!\w)từ\s+)?(?<![\w/:])' + _CLOCK.format('a') +
                         r'\s*(?:-|–|—|->|→|đến|tới)\s*' + _CLOCK.format('b') + r'(?![\w/])', _FLAGS)


def _hours(match):
    raw = match['number'].casefold()
    return float(WORDS[raw]) if raw in WORDS else float(raw.replace(',', '.'))


def _compact(minutes):
    hours, rest = divmod(int(minutes), 60)
    return f'{hours}h{rest:02d}' if hours and rest else f'{hours}h' if hours else f'{rest} phút'


def _whole(match, extra):
    """Giờ lẻ như ``2,5 tiếng 30`` là câu mâu thuẫn: giữ nguyên."""
    hours = _hours(match)
    return _compact(hours * 60 + extra) if hours.is_integer() and extra < 60 else match[0]


def _range(match):
    """``18h-20h`` là hai giờ. ``2h - 3h`` có thể là "khoảng hai đến ba tiếng", và ca qua đêm cần tách ngày: để nguyên."""
    start = int(match['ah']) * 60 + int(match['am'] or 0)
    end = int(match['bh']) * 60 + int(match['bm'] or 0)
    valid = int(match['ah']) >= 6 and int(match['bh']) <= 24 and max(int(match['am'] or 0), int(match['bm'] or 0)) < 60
    return _compact(end - start) if valid and end > start else match[0]


def compact_durations(text):
    """Trả về cùng văn bản, cùng số dòng, chỉ khác cách viết thời lượng."""
    lines = []
    for line in str(text).split('\n'):
        line = HALF_HOUR.sub('30 phút', line)
        line = SPLIT_MINUTES.sub(lambda m: _whole(m, int(m['minutes'] or m['bare'])), line)
        line = AND_A_HALF.sub(lambda m: _whole(m, 30), line)
        line = HOURS_MINUTES.sub(lambda m: _whole(m, int(m['minutes'])), line)
        line = HOURS.sub(lambda m: _compact(_hours(m) * 60) if (_hours(m) * 60).is_integer() else m[0], line)
        if re.search(rf'(?<!\w){_OT}(?!\w)', line, _FLAGS):
            # Khoảng giờ chỉ là thời lượng khi câu đang nói về tăng ca.
            line = CLOCK_RANGE.sub(_range, line)
            line = WORD_HOURS_AFTER_OT.sub(lambda m: f"{m['verb']} {WORDS[m['number'].casefold()]}h", line)
        lines.append(line)
    return '\n'.join(lines)


DAYS_AGO = {'nay': 0, 'qua': 1, 'kia': 2}
_RELATIVE = r'(?:hôm|tối|đêm|chiều|trưa|sáng)\s+(?:nay|qua|kia)'
_WEEKDAY = r'(?:thứ\s*(?:[2-7]|hai|ba|tư|năm|sáu|bảy)|chủ\s+nhật|CN|T[2-7])'
_DATE = r'(?P<day>\d{1,2})\s*/\s*(?P<month>\d{1,2})(?:\s*/\s*(?P<year>20\d{2}))?'
_BEFORE_A_DATE = rf'(?:(?<!mỗi )(?<!một )ngày|hôm|tối|đêm|chiều|trưa|sáng|{_RELATIVE}|{_WEEKDAY})\s*[,(]?\s*'
MONTH_IN_WORDS = re.compile(rf'(?<!\w)(?P<before>{_BEFORE_A_DATE})(?P<day>\d{{1,2}})\s+tháng\s+(?P<month>\d{{1,2}})'
                            r'(?:\s+năm\s+(?P<year>20\d{2}))?(?!\d|\s*/)', _FLAGS)
DOTTED_DATE = re.compile(rf'(?<!\w)(?P<before>{_BEFORE_A_DATE})(?P<day>\d{{1,2}})(?P<mark>[.\-])(?P<month>\d{{1,2}})'
                         r'(?:(?P=mark)(?P<year>20\d{2}))?(?![\d/]|[.\-]\d|\s*(?:h|giờ|tiếng|p|ph|phút)(?!\w))', _FLAGS)
ANY_DATE = re.compile(rf'(?<![\w/.]){_DATE}(?![\w/])')
NAMED_DAY = re.compile(rf'(?<!\w)(?:{_RELATIVE}|{_WEEKDAY})\s*[,(–-]?\s*(?:ngày\s+)?{_DATE}(?![\w/])\s*\)?', _FLAGS)
BRACKETED_DAY = re.compile(rf'\(\s*(?:ngày\s+)?{_DATE}\s*\)')
LAST_DAY = re.compile(rf'(?<=[\w)])\s*[,–-]?\s+{_DATE}(?=\s*[:;.!]*\s*(?:ạ|nhé|nha)?[.!]*\s*$)', _FLAGS)
RELATIVE_DAY = re.compile(r'(?<!\w)(?:hôm|tối|đêm|chiều|trưa|sáng)\s+(?P<word>nay|qua|kia)(?!\w)', _FLAGS)
ANY_DURATION = re.compile(r"\d\s*(?:h|giờ|p|ph|phút|tiếng)(?!\w)|\dh\d|\d'", _FLAGS)
_TEAM = r'(?:team|nhóm|tổ|bộ\s+phận|phòng|ca)'
# Dòng nói về giờ làm: có chữ OT, hoặc là tiêu đề của một nhóm.
ABOUT_WORK = re.compile(rf'(?<!\w){_OT}(?!\w)|^\s*(?:báo\s+cáo\s+)?{_TEAM}(?!\w)', _FLAGS)
# Tiêu đề "Team Giao hàng", "Báo cáo OT nhóm Kho": tên nhóm ngắn, chưa có lời kể nào chen vào trước ngày.
HEADING = re.compile(rf'^\s*(?:dạ\s+)?(?:(?:em\s+)?báo(?:\s+cáo)?\s+)?(?:{_OT}|{_TEAM})(?:\s+[\w&]+){{0,4}}\s*[,–-]?\s*$', _FLAGS)
A_STORY = re.compile(r'(?<!\w)(?:đối\s+ứng|tài\s+liệu|khách|đơn|sự\s+kiện|tiệc|họp|dự\s+án|lịch|hẹn)(?!\w)', _FLAGS)
# Ngày đứng đầu dòng, ngay sau thời lượng hoặc ngay sau chữ OT thì là ngày làm. "OT 2h cho đơn 12/10" thì chưa chắc.
RIGHT_AFTER_WORK = re.compile(rf"(?:^|(?<!\w){_OT}|\d\s*(?:h|giờ|p|ph|phút)|\dh\d{{2}}p?|\d')\s*[,–-]?\s*(?:vào\s+|trong\s+)?$", _FLAGS)
NOT_A_WORK_DAY = re.compile(r'(?<!\w)(?:bù|cho|từ|đến|tới|trước|sau|hạn|trừ|thay|đơn|deadline|ngày|hôm)\s*$', _FLAGS)


def _near(day, month, year, sent):
    """Ngày viết trong tin có nằm quanh ngày gửi không: phân số "1/2" hay mã đơn "12/45" thì không."""
    for candidate in (int(year),) if year else (sent.year, sent.year - 1, sent.year + 1):
        try:
            if -62 <= (date(candidate, int(month), int(day)) - sent).days <= 31:
                return True
        except ValueError:
            return False
    return False


def _slashed(match):
    day, month = int(match['day']), int(match['month'])
    # "ngày 5-10" có thể là từ ngày 5 đến ngày 10; "ngày 14-10" thì chỉ có thể là một ngày.
    if not (1 <= day <= 31 and 1 <= month <= 12) or match.groupdict().get('mark') == '-' and day <= month:
        return match[0]
    return match['before'] + f'{day}/{month}' + (f"/{match['year']}" if match['year'] else '')


def _is_work_day(before, line):
    """Ngày đứng sau đoạn ``before`` có phải ngày làm không."""
    if NOT_A_WORK_DAY.search(before):
        return False
    return bool(RIGHT_AFTER_WORK.search(before) or
                not ANY_DURATION.search(line) and HEADING.match(before) and not A_STORY.search(before))


def plain_dates(text, sent, same_day=True):
    """Viết ngày làm về dạng ``ngày 14/10``. ``same_day=False`` khi tin gửi sau nửa đêm: "hôm nay" chưa rõ là ngày nào.

    Chữ "ngày" chỉ được thêm khi dòng nói về giờ làm và có đúng một ngày, để không gán nhầm ngày giữa hai người.
    """
    lines = []
    for line in str(text).split('\n'):
        line = DOTTED_DATE.sub(_slashed, MONTH_IN_WORDS.sub(_slashed, line))
        dates = list(ANY_DATE.finditer(line))
        if sent and ABOUT_WORK.search(line):
            found, written = None, ''
            if len(dates) == 1 and _near(dates[0]['day'], dates[0]['month'], dates[0]['year'], sent):
                found = NAMED_DAY.search(line) or BRACKETED_DAY.search(line) or LAST_DAY.search(line)
                written = dates[0][0]
            elif not dates and same_day and (found := RELATIVE_DAY.search(line)):
                day = sent - timedelta(days=DAYS_AGO[found['word'].casefold()])
                written = f'{day.day}/{day.month}'
            if found and _is_work_day(line[:found.start()], line):
                before, after = line[:found.start()].rstrip(), line[found.end():]
                line = f"{before} ngày {written}{'' if not after or after[0] in ' :;,.!' else ' '}{after}".lstrip()
        lines.append(line)
    return '\n'.join(lines)
