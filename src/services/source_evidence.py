"""Dòng công chỉ được cộng khi chính tin nguồn nói như vậy.

Bước này chạy sau khi đã đối chiếu tin gốc và danh sách nhân sự. Câu nào bộ đọc tin tự đọc được thì đã chắc rồi. Câu nào
không đọc được thì dòng công còn dựa vào AI, nên mỗi dòng phải trả lời được bằng chữ trong tin: tin có nói tới việc này
không, số phút này ở đâu ra, ngày này ở đâu ra. Không trả lời được thì dòng CHỜ KIỂM TRA; bước này không tự sửa số và
không tự loại dòng nào của AI.

Chiều ngược lại cũng vậy: tin có báo công mà không ra được dòng nào thì một dòng chờ kiểm tra được thêm vào, để không
giờ công nào biến mất mà không ai biết.
"""
import re
import unicodedata
from datetime import timedelta

from .source_reconciliation import (DURATION, OT_VERB, REPORTING, _active_body, _candidate, _is_ot_heading, _minutes,
                                    _report_work_date, _sent_after_midnight, _supplement, _vn_message_date)
from .spoken_time import DAYS_AGO

OVERTIME = re.compile(rf'(?<!\w){OT_VERB}(?!\w)', re.IGNORECASE)
KINDS = {
    'Tăng ca': OVERTIME, 'OT': OVERTIME,
    'Về sớm': re.compile(r'(?<!\w)(?:về|ra|nghỉ)\s+sớm(?!\w)', re.IGNORECASE),
    'Đi trễ': re.compile(r'(?<!\w)(?:đi|đến|tới|vào)\s+(?:trễ|muộn)(?!\w)', re.IGNORECASE),
}
KINDS['Nghỉ sớm'] = KINDS['Về sớm']
MINUTE_FIELDS = ('minutes_not_compensated', 'minutes_compensated', 'paid_break_minutes')
# Trên 12 giờ tăng ca trong một ngày thường là giờ đồng hồ bị đọc thành thời lượng ("OT 20h" = làm tới 20 giờ).
MAX_OVERTIME = 12 * 60
SPAN = re.compile(r'\d{1,2}\s*(?:h|giờ|:)\s*(?:\d{2})?\s*(?:-|–|—|đến|tới)\s*\d{1,2}\s*(?:h|giờ|:|ph|p)(?!\w*/)', re.IGNORECASE)
ROUGHLY = re.compile(r'(?<!\w)(?:gần|hơn|khoảng|tầm|chừng|trên|dưới)\s+\d', re.IGNORECASE)
DAY_TOKEN = re.compile(r'(?<![\w/])(?:(?P<first>\d{1,2})\s*[-–]\s*)?(?P<day>\d{1,2})\s*/\s*(?P<month>\d{1,2})'
                       r'(?:\s*/\s*(?P<year>20\d{2}))?(?![\w/])')
# "14/10 và 15/10", "14, 15/10", "14-15/10": một danh sách ngày, khác với một ngày khác được nhắc trong lý do.
_DM = r'\d{1,2}(?:\s*/\s*\d{1,2}(?:\s*/\s*20\d{2})?)?'
DAY_LIST = re.compile(rf'(?<![\w/]){_DM}(?:\s*(?:,|và|&|\+|-|–)\s*(?:ngày\s+)?{_DM})*(?:\s*(?:,|và|&|\+|-|–)\s*(?:ngày\s+)?)'
                      r'\d{1,2}\s*/\s*\d{1,2}(?:\s*/\s*20\d{2})?(?![\w/])', re.IGNORECASE)
