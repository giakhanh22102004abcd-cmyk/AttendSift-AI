"""Dòng công phải có bằng chứng trong tin: câu tự đọc được, câu phải hỏi lại, và câu không được đẻ ra dòng nào."""
from datetime import date
from io import BytesIO

import openpyxl
import pytest

from src.services.spoken_time import compact_durations, plain_dates
from src.utils.excel_export import export_to_excel
from tools import measure_ai_errors as lab

SENDER, SENT = lab.OFFICIAL[21], date(2026, 10, 20)                  # Đinh Hải Yến, gửi ngày 20/10
FULL = {lab.alias(name): name for _, name, _ in lab.OFFICIAL}


def read(body, folder, *ai, at='20:15'):
    """Đưa một tin qua đường ống thật; ``ai``: các dòng (tên, ngày, phút) mà AI trả về; ``at``: giờ gửi."""
    message = lab.Message('test', body, SENDER, SENT, message_id='M1', at=at)
    rows = [lab.answer(message, lab.Truth('', name, f'2026-10-{day:02d}', 'Tăng ca', {'ot_minutes': minutes}))
            for name, day, minutes in ai]
    return [r for r in lab.run_month([message], {'M1': rows}, folder) if not r.get('is_excluded')]


def counted(rows):
    return {(r['employee_name'], int(r['event_date'][8:]), r['ot_minutes']) for r in rows if r['review_state'] == 'valid'}


@pytest.mark.parametrize('spoken,compact', [
    ('làm thêm 2 tiếng', 'làm thêm 2h'), ('OT 1 tiếng rưỡi', 'OT 1h30'), ('OT hai tiếng rưỡi', 'OT 2h30'),
    ('OT nửa tiếng', 'OT 30 phút'), ('OT 2,5 tiếng', 'OT 2h30'), ('tăng ca 3 tiếng 45 phút', 'tăng ca 3h45'),
    ('OT 2h 30p', 'OT 2h30'), ('OT 2h và 30 phút', 'OT 2h30'), ('OT 2 h 30', 'OT 2h30'), ('OT hai giờ', 'OT 2h'),
    ('tăng ca từ 18h đến 19h30', 'tăng ca 1h30'), ('OT 18:00 - 20:30', 'OT 2h30'),
    # Không chắc là thời lượng thì giữ nguyên chữ của người viết.
    ('OT 2h - 3h', 'OT 2h - 3h'), ('OT 20h-1h', 'OT 20h-1h'), ('OT 2h 12 đơn', 'OT 2h 12 đơn'), ('OT 2h 15/10', 'OT 2h 15/10'),
    ('đi học 2 tiếng Anh', 'đi học 2 tiếng Anh'), ('họp từ 8h đến 9h', 'họp từ 8h đến 9h')])
def test_spoken_durations(spoken, compact):
    assert compact_durations(spoken) == compact


@pytest.mark.parametrize('written,plain', [
    ('An OT 2h hôm nay (14/10) ạ', 'An OT 2h ngày 14/10 ạ'), ('An OT 2h (14/10)', 'An OT 2h ngày 14/10'),
    ('An OT 2h thứ 4 14/10', 'An OT 2h ngày 14/10'), ('An OT 2h, chủ nhật 11/10', 'An OT 2h, ngày 11/10'),
    ('An OT 2h - 14/10', 'An OT 2h ngày 14/10'), ('An OT 2h ngày 14.10', 'An OT 2h ngày 14/10'),
    ('An OT 2h ngày 14-10-2026', 'An OT 2h ngày 14/10/2026'), ('An OT 2h ngày 14 tháng 10', 'An OT 2h ngày 14/10'),
    ('Team Bếp (14/10):', 'Team Bếp ngày 14/10:'), ('Báo cáo OT hôm qua', 'Báo cáo OT ngày 19/10'),
    ('Báo cáo OT nhóm Giao hàng 14/10', 'Báo cáo OT nhóm Giao hàng ngày 14/10'),
    ('An OT 2h tối qua', 'An OT 2h ngày 19/10'),
    # Không chắc đó là ngày làm thì giữ nguyên chữ của người viết.
    ('An OT 2h cho đơn 12/10', 'An OT 2h cho đơn 12/10'), ('An OT 2h bù 12/10', 'An OT 2h bù 12/10'),
    ('An OT 2h ngày 5-10', 'An OT 2h ngày 5-10'), ('An OT 2h ngày 14-16/10', 'An OT 2h ngày 14-16/10'),
    ('An OT 2h (14/10), Bình OT 1h (15/10)', 'An OT 2h (14/10), Bình OT 1h (15/10)'),
    ('An OT 2h chuẩn bị tiệc thứ 7 24/10', 'An OT 2h chuẩn bị tiệc thứ 7 24/10'), ('An OT 1/2', 'An OT 1/2'),
    ('Team Bếp: đối ứng tài liệu 14/10', 'Team Bếp: đối ứng tài liệu 14/10'), ('Team Bếp họp khách 14/10', 'Team Bếp họp khách 14/10'),
    ('mỗi ngày 1.5h', 'mỗi ngày 1.5h'), ('Đơn 14/10 giao lúc 16h30', 'Đơn 14/10 giao lúc 16h30')])
