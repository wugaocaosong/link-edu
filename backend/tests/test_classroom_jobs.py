import pytest
import threading
import time
from extensions import db
from classroom_models import ClassroomEvent, Classroom, PracticePlan
from services import classroom_reports as reports
from test_classroom_base import app
from test_classroom_runtime import live
from test_classroom_api import headers

@pytest.fixture(autouse=True)
def synthetic_report_context(monkeypatch):
    monkeypatch.setattr(reports, 'report_theory_context', lambda **kwargs: ([], {}))
    monkeypatch.setattr(reports, 'chat', lambda *args, **kwargs: {'coaching_focuses': []})


def wait_for_report(sid):
    until=time.monotonic()+4
    while time.monotonic()<until:
        if sid not in reports.jobs:
            db.session.expire_all()
            return db.session.get(Classroom,sid)
        time.sleep(.01)
    raise AssertionError('Report job did not finish')

def test_finish_is_idempotent_and_correction_has_no_fixed_bonus(app,monkeypatch):
    obj=live(app)
    from test_classroom_readiness import seed_sufficient
    seed_sufficient(obj.sid)
    row=ClassroomEvent(session_id=obj.sid,event_key='authored-fixture',kind='transcript',at_ms=20000,payload={'text':'测试场景：整体必须平均分'})
    db.session.add(row);db.session.commit(); eid=row.id
    started=threading.Event(); release=threading.Event(); calls=[]
    def fake_chat(*a,**kw):
        calls.append(1);started.set();release.wait(timeout=3)
        return {'coaching_focuses': [{'key': 'analysis_inquiry', 'observation': '合成课堂观察',
            'recommendation': '请学生解释为什么需要平均分。', 'evidence_ids': [eid]}]}
    monkeypatch.setattr(reports,'chat',fake_chat)
    c=app.test_client();url=f'/api/classroom/sessions/{obj.sid}'
    assert c.post(url+'/finish',headers=headers(1)).status_code==202
    assert started.wait(timeout=2)
    assert c.post(url+'/finish',headers=headers(1)).status_code==202
    release.set()
    room=wait_for_report(obj.sid)
    assert len(calls)==1 and room.report_version==1 and room.report['overall_score'] is None
    first_plan=PracticePlan.query.filter_by(source_session_id=obj.sid,source_report_version=1).one()
    assert first_plan.source_event_ids==[eid] and first_plan.status=='suggested'
    c.post(url+'/finish',headers=headers(1))
    assert len(calls)==1
    c.post(url+'/report',headers=headers(1),json={'objection':'请核对时间20秒'})
    room=wait_for_report(obj.sid)
    assert len(calls)==2 and room.report_version==2 and room.report['overall_score'] is None
    db.session.refresh(first_plan)
    assert first_plan.status=='superseded'
    assert PracticePlan.query.filter_by(source_session_id=obj.sid,source_report_version=2).count()==1
    assert ClassroomEvent.query.filter_by(session_id=obj.sid,kind='correction').count()==1

def test_empty_classroom_still_generates_report_with_text_only_gaps(app,monkeypatch):
    obj=live(app)
    monkeypatch.setattr(reports,'report_theory_context',lambda **k:([],{}))
    monkeypatch.setattr(reports,'chat',lambda *a,**k:{'coaching_focuses':[]})
    app.test_client().post(f'/api/classroom/sessions/{obj.sid}/finish',headers=headers(1))
    room=wait_for_report(obj.sid)
    assert room.report_state=='completed' and room.report is not None and room.report_version==1
    assert room.report['generation_mode']=='basic-records'
    assert room.report['overall_score'] is None
    assert room.report['data_readiness']['reasons']


def test_failed_report_needs_explicit_retry_not_repeated_finish(app, monkeypatch):
    obj = live(app)
    from test_classroom_readiness import seed_sufficient
    seed_sufficient(obj.sid)
    calls = []
    def fail(*args, **kwargs):
        calls.append(1)
        raise ValueError('合成评审失败')
    monkeypatch.setattr(reports, 'chat', fail)
    client = app.test_client()
    url = f'/api/classroom/sessions/{obj.sid}'
    client.post(url + '/finish', headers=headers(1))
    completed = wait_for_report(obj.sid)
    assert completed.report_state == 'completed'
    assert completed.report['generation_mode'] == 'basic-records'
    stages = [e.payload['stage'] for e in ClassroomEvent.query.filter_by(session_id=obj.sid, kind='report_stage').order_by(ClassroomEvent.id).all()]
    assert stages == ['checking', 'preparing', 'judging', 'completed']
    client.post(url + '/finish', headers=headers(1))
    wait_for_report(obj.sid)
    assert len(calls) == 1
    client.post(url + '/report', headers=headers(1), json={})
    wait_for_report(obj.sid)
    assert len(calls) == 2

def test_invalid_json_and_no_cache(app):
    obj=live(app); c=app.test_client()
    assert c.post('/api/classroom/sessions',headers=headers(1),json=[]).status_code==400
    assert c.get('/api/classroom/sessions',headers=headers(1)).headers['Cache-Control']=='no-store'
    assert c.get('/api/classroom/sessions').status_code==401

def test_finish_recovers_already_closed_runtime(app):
    from services.classroom_runtime import ACTIVE
    obj=live(app);obj.closed.set();ACTIVE[obj.sid]=obj
    try:
        response=app.test_client().post(f'/api/classroom/sessions/{obj.sid}/finish',headers=headers(1))
        assert response.status_code==202 and response.json.get('state')!='draining'
        assert wait_for_report(obj.sid).state=='ended'
    finally:
        ACTIVE.pop(obj.sid,None)

def test_delete_only_owned_report_preserves_evidence_and_version(app):
    obj = live(app)
    client = app.test_client()
    url = f'/api/classroom/sessions/{obj.sid}'
    client.post(url + '/finish', headers=headers(1))
    room = wait_for_report(obj.sid)
    version = room.report_version
    count = ClassroomEvent.query.filter_by(session_id=obj.sid).count()
    assert client.delete(url + '/report', headers=headers(2)).status_code == 404
    assert client.delete(url + '/report?version=0', headers=headers(1)).status_code == 409
    room.report_state = 'running'
    db.session.commit()
    assert client.delete(url + '/report', headers=headers(1)).status_code == 409
    room.report_state = 'completed'
    db.session.commit()
    assert client.delete(url + f'/report?version={version}', headers=headers(1)).status_code == 204
    assert client.delete(url + '/report', headers=headers(1)).status_code == 204
    detail = client.get(url, headers=headers(1)).json
    assert detail['report'] is None and detail['report_state'] == 'deleted'
    assert detail['report_version'] == version and len(detail['events']) == count
    client.post(url + '/finish', headers=headers(1))
    assert client.get(url, headers=headers(1)).json['report'] is None