DAY_WORD = re.compile(r'(?<!\w)(?:hôm|tối|đêm|chiều|trưa|sáng)\s+(?P<word>qua|nay|kia)(?!\w)', re.IGNORECASE)
TOMORROW = re.compile(r'(?<!\w)ngày\s+mai(?!\w)', re.IGNORECASE)
# Câu chưa nói về giờ làm đã có: dự định, lời xin, đăng ký, phủ định, câu hỏi, đã hủy, hoặc con số tổng. "Em xin báo cáo OT"
# là báo cáo thật; "đơn không kịp nên An OT 2h" cũng vậy, nên chữ nối nguyên nhân cắt mạch phủ định.
_FEW = r'(?:(?!(?:nên|mà|để|vì)(?!\w))\S+\s+){0,4}?'
NOT_WORKED = re.compile(
    rf'(?<!\w)(?:dự\s+kiến|kế\s+hoạch|đăng\s+ký|xin{REPORTING}|hỏi|có\s+thể|định|muốn|không|chưa|khỏi|hủy|huỷ|bỏ|xóa|xoá)\s+{_FEW}{OT_VERB}'
    rf'|(?<!\w)(?:nếu|giả\s+sử)\s+(?:\S+\s+){{0,8}}?{OT_VERB}'
    rf'|(?<!\w)tổng(?:\s+cộng)?\s+(?:\S+\s+){{0,2}}?{OT_VERB}|(?<!\w)sẽ\s+(?:\S+\s+){{0,2}}?{OT_VERB}'
    rf'|{OT_VERB}[^\n]*?(?<!\w)(?:hủy|huỷ|hoãn|dời|bị\s+bỏ|bỏ(?=\s*(?:nhé|nha|đi|ạ|[.!]|$)))(?!\w)|{OT_VERB}[^\n]*\?', re.IGNORECASE)
# Người gửi tự sửa lời mình trong cùng một tin: không tự chọn câu nào đúng.
CORRECTION = re.compile(r'(?<!\w)(?:sửa\s+lại|đính\s+chính|ghi\s+nhầm|nhầm|viết\s+lộn|cập\s+nhật\s+lại|à\s+không'
                        r'|(?:là|bị|ghi|tính)\s+sai|sai\s+(?:rồi|nha|nhé|ạ)|(?:không|chưa)\s+đúng)(?!\w)', re.IGNORECASE)
# Chữ có thể làm đổi nghĩa cả câu: phỏng đoán, xin phép, giới hạn, phản đối, làm hộ... Bộ đọc tin không hiểu hết các câu
# như vậy, nên một dòng chỉ dựa vào AI mà câu có chữ này thì phải có người xem. Phân biệt hoa thường: "Mai", "Định" là tên.
_STARTS = ('chắc', 'có lẽ', 'hình như', 'nghe nói', 'lẽ ra', 'đáng lẽ', 'dự định', 'dự kiến', 'kế hoạch', 'đề xuất', 'đề nghị',
           'không', 'chưa', 'chẳng', 'khỏi', 'đừng', 'khoan', 'bỏ', 'hủy', 'huỷ', 'hoãn', 'dời', 'nếu', 'giả sử', 'muốn', 'xin', 'hỏi',
           'sẽ', 'phải', 'tối đa', 'tối thiểu', 'chỉ được', 'mỗi ngày', 'mỗi tối', 'mỗi tuần', 'hằng ngày', 'hàng ngày', 'ai', 'đổi ca',
           'thay', 'tuần sau', 'lát nữa')
_WITHIN = ('định', 'thôi', 'suýt', 'cần', 'trừ', 'sai', 'nhầm', 'lộn', 'thừa', 'dư', 'nên cho', 'cho phép', 'được phép', 'giùm', 'dùm',
           'hộ', 'mai', 'mốt')
MAY_CHANGE_THE_MEANING = re.compile(r'(?<!\w)(?:' + '|'.join(
    re.escape(word).replace(r'\ ', r'\s+') for word in (*_STARTS, *(w.capitalize() for w in _STARTS), *_WITHIN)) +
    r')(?!\w)|^\s*(?:[Dd]ạ\s+)?[Cc]ho\s')
# Tên đứng sau các chữ này là người được giúp hay người nhận tin, không phải người làm.
HELPED = re.compile(r'(?<!\w)(?:(?:hỗ\s+trợ|đối\s+ứng|giúp|giùm|dùm|hộ|phụ|đỡ|thay|cho\s+khách)\s+(?:(?:anh|chị|bạn|em)\s+)?'
                    r'|(?:nhờ|gửi|báo)\s+(?:cho\s+)?(?:anh|chị)\s+|(?:nhờ|gửi)\s+(?:cho\s+)?(?:(?:bạn|em)\s+)?)$', re.IGNORECASE)