def test_plain_dates(written, plain):
    assert plain_dates(written, SENT) == plain


def test_today_is_not_guessed_after_midnight():
    assert plain_dates('An OT 2h hôm nay', SENT, same_day=False) == 'An OT 2h hôm nay'
    assert plain_dates('An OT 2h hôm nay 19/10', SENT, same_day=False) == 'An OT 2h ngày 19/10'


@pytest.mark.parametrize('body,expected', [
    ('Hôm qua An ở lại làm thêm 2 tiếng để giao bánh ạ', {('An', 19, 120)}),
    ('Ghi giúp An và Bình mỗi bạn 1h30 OT hôm nay 20/10', {('An', 20, 90), ('Bình', 20, 90)}),
    ('Báo cáo OT thứ 4 (14/10)\nAn 2h\nBình 1h', {('An', 14, 120), ('Bình', 14, 60)}),
    ('Nhóm Kho 14/10:\nAn OT 2h', {('An', 14, 120)}),
    ('An tăng ca từ 18h đến 19h30 ngày 14/10 ạ', {('An', 14, 90)}),
    ('An OT 17h30-19h ngày 14/10', {('An', 14, 90)}),
    ('Nhờ chị ghi giúp An và Bình mỗi bạn 1h30 OT hôm 14/10 ạ', {('An', 14, 90), ('Bình', 14, 90)}),
    ('OT 14/10: An (2h), Bình (1h30)', {('An', 14, 120), ('Bình', 14, 90)}),
    ('Em báo tăng ca ngày 14/10: An - 2h; Bình - 45 phút', {('An', 14, 120), ('Bình', 14, 45)}),
    ('An: OT 2h ngày 14/10', {('An', 14, 120)}),
    ('Dạ em xin báo cáo OT 14/10: An 2h, Bình 1h30 ạ', {('An', 14, 120), ('Bình', 14, 90)}),
    ('Team Bếp OT ngày 14/10\n- An: 2h\n- Bình: 1h30', {('An', 14, 120), ('Bình', 14, 90)}),
    ('Ngày 14/10 An OT 2h 30p', {('An', 14, 150)})])
def test_natural_sentences_are_read_without_the_model(tmp_path, body, expected):
    rows = read(body, tmp_path)
    assert counted(rows) == {(FULL[name], day, minutes) for name, day, minutes in expected}
    assert all(r['review_state'] == 'valid' for r in rows)


@pytest.mark.parametrize('body,ai', [
    ('An OT 2h ngày 14/10 và 15/10', [('An', 14, 120)]),               # thiếu một ngày
    ('Ngày 14/10: An OT 2h\nSửa lại An OT 1h ạ', [('An', 14, 60)]),    # người gửi tự sửa lời
    ('Em xin phép đi trễ 1h ngày 14/10 và 15/10, không làm bù ạ', []),
    ('An OT 20h ngày 14/10', [('An', 14, 120)]),                       # giờ đồng hồ, không phải thời lượng
    ('An OT 20h-1h ngày 14/10', [('An', 14, 300)]),                    # ca qua đêm
    ('Ngày 14/10 cả team OT 2h', []),                                  # không biết là ai
    ('Ngày 14/10 Bình hỗ trợ An OT 2h', []),                           # ai làm, ai được giúp
    ('Hôm qua em tăng ca 2 tiếng ạ', []),                              # tự báo tăng ca, chưa có quy tắc tự nhận
    ('An tăng ca gần 2 tiếng ngày 14/10', [('An', 14, 120)])])
