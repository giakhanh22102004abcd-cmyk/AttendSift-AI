"""Bộ nhớ tạm của một lượt phân tích: chỉ để nhanh hơn, không đổi kết quả và không giữ lại tin nhắn."""
import random

import pytest

from src.services import analysis_run as run
from src.services import identity_context, personnel_policy, source_reconciliation
from src.services.analysis_run import analysis_run, once
from tools import measure_ai_errors as lab


def test_a_result_is_computed_once_and_forgotten_after_the_run():
    calls = []
    count = lambda: calls.append(1) or len(calls)                       # noqa: E731
    with analysis_run():
        assert [once(count, 'demo', 1), once(count, 'demo', 1), once(count, 'demo', 2)] == [1, 1, 2]
        with analysis_run():                                            # lượt lồng nhau dùng chung lượt ngoài
            assert once(count, 'demo', 1) == 1
        kept = run._RESULTS.get()
        assert kept
    assert kept == {} and run._RESULTS.get() is None
    assert [once(count, 'demo', 1), once(count, 'demo', 1)] == [3, 4]   # ngoài lượt: tính lại như bình thường


def test_nothing_is_kept_when_the_run_fails():
    with pytest.raises(ValueError):
        with analysis_run():
            once(lambda: 'nội dung tin', 'demo')
            kept = run._RESULTS.get()
            raise ValueError
    assert kept == {} and run._RESULTS.get() is None


def test_two_snapshots_in_one_run_are_not_mixed_up():
    first, second = ([{'message_id': 'M1', 'name': name}] for name in ('Lan Demo', 'Khoa Demo'))
    with analysis_run():
        names = [identity_context.identity_hints(snapshot)[0]['employee_name'] for snapshot in (first, second, first)]
    assert names == ['Lan Demo', 'Khoa Demo', 'Lan Demo']


def test_the_timesheet_is_the_same_with_and_without_it(tmp_path, monkeypatch):
    rng, messages = random.Random(11), []
    shapes = [*lab.DOCUMENTED, *lab.FREE['dev']]
    for index in range(120):
        message = getattr(lab.Maker(rng), rng.choice(shapes))()
        message.message_id = f'M{index:06d}'
        messages.append(message)
    answers = {m.message_id: [lab.answer(m, t) for t in m.truths if t.asked_of_ai] for m in messages}
    volatile = {'session_id', 'result_id', 'created_at', 'updated_at'}
    results = []
    for folder in ('fast', 'plain'):
        (tmp_path / folder).mkdir()
        rows = lab.run_month(messages, answers, tmp_path / folder)
        results.append([{k: v for k, v in row.items() if k not in volatile} for row in rows])
        for module in (identity_context, source_reconciliation, personnel_policy):
            monkeypatch.setattr(module, 'once', lambda compute, *key, **owner: compute())
    assert len(results[0]) > 120 and results[0] == results[1]