# Giữa hai tên chỉ có dấu phẩy, "và", "với"...: cả hai cùng làm.
JOINED = re.compile(r'\s*(?:[,;&+/、]|và|với|cùng(?:\s+với)?|cả)\s*(?:(?:anh|chị|bạn|em|cô|chú)\s+)*', re.IGNORECASE)
ALONGSIDE = re.compile(r'(?<!\w)(?:và|với|cùng|cả)\s+(?:(?:anh|chị|bạn|em|cô|chú)\s+)*$', re.IGNORECASE)
# Chữ viết hoa đứng cạnh một tên mà không thuộc về tên đó. Chữ viết hoa khác nghĩa là tên dài hơn: "Bảo An" không phải "An".
BESIDE_A_NAME = frozenset('ot tăng làm team nhóm ctv về đi bạn anh chị em cô chú nhờ dạ vâng hôm ngày tối đêm chiều trưa sáng và với'.split())
FIRST_PERSON = re.compile(r'^\s*(?:dạ\s+)?(?:em|mình|tôi)(?!\w)', re.IGNORECASE)
ADDED = 'source_statement_without_row'
NO_WORK_DAY = 'Tin không ghi rõ ngày làm việc của dòng này; cần kiểm tra ngày.'


def _bare(name):
    return re.sub(r'\s*\(\s*ctv\s*\)', '', unicodedata.normalize('NFC', str(name or '')), flags=re.IGNORECASE).strip()


def _find(name, line):
    """Vị trí của tên trong dòng. Tên một chữ phải viết hoa như trong danh sách, để "Mai" khác "mai", "An" khác "an"."""
    if not name:
        return None
    pattern = r'(?<!\w)' + r'\s+'.join(re.escape(part) for part in name.split()) + r'(?!\w)'
    return re.search(pattern, line, 0 if len(name.split()) == 1 else re.IGNORECASE)


def _spellings(event):
    """Các cách viết của người trong dòng công, từ chữ trích trong tin tới tên gọi ngắn."""
    names = [_bare(event.get(key)) for key in ('identity_evidence', 'source_employee_name', 'employee_name')]
    full = names[-1].split()
    return list(dict.fromkeys(n for n in (*names, ' '.join(full[-2:]), full[-1] if full else '') if n))


def _days(line, sent, month, year, same_day=True):
    """Các ngày viết trong dòng. ``same_day=False``: tin gửi sau nửa đêm, "hôm nay" chưa rõ là ngày nào nên không tính."""
    found = set()
    for token in DAY_TOKEN.finditer(line):
        first, last = int(token['first'] or token['day']), int(token['day'])
        for number in range(first, last + 1) if 0 <= last - first <= 30 else (last,):
            value = _report_work_date(number, token['month'], token['year'], month, year, sent)
            if value:
                found.add(value)
    if same_day:
        found |= {(sent - timedelta(days=DAYS_AGO[word['word'].casefold()])).isoformat() for word in DAY_WORD.finditer(line)}
        if TOMORROW.search(line):
            found.add((sent + timedelta(days=1)).isoformat())
    return found


def _durations(text):
    return [(m.start(), m.end(), _minutes(m[0])) for m in DURATION.finditer(text) if _minutes(m[0])]


class _Source:
    """Một tin đã bỏ phần trích dẫn và viết gọn thời lượng."""

    def __init__(self, message, month, year):
        self.message, self.month, self.year = message, month, year
        self.sent, self.same_day = _vn_message_date(message), not _sent_after_midnight(message)
        self.lines = [unicodedata.normalize('NFC', line) for line in _active_body(message).splitlines()]

    def naming(self, names):
        """Các dòng nhắc tới người này: ``(số dòng, vị trí sau tên)``; tên dài được ưu tiên hơn tên ngắn."""
        for name in names:
            places = [(i, match.end()) for i, line in enumerate(self.lines) if (match := _find(name, line))]
            if places:
                return places
        return []

    def days(self, places):
        """Ngày đi với người này: ngay trong dòng, hoặc ở tiêu đề gần nhất phía trên, hoặc ở đâu đó trong tin."""
        found = set()
        for index, _ in places:
            for line in reversed(self.lines[: index + 1]):
                if days := self.days_in(line):
                    found |= days
                    break
        return found or set().union(*(self.days_in(line) for line in self.lines), set())

    def days_in(self, line):
        return _days(line, self.sent, self.month, self.year, self.same_day)

    def minutes(self, places):
        """Thời lượng đi với người này: ngay sau tên, nếu không có thì ngay trước tên trong cùng vế câu."""
        found = set()
        for index, end in places:
            line = self.lines[index]
            start = max(line.rfind(mark, 0, end) for mark in (';', '. ')) + 1
            stop = min((p for mark in (';', '. ') if (p := line.find(mark, end)) >= 0), default=len(line))
            near = [(a, b, value) for a, b, value in _durations(line) if start <= a < stop]
            after = [value for a, _, value in near if a >= end]
            before = [value for _, b, value in near if b <= end]
            if after or before:
                found.add(after[0] if after else before[-1])
        return found or {value for line in self.lines for _, _, value in _durations(line)}