def test_unclear_sentences_wait_for_a_person(tmp_path, body, ai):
    rows = read(body, tmp_path, *ai)
    assert counted(rows) == set() and rows
    assert all(r['review_state'] == 'pending' for r in rows)


@pytest.mark.parametrize('body', [
    'Dự kiến An OT 2h ngày 14/10', 'An đăng ký OT 2h ngày mai', 'An xin OT 2h tối nay ạ', 'An hỏi OT 2h tính sao ạ',
    'Ngày 14/10 ai OT 2h được không ạ?', 'Từ tháng này OT 2h trở lên được phụ cấp', 'Tổng OT tháng này của An 20h',
    'Quy định: đi trễ 15 phút trừ 50k', 'Lịch làm: 8h - 17h, nghỉ trưa 1h30', 'Bình không OT 2h hôm nay nữa ạ',
    'OT 2h/ngày là tối đa nhé mọi người', 'Đơn 14/10 giao lúc 16h30 cho anh Bình'])
def test_talk_that_is_not_a_report_creates_nothing(tmp_path, body):
    assert read(body, tmp_path) == []


@pytest.mark.parametrize('ai,reason', [
    (('An', 14, 240), 'Số phút AI ghi không khớp'), (('An', 15, 120), 'Ngày AI ghi không khớp')])
def test_numbers_the_sentence_does_not_contain_are_not_counted(tmp_path, ai, reason):
    body = '14/10 An về muộn, tính OT 2h giúp em'                       # không có mẫu đọc sẵn cho câu này
    assert counted(read(body, tmp_path, ('An', 14, 120))) == {(FULL['An'], 14, 120)}
    (tmp_path / 'wrong').mkdir()
    rows = read(body, tmp_path / 'wrong', ai)
    assert counted(rows) == set() and reason in rows[0]['review_reason']


@pytest.mark.parametrize('body', ['Hôm nay An OT 2h', 'An OT 2h tối nay ạ', 'Tối nay An ở lại làm thêm 2 tiếng', 'Báo cáo OT hôm nay\nAn 2h'])
def test_today_in_a_message_sent_after_midnight_is_asked_about(tmp_path, body):
    """0 giờ 20 ngày 20/10: "hôm nay" thường là ca vừa xong của ngày 19."""
    rows = read(body, tmp_path, ('An', 20, 120), at='00:20')
    assert counted(rows) == set() and rows
    (tmp_path / 'evening').mkdir()
    assert counted(read(body, tmp_path / 'evening', ('An', 20, 120))) == {(FULL['An'], 20, 120)}


def test_a_written_date_is_enough_after_midnight(tmp_path):
    assert counted(read('Hôm nay 19/10 An OT 2h', tmp_path, ('An', 19, 120), at='00:20')) == {(FULL['An'], 19, 120)}


@pytest.mark.parametrize('body', ['An OT 2h ngày 24/10', 'Ngày 24/10 An OT 2h', 'An OT 2h thứ 7 24/10'])
def test_overtime_dated_after_the_message_is_a_plan(tmp_path, body):
    rows = read(body, tmp_path, ('An', 24, 120))
    assert counted(rows) == set() and 'nằm sau ngày gửi tin' in rows[0]['review_reason']


@pytest.mark.parametrize('body', [
    'An xin OT 2h tối nay ạ', 'Tối nay An OT 2h được không ạ?', 'An không OT 2h hôm nay nữa ạ', 'Nếu đông khách thì An OT 2h tối nay',
    'Hôm nay An OT 2h bị hủy', 'Chắc tối nay An phải ở lại OT 2h đó chị', 'An định OT 2h hôm nay mà mệt nên thôi ạ',
    'Cho An OT 2h tối nay nhé anh', 'Đừng tính OT 2h hôm nay cho An nha chị', 'Hôm nay An OT 2h là sai ạ'])
