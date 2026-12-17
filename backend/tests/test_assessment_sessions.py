"""Exercise track selection, reconnection and the live loop without external providers."""
from datetime import datetime, timedelta

import pytest

import classroom_routes
from classroom_models import Classroom, ClassroomEvent
from extensions import db
from models import TrainingSession, User
from services import classroom_runtime as runtime
from services.assessment_context import IN_SERVICE, PRE_SERVICE, get_context
from test_classroom_api import headers
from test_classroom_base import app
from test_classroom_runtime import Socket


SESSIONS = '/api/classroom/sessions'
CONSENT = {'audio_consent': True, 'camera_consent': True}
LESSON = dict(CONSENT, assessment_track=PRE_SERVICE, grade='七年级', subject='初中数学',
              topic='一元一次方程', lesson_goal='能说明等式两边同时加上同一个数的依据。')


@pytest.fixture
def client(app):
    db.session.add(User(id=1, account='teacher', name='试讲者', password_hash='unused'))
    db.session.commit()
    return app.test_client()


def create(client, **overrides):
    return client.post(SESSIONS, headers=headers(1), json={**LESSON, **overrides})


@pytest.mark.parametrize(('track', 'mode', 'seconds'), [
    (PRE_SERVICE, 'full', 600), (PRE_SERVICE, 'fragment', 480), (IN_SERVICE, 'full', 2400),
])
def test_context_is_immutable_and_resumes(client, track, mode, seconds):
    args = dict(assessment_track=track, mode=mode, lesson_plan='教案' * 2000, duration_seconds=1)
    response = create(client, **args)
    assert response.status_code == 201
    sid = response.json['session_id']
    assert response.json['duration_seconds'] == seconds
    assert create(client, **args).json['session_id'] == sid
    context = get_context(db.session.get(Classroom, sid))
    assert context['grade'] == '七年级'
    assert context['lesson_goal'] == LESSON['lesson_goal']
    assert context['lesson_plan'] == args['lesson_plan']
    assert create(client, **{**args, 'topic': '三角形'}).status_code == 409
    assert create(client, assessment_track=IN_SERVICE if track == PRE_SERVICE else PRE_SERVICE).status_code == 409
    assert client.post(SESSIONS, headers=headers(1), json=CONSENT).status_code == 409
    url = f'{SESSIONS}/{sid}'
    assert client.post(url+'/pause', headers=headers(1)).status_code == 200
    assert client.post(url+'/resume', headers=headers(1)).status_code == 200
    assert client.get(url, headers=headers(2)).status_code == 404
    detail = client.get(url, headers=headers(1)).json
    assert {k: detail[k] for k in context} == context
    assert [e['data'] for e in detail['events'] if e['type'] == 'assessment_context'] == [context]
    assert client.get(SESSIONS, headers=headers(1)).json['items'][0]['assessment_track'] == track
    assert detail['scenario']['grade'] == context['grade']
    assert detail['scenario']['objective'] == context['lesson_goal']
    assert len(detail.get('judges', [])) == (3 if track == PRE_SERVICE else 0)
    assert len(detail['scenario']['students']) == (0 if track == PRE_SERVICE else 3)


def test_validation_and_untracked_sessions(client):
    for invalid in [
        {'assessment_track': 'full'}, {'assessment_track': None},
        {'topic': ''}, {'topic': ['test']}, {'lesson_goal': '  '}, {'lesson_goal': '字' * 501},
        {'lesson_plan': {}}, {'lesson_plan': '字' * 4001}, {'grade': '小学三年级'},
        {'subject': '其他'}, {'study_attempt': 1}, {'practice_plan_id': 2},
        {'assessment_track': IN_SERVICE, 'mode': 'fragment'},
    ]:
        assert create(client, **invalid).status_code == 400
    assert create(client, lesson_plan='a' * 66000).status_code == 413
    assert Classroom.query.count() == 0
    legacy = client.post(SESSIONS, headers=headers(1), json=CONSENT).json
    assert 'assessment_track' not in legacy
    assert get_context(db.session.get(Classroom, legacy['session_id'])) == {}
    assert create(client).status_code == 409