def _only_talk(source, places):
    """Mọi câu nhắc tới việc tăng ca của người này đều là dự định, lời xin, câu hỏi, phủ định hoặc đã hủy."""
    judged = []
    for index, end in places or [(i, 0) for i in range(len(source.lines))]:
        line = source.lines[index]
        if OVERTIME.search(line):
            kept = _worked_part(line)
            judged.append(not OVERTIME.search(kept) or bool(end) and not kept[end - 1].strip())
    return bool(judged) and all(judged)


def _said_of_someone_else(source, places, pattern, roster):
    """Tên người làm thật khi câu nhắc người này nhưng nói người khác làm."""
    verdicts = []
    for index, end in places:
        line = source.lines[index]
        if not pattern.search(line):
            continue
        people = _people_in(line, roster)
        outside, workers = _bystanders(line, people, pattern)
        here = [person for person in people if person[2] == end]
        verdicts.append(workers[-1][0] if here and here[0] in outside else None)
    return verdicts[0] if verdicts and all(verdicts) else None


def _doubt(event, sources, roster):
    """Lý do phải kiểm tra, hoặc None khi mọi con số của dòng đều có trong tin."""
    kind = event.get('event_type')
    pattern = KINDS.get(kind)
    if pattern is None:
        return None
    overtime = pattern is OVERTIME
    speaking = [s for s in sources if any(pattern.search(line) for line in s.lines)]
    if not speaking:
        return f'Tin nguồn không nói tới {kind.lower()}; cần kiểm tra dòng này từ đâu ra.'
    minutes = event.get('ot_minutes') if overtime else sum(event.get(field) or 0 for field in MINUTE_FIELDS)
    if any(CORRECTION.search(line) for s in speaking for line in s.lines):
        return 'Tin có lời sửa hoặc đính chính; cần kiểm tra số cuối cùng.'
    if overtime and isinstance(minutes, (int, float)) and minutes > MAX_OVERTIME:
        return 'Hơn 12 giờ tăng ca trong một ngày: có thể tin ghi giờ đồng hồ, không phải thời lượng; cần kiểm tra.'
    if overtime and all(s.sent and str(event.get('event_date')) > s.sent.isoformat() for s in speaking):
        return 'Ngày làm nằm sau ngày gửi tin: có thể là kế hoạch hoặc ghi nhầm ngày, chưa phải giờ đã làm; cần kiểm tra.'
    names = _spellings(event)
    if overtime and all(_only_talk(s, s.naming(names)) for s in speaking):
        return 'Câu này là dự định, lời xin, câu hỏi, phủ định hoặc đã hủy, chưa phải giờ đã làm; cần kiểm tra.'
    if event.get('classification') == 'contractor' and any(not word[:1].isupper() for word in _bare(event.get('employee_name')).split()):
        return f'Chưa chắc "{_bare(event.get("employee_name"))}" là tên người; cần kiểm tra.'
    if event.get('_literal_claim_name') or event.get('read_from_source'):
        return None                                               # đã đọc thẳng từ câu chữ trong tin
    for source in speaking:
        places = source.naming(names)
        worker = _said_of_someone_else(source, places, pattern, roster)
        if worker:
            return f'Câu này nói {worker} làm, không phải {names[0]}; cần kiểm tra người.'
        told = {i for i, _ in places} or range(len(source.lines))
        unsure = [m[0].strip() for i in told if pattern.search(source.lines[i])
                  for m in MAY_CHANGE_THE_MEANING.finditer(source.lines[i])] if overtime else []
        if unsure:
            return f'Câu có chữ "{unsure[0]}" nên chưa chắc là giờ đã làm; cần kiểm tra.'
    allowed_minutes, allowed_days = set(), set()
    for source in speaking:
        places = source.naming(names)
        if any(SPAN.search(line) for line in source.lines if pattern.search(line)):
            return 'Tin ghi một khoảng giờ chưa đọc được thành thời lượng; cần kiểm tra số phút.'
        if any(ROUGHLY.search(line) for line in source.lines if pattern.search(line)):
            return 'Tin chỉ ghi thời lượng ước chừng; cần hỏi lại số phút.'
        allowed_minutes |= source.minutes(places)
        days = source.days(places)
        allowed_days |= days or (set() if overtime else {source.sent.isoformat()} if source.sent else set())
    if minutes and minutes not in allowed_minutes:
        return 'Số phút AI ghi không khớp thời lượng viết trong tin nguồn; cần kiểm tra.'
    if event.get('event_date') in allowed_days:
        return None
    if allowed_days:
        return 'Ngày AI ghi không khớp ngày viết trong tin nguồn; cần kiểm tra.'
    if any(not s.same_day and DAY_WORD.search(line) for s in speaking for line in s.lines):
        return 'Tin gửi sau nửa đêm nên chưa rõ "hôm nay" là ngày nào; cần kiểm tra ngày.'
    return NO_WORK_DAY