def test_a_plan_a_question_or_a_refusal_is_not_worked_time(tmp_path, body):
    rows = read(body, tmp_path, ('An', 20, 120))                        # AI đọc ẩu, coi như đã làm
    assert counted(rows) == set() and rows


@pytest.mark.parametrize('body', ['Hôm qua An nhờ Bình OT 2h', 'Chị An duyệt cho Bình OT 2h hôm qua',
                                  'Hôm qua không phải An mà là Bình OT 2h', 'Hôm qua Bình làm OT 2h giùm An'])
def test_the_person_who_is_only_mentioned_gets_no_hours(tmp_path, body):
    assert counted(read(body, tmp_path, ('An', 19, 120))) <= {(FULL['Bình'], 19, 120)}
    (tmp_path / 'right').mkdir()
    assert (FULL['An'], 19, 120) not in counted(read(body, tmp_path / 'right', ('Bình', 19, 120)))


@pytest.mark.parametrize('body', ['Hôm qua An định OT 2h nhưng về sớm', 'Bỏ OT 2h ngày 14/10 của An giúp em',
                                  'Bếp OT 2h ngày 14/10', 'Hôm qua Sếp OT 2h'])
def test_words_that_are_not_names_do_not_become_contractors(tmp_path, body):
    assert counted(read(body, tmp_path)) == set()


def test_a_report_is_not_mistaken_for_a_request(tmp_path):
    assert counted(read('Em xin báo cáo OT ngày 14/10\nAn 2h', tmp_path)) == {(FULL['An'], 14, 120)}
    (tmp_path / 'forgotten').mkdir()
    rows = read('Đơn không kịp nên An ở lại OT 2h hôm 14/10', tmp_path / 'forgotten')
    assert [(r['employee_name'], r['review_state']) for r in rows] == [(FULL['An'], 'pending')]


def test_overtime_invented_for_an_unrelated_request_is_not_counted(tmp_path):
    rows = read('Em xin phép về sớm 1h hôm nay, không làm bù ạ', tmp_path, ('Yến', 20, 120))
    assert counted(rows) == {(SENDER[1], 20, 0)}                         # chỉ còn dòng về sớm, 0 phút tăng ca
    assert 'không nói tới tăng ca' in next(r for r in rows if r['review_state'] == 'pending')['review_reason']


def test_a_forgotten_person_comes_back_as_a_question(tmp_path):
    rows = read('Ca tối 14/10: An tăng ca 2h, Bình thì 45 phút', tmp_path, ('An', 14, 120))
    assert counted(rows) == {(FULL['An'], 14, 120)}
    waiting = [r for r in rows if r['review_state'] == 'pending']
    assert [(r['employee_name'], r['ot_minutes']) for r in waiting] == [(FULL['Bình'], 45)]


def test_the_person_who_did_not_work_is_not_asked_about(tmp_path):
    rows = read('Ngày 14/10 An không OT, Bình OT 2h', tmp_path)
    assert [(r['employee_name'], r['ot_minutes'], r['review_state']) for r in rows] == [(FULL['Bình'], 120, 'pending')]


def test_a_row_without_a_name_can_be_exported_for_review(tmp_path):
    rows = read('Ngày 14/10 cả team OT 2h', tmp_path)
    assert [r['employee_name'] for r in rows] == ['']
    output = BytesIO()
    export_to_excel(rows, {'month': 10, 'year': 2026, 'snapshot': [], 'ai_settings': {'employee_registry': lab.registry()}},
                    output)
    book = openpyxl.load_workbook(BytesIO(output.getvalue()), data_only=True)
    assert any('chưa đọc được là của ai' in str(value) for row in book['4_CAN_KIEM_TRA'].iter_rows(values_only=True) for value in row)
    assert not any('cả team' in str(value) for row in book['2_CHAM_CONG'].iter_rows(values_only=True) for value in row)


@pytest.mark.parametrize('sentences', ['dev', 'held-out'])
def test_no_simulated_model_mistake_reaches_the_timesheet(sentences):
    report, examples = lab.measure(sentences, per_cell=3, seed=20261227)
    assert examples == {}
    for part in ('documented', 'free'):
        n, outcomes = lab.totals(report['app'][part])
        assert n > 100 and outcomes['leaked'] == 0
        assert lab.totals(report['ai_alone'][part])[1]['leaked'] > n / 2