def test_pre_service_keeps_teacher_evidence_but_never_starts_a_student_turn(app, client):
    sid = create(client).json['session_id']
    obj = runtime.LiveClassroom(app, Socket(), db.session.get(Classroom, sid))
    obj.worker = lambda fn: pytest.fail('Student generation and speech must remain off')
    obj.dispatch('asr_ready', object())
    assert obj.ws.messages[-1]['students'] == []
    assert [judge['id'] for judge in obj.ws.messages[-1]['judges']] == ['A', 'B', 'C']
    obj.handle_asr({'type': 'final', 'item_id': 'asr1', 'transcript': '小明，你是怎么想的？', 'speech_seconds': 28})
    assert not obj.needs_evaluation() and not obj.can_ask()
    obj.incoming({'type': 'pose', 'event_id': 'pose1', 'data': {'present': True}})
    obj.incoming({'type': 'student_interact', 'event_id': 'click', 'student_id': 'ming'})
    assert obj.ws.messages[-1]['status'] == 'unavailable' and obj.manual_queue.pending is None
    obj.incoming({'type': 'select_student', 'event_id': 'call', 'student_id': 'ming'})
    obj.incoming({'type': 'playback_done', 'event_id': 'fake'})
    obj.generate()
    obj.dispatch('decision', (obj.revision, 'ming', False, {'action': 'answer', 'student_id': 'ming'}))
    assert obj.pending is None and not obj.speaking
    events = ClassroomEvent.query.filter_by(session_id=sid).all()
    assert {e.kind for e in events} == {'assessment_context', 'transcript', 'pose'}


def test_simulation_uses_junior_math_context_and_playback_receipt(app, client, monkeypatch):
    sid = create(client, assessment_track=IN_SERVICE).json['session_id']
    obj = runtime.LiveClassroom(app, Socket(), db.session.get(Classroom, sid))
    obj.dispatch('asr_ready', object())
    assert len(obj.ws.messages[-1]['students']) == 3
    assert obj.image_interval == 60
    obj.handle_asr({'type': 'final', 'item_id': 'asr1', 'transcript': '小雨，等式两边能同时加三吗？'})
    obj.teacher_speaking = True
    obj.incoming({'type': 'student_interact', 'event_id': 'click', 'student_id': 'yu'})
    assert not obj.start_queued_interaction()
    obj.teacher_speaking = False
    captured = {}

    def generate(system, payload, *args, **kwargs):
        captured.update(payload)
        return {'action': 'followup', 'student_id': 'yu', 'text': '如果只给等式左边加三，等式还成立吗？'}

    monkeypatch.setattr(runtime, 'chat_stream', generate)
    obj.worker = lambda work: work()
    assert obj.start_queued_interaction()
    while not obj.inbox.empty():
        obj.dispatch(*obj.inbox.get_nowait())
    assert captured['scenario']['grade'] == '七年级'
    assert captured['scenario']['objective'] == LESSON['lesson_goal']
    assert captured['reference_only'] == [] and captured['disclosure'] == []
    assert captured['named_student'] == 'yu'
    obj.worker = lambda work: None
    obj.start_reply(obj.pending)
    assert ClassroomEvent.query.filter_by(kind='student').one().payload['simulated'] is True
    obj.incoming({'type': 'playback_done', 'event_id': 'bad', 'reply_id': 'bad'})
    assert ClassroomEvent.query.filter_by(kind='playback').count() == 0
    obj.incoming({'type': 'playback_done', 'event_id': 'done', 'reply_id': obj.reply_id})
    assert ClassroomEvent.query.filter_by(kind='playback').one().payload['status'] == 'playback_completed'


def test_simulation_restores_rolling_proactive_limit_after_reconnect(app, client):
    sid = create(client, assessment_track=IN_SERVICE).json['session_id']
    room = db.session.get(Classroom, sid)
    for i in range(6):
        db.session.add(ClassroomEvent(session_id=sid, event_key=f'question-{i}', kind='question',
                                      at_ms=(30 + i * 60) * 1000, payload={'student_id': 'yu'}))
    db.session.add(ClassroomEvent(session_id=sid, event_key='teacher-1', kind='transcript', at_ms=400000,
                                  payload={'text': '下面看等式的第二个性质。', 'speech_seconds': 21}))
    db.session.commit()
    obj = runtime.LiveClassroom(app, Socket(), room)
    obj.elapsed = lambda: 629
    assert not obj.can_ask()
    obj.elapsed = lambda: 630
    assert obj.can_ask()
    obj.question_count = 24
    assert not obj.can_ask()