def proven_in_source(event, messages):
    """Câu chưa có mẫu đọc sẵn nhưng tự nó đã đủ: tên viết nguyên trong đúng một câu báo tăng ca, đi với đúng một thời
    lượng và đúng một ngày, và cả hai khớp dòng công. Chỉ cần một điều chưa rõ là trả về False, để người kiểm tra."""
    if len(messages) != 1 or KINDS.get(event.get('event_type')) is not OVERTIME:
        return False
    if event.get('needs_review') or event.get('identity_uncertain'):
        return False
    try:
        year, month = (int(part) for part in str(event.get('event_date')).split('-')[:2])
    except ValueError:
        return False
    source, name = _Source(messages[0], month, year), _bare(event.get('identity_evidence'))
    if not source.sent or any(CORRECTION.search(line) or SPAN.search(line) or ROUGHLY.search(line) for line in source.lines):
        return False
    lines = [(i, line) for i, line in enumerate(source.lines) if _find(name, line)]
    if len(lines) != 1:
        return False
    index, line = lines[0]
    line = _worked_part(line)
    match = _find(name, line)
    if (not match or not _is_whole_name(line, match) or _is_helped(line, *match.span()) or not OVERTIME.search(line)):
        return False
    places = [(index, match.end())]
    return source.minutes(places) == {event.get('ot_minutes')} and source.days(places) == {event.get('event_date')}


def _merge_repeats(events, sources):
    """AI chép hai lần cùng một dòng, trong khi tin chỉ nói tới việc đó đúng một lần: giữ một dòng."""
    seen = set()
    for event in events:
        ids = event.get('source_message_ids')
        pattern = KINDS.get(event.get('event_type'))
        if event.get('is_excluded') or pattern is None or not isinstance(ids, list) or len(ids) != 1 or ids[0] not in sources:
            continue
        key = (ids[0], *(str(event.get(field)) for field in ('person_id', 'event_date', 'event_type', 'ot_minutes',
                                                             'event_subtype', *MINUTE_FIELDS)))
        if key not in seen:
            seen.add(key)
        elif sum(len(pattern.findall(line)) for line in sources[ids[0]].lines) == 1:
            event.update(is_excluded=True, source_only=True, needs_review=False, review_state='excluded',
                         validation_errors=[], validation_warnings=[],
                         review_reason='AI chép lại cùng một dòng của tin này; giữ một dòng, không cộng lặp.')


def _is_whole_name(line, match):
    beside = (re.search(r'(\w+)\s+$', line[:match.start()]), re.match(r'\s+(\w+)', line[match.end():]))
    return not any(word and word[1][:1].isupper() and word[1].casefold() not in BESIDE_A_NAME for word in beside)


