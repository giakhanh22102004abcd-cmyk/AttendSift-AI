"""Server-side, read-only presentation of attendance decisions and demo totals."""
from datetime import datetime, timedelta, timezone

from ..utils.excel_export import needs_excel_review

EVENT_FIELDS = frozenset({
    'event_id', 'result_id', 'source_id', 'person_id', 'employee_id',
    'employee_name', 'display_name', 'event_date', 'event_type', 'event_subtype',
    'reason', 'hours_compensation', 'minutes_not_compensated', 'minutes_compensated',
    'paid_break_minutes', 'ot_minutes', 'ot_used_minutes', 'ot_credit_date',
    'leave_days', 'start_time', 'end_time', 'source_message_ids',
    'identity_evidence', 'source_employee_name', 'classification', 'classification_reason',
    'review_state', 'review_reason', 'validation_errors', 'validation_warnings',
    'is_excluded', 'source_only',
})
LIST_FIELDS = frozenset({'source_message_ids', 'validation_errors', 'validation_warnings'})


def public_fields(value, names):
    return {key: value[key] for key in names if key in value}


def source_view(message):
    return {key: value for key in ('message_id', 'name', 'send_time', 'body')
            if isinstance((value := message.get(key)), (str, int, float, bool)) or value is None}


def roster_view(roster):
    if not isinstance(roster, dict):
        return None
    return {'revision': roster.get('revision'), 'employees': [
        {key: employee.get(key) for key in ('id', 'full_name', 'employee_code', 'chatwork_account_id', 'active', 'official_from')}
        for employee in roster.get('employees', [])]}


def event_view(event):
    view = {}
    for key in EVENT_FIELDS & event.keys():
        value = event[key]
        if key in LIST_FIELDS:
            view[key] = [item for item in value if isinstance(item, str)] if isinstance(value, list) else []
        elif value is None or isinstance(value, (str, int, float, bool)):
            view[key] = value
    excluded = bool(event.get('is_excluded') or event.get('source_only'))
    held = not excluded and (needs_excel_review(event) or
                            event.get('classification') not in {'official', 'contractor'})
    view['display'] = {'pending': bool(held), 'excluded': excluded,
                       'pending_official': bool(held and event.get('classification') == 'official'),
                       'label': 'Đã loại' if excluded else 'Cần kiểm tra' if held else
                                'Đã xác nhận' if event.get('review_state') == 'confirmed' else 'Hợp lệ'}
    return view


def demo_dashboard(tick=0):
    tick = max(0, min(int(tick), 1000000))
    now = datetime.now(timezone(timedelta(hours=7)))
    day = now.date().isoformat()
    types = ['Tăng ca', 'Tăng ca', 'Tăng ca', 'Đi trễ', 'Về sớm', 'Nghỉ', 'Làm bù']
    rows, snapshot = [], []
    for index in range(86 + tick % 7):
        kind = types[index % len(types)]
        pending = index % 11 == 0
        row = event_view(dict(
            event_id=f'DEMO-E{index}', employee_name='Quân' if pending else f'Nhân viên Demo {index+1}',
            source_message_ids=[f'DEMO-S{index}'], event_type=kind,
            classification='unresolved' if pending else 'contractor' if index % 7 == 0 else 'official',
            review_state='pending' if pending else 'confirmed',
            review_reason='Tên Quân chưa xác định được duy nhất một nhân viên.' if pending else '',
            event_date=day, ot_minutes=120 if kind == 'Tăng ca' else 0,
            reason='Nội dung minh họa, không phải dữ liệu người dùng.'))
        rows.append(row)
        snapshot.append(dict(message_id=f'DEMO-S{index}', name='Người báo cáo Demo',
                             send_time=now.isoformat(),
                             body=f"Ngày {day}: {row['employee_name']} báo {kind}. Tin giả lập."))
    people = [dict(id=row['employee_name'], name=row['employee_name'], classification=row['classification'],
                   ot=row['ot_minutes'], leave=0, count=1)
              for row in rows if not row['display']['pending']]
    sessions = [dict(status=status, session_id=f'DEMO-{i}', month=now.month, year=now.year)
                for i, status in enumerate(['exported', 'review', 'ready', 'exported', 'prepared', 'failed', 'exported'])]
    return dict(sync=dict(message_count=1248+tick, room_id='demo', room_name='Phòng minh họa — dữ liệu giả lập',
                          last_successful_sync=now.isoformat()),
                employees=[dict(active=True) for _ in range(32)], sessions=sessions, latest=sessions[0],
                messages=[dict(send_time=(now-timedelta(days=(i*i+7*i) % 14)).isoformat()) for i in range(180+tick % 20)],
                rows=rows, snapshot=snapshot,
                people_summary=dict(people=people, pending=sum(row['display']['pending'] for row in rows)),
                history=dict(success_count=56+tick, failed_count=2, sync_count=14,
                             recent_events=[dict(action_time=(now-timedelta(hours=i**1.2*4)).isoformat(),
                                                 action_type=['sync', 'analyze', 'export'][i % 3],
                                                 status='failed' if i % 9 == 0 else 'success') for i in range(20)]))


def register_presentation(app):
    from flask import jsonify, request

    @app.get('/api/dashboard/demo')
    def dashboard_demo():
        return jsonify(success=True, data=demo_dashboard(request.args.get('tick', 0)))