@pytest.mark.parametrize(('statement', 'student', 'action'), [
    ('等式两边同时加上同一个数，所得结果仍然相等。', 'yu', 'raise'),
    ('小林，等式两边同时加三，等式还成立吗？', 'lin', 'answer'),
])
def test_simulation_spontaneous_and_named_turns(app, client, monkeypatch, statement, student, action):
    sid = create(client, assessment_track=IN_SERVICE).json['session_id']
    obj = runtime.LiveClassroom(app, Socket(), db.session.get(Classroom, sid))
    obj.elapsed = lambda: 1220
    obj.handle_asr({'type': 'final', 'item_id': 'teacher', 'transcript': statement, 'speech_seconds': 25})
    obj.worker = lambda fn: fn()

    def generate(system, payload, *args, **kwargs):
        assert payload['allow_proactive']
        assert payload['named_student'] == ('lin' if action == 'answer' else None)
        return {'action': action, 'student_id': student, 'text': '加负数也可以吗？' if action == 'raise' else '成立，两边的变化量相等。'}

    monkeypatch.setattr(runtime, 'chat_stream', generate)
    obj.generate()
    while not obj.inbox.empty():
        obj.dispatch(*obj.inbox.get_nowait())
    assert obj.pending and obj.pending['action'] == action and obj.pending['student_id'] == student
    assert not obj.speaking
    obj.worker = lambda fn: None
    if action == 'raise':
        assert ClassroomEvent.query.filter_by(kind='question').one().payload['student_id'] == student
        assert not obj.pending.get('invited')
        obj.incoming({'type': 'select_student', 'event_id': 'call', 'student_id': student})
    else:
        obj.start_reply(obj.pending)
    assert obj.speaking
    assert ClassroomEvent.query.filter_by(kind='student').one().payload['student_id'] == student


def test_judges_receive_live_asr_without_a_tts_or_student_dependency(app, client, monkeypatch):
    sid = create(client).json['session_id']
    room = db.session.get(Classroom, sid)
    room.started_at -= timedelta(seconds=45)
    db.session.commit()
    obj = runtime.LiveClassroom(app, Socket(), room)
    monkeypatch.setattr(runtime, 'request_report', lambda *args: None)
    obj.worker = lambda fn: pytest.fail('A judge should never trigger a student worker')

    class ASR:
        def finish(self):
            obj.put('asr_event', {'type': 'finished'})

        def drain_expired(self, *args):
            return False

        def close(self):
            pass

    def connect():
        obj.put('asr_ready', ASR())
        obj.put('asr_event', {'type': 'final', 'item_id': 'q1', 'transcript': '小雨，你有什么思路？'})

    turns = iter([None, '{"type":"finish","event_id":"end"}', None])
    obj.last_voice -= 2
    obj.connect_asr = connect
    obj.ws.receive = lambda timeout: next(turns)
    obj.run()
    assert [m['type'] for m in obj.ws.messages if m['type'] in ('connected', 'ready', 'ended')] == [
        'connected', 'ready', 'ended']
    assert ClassroomEvent.query.filter_by(kind='transcript').one().payload['text'] == '小雨，你有什么思路？'
    assert room.state == 'ended'


def test_http_finish_keeps_long_class_duration(client, monkeypatch):
    sid = create(client, assessment_track=IN_SERVICE).json['session_id']
    room = db.session.get(Classroom, sid)
    room.started_at -= timedelta(minutes=38)
    db.session.commit()
    requested = []
    monkeypatch.setattr(classroom_routes, 'request_report', lambda app, sid: requested.append(sid))
    assert client.post(f'{SESSIONS}/{sid}/finish', headers=headers(1)).status_code == 202
    assert db.session.get(TrainingSession, sid).duration_minutes == 38
    assert requested == [sid]


def test_live_loop_continues_past_ten_minutes_to_forty(app, client, monkeypatch):
    sid = create(client, assessment_track=IN_SERVICE).json['session_id']
    room = db.session.get(Classroom, sid)
    room.started_at = datetime.utcnow() - timedelta(minutes=11)
    db.session.commit()
    obj = runtime.LiveClassroom(app, Socket(), room)
    obj.connect_asr = lambda: None
    turns = []
    requested = []
    monkeypatch.setattr(runtime, 'request_report', lambda app, sid: requested.append(sid))

    def receive(timeout):
        turns.append(True)
        assert len(turns) <= 2
        if len(turns) == 2:
            room.started_at -= timedelta(minutes=29)

    obj.ws.receive = receive
    obj.run()
    assert len(turns) == 2 and requested == [sid]
    assert db.session.get(TrainingSession, sid).duration_minutes == 40