def _people_in(line, roster):
    """Nhân viên trong danh sách được nhắc bằng tên trong dòng: ``(chữ trong tin, vị trí đầu, vị trí cuối, các mã)``."""
    from .personnel_policy import candidates
    people = [person for person in roster['employees'] if person.get('active')]
    labels = {}
    for person in people:
        words = person['full_name'].split()
        for label in (person['full_name'], ' '.join(words[-2:]), words[-1], *(person.get('aliases') or [])):
            labels.setdefault(unicodedata.normalize('NFC', label), None)
    taken, found = [], []
    for label in sorted(labels, key=lambda text: -len(text)):
        match = _find(label, line)
        if not match or any(a < match.end() and match.start() < b for a, b in taken):
            continue
        taken.append(match.span())
        if match[0][:1].isupper() and _is_whole_name(line, match):
            found.append((match[0], *match.span(), {p['id'] for p in candidates(match[0], people)}))
    return sorted(found, key=lambda person: person[1])


def _is_helped(line, start, end):
    """"nhờ Bình ghi giúp": Bình không phải người làm. "nhờ Bình OT 2h": Bình chính là người làm."""
    asked = HELPED.search(line[:start])
    return bool(asked) and not (asked[0].casefold().startswith('nhờ') and OVERTIME.match(line[end:].lstrip()))


def _bystanders(line, people, pattern):
    """Những người được nhắc mà không phải người làm, và người làm: "Chị An duyệt cho Bình OT 2h" thì An đứng ngoài.

    Người làm đứng gần nhất phía trước chữ báo công, cùng những tên nối liền với người đó. Phía trước không có ai thì lấy
    tên đầu tiên phía sau ("OT 2h: An, Bình").
    """
    workers = set()
    for said in pattern.finditer(line):
        before = [i for i, (_, _, end, _) in enumerate(people) if end <= said.start()]
        after = [i for i, (_, start, end, _) in enumerate(people) if start >= said.end() and not _is_helped(line, start, end)]
        chain = before[::-1] or after
        for previous, current in zip([None, *chain], chain):
            if previous is not None:
                left, right = sorted((previous, current))
                if not JOINED.fullmatch(line[people[left][2]:people[right][1]]):
                    break
            workers.add(current)
    last = max(workers, default=-1)
    outside = []
    for i, (_, start, end, _) in enumerate(people):
        until = people[i + 1][1] if i + 1 < len(people) else len(line)
        own_time = i > last and any(end <= a < until for a, _, _ in _durations(line))
        if workers and i not in workers and (_is_helped(line, start, end) or i < last or
                                             not own_time and not ALONGSIDE.search(line[:start])):
            outside.append(people[i])
    return outside, [people[i] for i in sorted(workers)]


def _worked_part(line):
    """Xóa trắng các vế nói về giờ không làm ("An không OT, Bình OT 2h"), giữ nguyên vị trí của phần còn lại."""
    parts = re.split(r'([,;]|(?<!\w)(?:nhưng|còn)(?!\w))', line)
    return ''.join(' ' * len(part) if NOT_WORKED.search(part) else part for part in parts)


def _statements(source):
    """Các dòng báo giờ công đã có: đủ loại việc và thời lượng, không phải dự định hay câu hỏi."""
    under_heading = False
    for index, line in enumerate(source.lines):
        if not _durations(line):
            under_heading = _is_ot_heading(line) if line.strip() else under_heading
            continue
        line = _worked_part(line)
        if not _durations(line):
            continue
        kind = next((kind for kind in ('Tăng ca', 'Về sớm', 'Đi trễ') if KINDS[kind].search(line)), None)
        if kind or under_heading:
            yield index, line, kind or 'Tăng ca'


def _question_missing_days(events, sources, month, year):
    """"An OT 2h ngày 14/10 và 15/10" mà chỉ có dòng cho ngày 14: người kiểm tra cần biết còn một ngày nữa."""
    for event in events:
        ids, pattern = event.get('source_message_ids'), KINDS.get(event.get('event_type'))
        if (event.get('is_excluded') or pattern is None or
                not isinstance(ids, list) or len(ids) != 1 or ids[0] not in sources):
            continue
        source = sources[ids[0]]
        written = set()
        # Câu "Em xin..." không viết tên người gửi: xét chính dòng nói về việc đó.
        for index in {i for i, _ in source.naming(_spellings(event))} or range(len(source.lines)):
            if pattern.search(source.lines[index]):
                for listed in DAY_LIST.finditer(source.lines[index]):
                    # "14, 15/10": ngày viết trống tháng thì lấy tháng của ngày viết đủ gần nhất phía sau.
                    text, tail = listed[0], re.search(r'/\s*\d{1,2}(?:\s*/\s*20\d{2})?$', listed[0])[0]
                    text = re.sub(r'(?<![\w/])(\d{1,2})(?=\s*(?:,|và|&|\+))', r'\1' + tail, text, flags=re.IGNORECASE)
                    written |= _days(text, source.sent, month, year)
        written = {day for day in written if (int(day[:4]), int(day[5:7])) == (year, month)}
        same = lambda e: (not e.get('is_excluded') and e.get('source_message_ids') == ids and  # noqa: E731
                          e.get('person_id') == event.get('person_id') and e.get('event_type') == event.get('event_type'))
        missing = sorted(written - {e.get('event_date') for e in events if same(e)})
        if len(written) > 1 and missing:
            shown = ', '.join(f'{int(day[8:])}/{int(day[5:7])}' for day in missing)
            event.update(needs_review=True, review_reason=f'Câu này còn ghi ngày {shown} nhưng chưa có dòng công cho ngày đó; cần kiểm tra.')


def _add_missing(events, sources, roster, month, year):
    from .personnel_policy import classify
    for message_id, source in sources.items():
        if not source.sent:
            continue
        rows = [e for e in events if isinstance(e.get('source_message_ids'), list) and message_id in e['source_message_ids']
                and not e.get('is_excluded')]
        for index, line, kind in _statements(source):
            people = _people_in(line, roster)
            outside, _ = _bystanders(line, people, KINDS[kind])
            named = [(name, end, owners) for name, start, end, owners in people
                     if (name, start, end, owners) not in outside and not _is_helped(line, start, end)]
            covered = {e.get('employee_id') or e.get('person_id') for e in rows}
            missing = [(name, end) for name, end, owners in named if not owners & covered and
                       not any(_bare(name) in _spellings(e) for e in rows)]
            if not named and not rows:
                own = bool(FIRST_PERSON.match(line))
                if not own and not source.days([(index, len(line))]):
                    continue                                      # quy định, nhắc chung: không nói về ngày làm nào cả
                missing = [(_bare(source.message.get('name')) if own else '', len(line))]
            for name, end in missing:
                places = [(index, end)]
                days = source.days(places) or {source.sent.isoformat()}
                day = min(days) if len(days) == 1 else source.sent.isoformat()
                if (int(day[:4]), int(day[5:7])) != (year, month):
                    continue
                minutes = source.minutes(places)
                amount = min(minutes) if len(minutes) == 1 else 0
                claim = _candidate(source.message, day, name, name, kind, amount if kind == 'Tăng ca' else 0)
                row = _supplement(claim)
                row.pop('_literal_claim_name', None)
                row.pop('read_from_source', None)
                if kind != 'Tăng ca':
                    row['requested_minutes'] = amount
                row[ADDED] = True
                classify(row, roster, [source.message])
                # Lý do đặt sau khi xếp nhóm nhân sự: dòng này luôn phải có người xem.
                row.update(needs_review=True, confidence=0.6, review_reason=(
                    f'Tin nhắc {name} trong câu báo {kind.lower()} nhưng chưa có dòng nào cho người này; cần kiểm tra.' if name else
                    f'Tin có báo {kind.lower()} nhưng chưa đọc được là của ai; cần kiểm tra.'))
                rows.append(row)
                events.append(row)


def require_source_evidence(events, snapshot, month, year, roster):
    """Sửa tại chỗ danh sách dòng công; dòng mới (nếu có) nằm cuối danh sách."""
    sources = {m['message_id']: _Source(m, month, year) for m in snapshot}
    _merge_repeats(events, sources)
    for event in events:
        ids = event.get('source_message_ids')
        if event.get('is_excluded') or not isinstance(ids, list) or not ids or any(i not in sources for i in ids):
            continue
        reason = _doubt(event, [sources[i] for i in ids], roster)
        if reason:
            previous = str(event.get('review_reason') or '').strip()
            known = reason in previous or reason == NO_WORK_DAY and 'không ghi rõ ngày làm việc' in previous
            event.update(needs_review=True, review_reason=previous if known else f'{previous}\n{reason}'.strip())
    _question_missing_days(events, sources, month, year)
    _add_missing(events, sources, roster, month, year)
    return events

