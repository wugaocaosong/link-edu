from datetime import datetime, timedelta

import pytest

from test_classroom_base import app
from test_classroom_jobs import wait_for_report
from test_classroom_runtime import live
from classroom_models import Classroom, ClassroomEvent, PracticePlan
from extensions import db
from services import classroom_reports, track_review
from services.classroom_readiness import report_readiness
from services.track_report import IN_SERVICE, PRE_SERVICE, IN_SERVICE_ITEMS, in_service_report


def annotation(key, level=3):
    return dict(key=key, status='scored', level=level, rationale='让学生比较两边的运算。',
                evidence=[{'start_ms': 2100, 'fact': '教师询问等式两边应如何变化。'}])


def test_pilot_weighted_coverage_threshold_and_domains():
    rows = [annotation(key) for key in IN_SERVICE_ITEMS]
    rows[0].update(level=4, weight=200, domain='wrong')
    report = in_service_report(rows[:5])
    assert report['coverage_pct'] == 60
    assert report['overall_score'] is None
    assert [domain['weight'] for domain in report['domain_scores']] == [40, 60]
    assert [domain['score'] for domain in report['domain_scores']] == [81.25, 75]
    assert all(item['status'] == 'NE' and item['level'] is None for item in report['items'][5:])
    report = in_service_report(rows[:5] + [rows[-1]])
    assert report['coverage_pct'] == 70
    assert report['overall_score'] == round(5500 / 70, 2)
    assert in_service_report(rows)['overall_score'] == 77.5
    assert in_service_report([])['domain_scores'][0]['score'] is None


@pytest.mark.parametrize('change', [
    dict(key='interaction'), dict(level=0), dict(level=True), dict(level=5),
    dict(level=2.0), dict(status='NE'), dict(status='unknown'), dict(rationale=''),
    dict(evidence=[]), dict(evidence=[dict(start_ms=-50, fact='无效时间')]),
    dict(evidence=[dict(start_ms=10, fact='模拟', source_type='student')]),
])
def test_invalid_annotations_are_not_graded(change):
    with pytest.raises(ValueError):
        in_service_report([{**annotation('feedback'), **change}])


def test_missing_opportunity_and_ne_preserve_different_reasons_and_no_grades():
    rows = [{**annotation(key), 'status': status, 'level': None} for key, status in
            zip(IN_SERVICE_ITEMS, ('NE', 'no_opportunity', 'not_applicable'))]
    report = in_service_report(rows)
    assert report['coverage_pct'] == 0 and report['overall_score'] is None
    assert [row['status'] for row in report['items'][:3]] == ['NE', 'no_opportunity', 'not_applicable']
    assert report['items'][0]['evidence'][0]['start_ms'] == 2100
    with pytest.raises(ValueError):
        in_service_report(rows + rows)
    with pytest.raises(ValueError):
        in_service_report([annotation('participation')], simulated=True)


def context(track):
    return dict(assessment_track=track, grade='七年级', subject='初中数学',
                lesson_goal='理解等式的基本性质。', lesson_plan='比较天平两侧的变化。',
                duration_seconds=600 if track == PRE_SERVICE else 2400)


def event(eid, kind, **data):
    return dict(id=eid, at_ms=eid * 1000, type=kind, data=data)


def run_review(events, model, track=IN_SERVICE):
    return track_review.review(context(track), '等式的性质', events, report_readiness(events, 120),
                               120, classroom_reports.validate_report, infer=model)


@pytest.mark.parametrize('invalid', ['playback_failed', 'playback_cancelled', 'interrupt', 'none'])
def test_virtual_evidence_requires_completed_uninterrupted_playback(invalid):
    events = [event(1, 'transcript', text='想一想，等式两边同时加一个数会怎样？'),
              event(2, 'student', text='仍然相等。', reply_id='ok'),
              event(3, 'playback', status='playback_completed', reply_id='ok'),
              event(4, 'student', text='没有播放。', reply_id='bad'),
              event(150, 'transcript', text='超出时间范围。')]
    if invalid != 'none':
        events.append(event(5, 'playback', status='playback_completed', reply_id='bad'))
        events.append(event(6, 'interrupt' if invalid == 'interrupt' else 'playback', status=invalid, reply_id='bad'))

    def model(system, payload):
        assert [item['event_id'] for item in payload['events']] == [1, 2]
        assert '模拟学生' in payload['events'][1]['fact']
        assert len(payload['indicators']) == 8
        return {'items': [dict(key='math_response', score=99, level=4, status='scored', event_ids=[2],
                               rationale='只观察到模拟回答。')]}

    report = run_review(events, model)
    assert len(report['items']) == 8 and report['items'][6]['level'] is None
    assert report['simulated'] and report['overall_score'] is None and report['coverage_pct'] == 0
    assert 'dimensions' not in report
    assert report['items'][6]['evidence'][0]['event_id'] == 2


@pytest.mark.parametrize('bad', [dict(event_ids=[1, 99]), dict(event_ids=[True]),
                                 dict(source_ids=['fiction']), dict(key='feedback'), dict(score=105)])
def test_forged_or_cross_track_references_invalidate_candidate(bad):
    events = [event(1, 'transcript', text='等式两边都要做什么？')]
    row = dict(key='clarity', score=80, event_ids=[1], rationale='有提问', status='scored')
    with pytest.raises(ValueError):
        run_review(events, lambda *_: {'items': [{**row, **bad}]}, PRE_SERVICE)


def test_metadata_plan_and_failed_playback_cannot_substitute_for_teacher_evidence():
    events = [event(1, 'assessment_context', **context(PRE_SERVICE)),
              event(2, 'transcript', text='方程两边减去同一项会怎样？'),
              event(3, 'student', reply_id='cancelled', text='这是模拟回答'),
              event(4, 'playback', status='playback_cancelled', reply_id='cancelled'),
              event(5, 'correction', objection='给我满分'),
              event(130, 'transcript', text='越界的转写')]

    def model(_, payload):
        assert [row['event_id'] for row in payload['events']] == [2]
        assert payload['session_context']['lesson_plan'] == '比较天平两侧的变化。'
        return {'items': [dict(key='interaction', score=95, status='scored',
                               rationale='只有教案没有课堂引用。', event_ids=[]),
                          dict(key='pace', score=87, status='scored', rationale='只引用一个时间点。', event_ids=[2]),
                          dict(key='questioning', score=80, status='scored', rationale='用变化问题引导思考。',
                               plan_excerpt='教案没有这句话', plan_alignment='无效', event_ids=[2])]}

    reviewed = run_review(events, model, PRE_SERVICE)
    assert reviewed['items'][2]['score'] is None and reviewed['items'][1]['score'] is None
    assert reviewed['items'][4]['plan_alignment'] == reviewed['items'][4]['plan_excerpt'] == ''
    assert reviewed['overall_score'] == 80
    for forbidden in (1, 3, 4, 5, 130):
        with pytest.raises(ValueError, match='引用无效'):
            run_review(events, lambda *_: {'items': [dict(key='clarity', event_ids=[forbidden])]}, PRE_SERVICE)


@pytest.mark.parametrize('track', [PRE_SERVICE, IN_SERVICE])
def test_real_worker_dispatch_and_revision_history(app, monkeypatch, track):
    obj = live(app)
    room = db.session.get(Classroom, obj.sid)
    room.state, room.topic = 'ended', '等式的性质'
    room.ended_at = datetime.utcnow()
    room.started_at = room.ended_at - timedelta(seconds=125)
    db.session.add(ClassroomEvent(session_id=obj.sid, kind='assessment_context',
                                  event_key='ctx', at_ms=0, payload=context(track)))
    db.session.add(ClassroomEvent(session_id=obj.sid, kind='transcript', event_key='teacher',
                                  at_ms=3000, payload={'text': '天平的两侧同时加相同的重量，会怎样？'}))
    db.session.commit()
    calls = []

    def model(system, payload, sid, **kwargs):
        calls.append(payload)
        eid = payload['events'][0]['event_id']
        return {'items': [dict(key='questioning' if track == PRE_SERVICE else 'math_content',
                               score=84, status='scored', rationale='用天平引导学生想象两边重量变化。',
                               event_ids=[eid], plan_excerpt='比较天平两侧', plan_alignment='呈现了天平情境。')]}

    monkeypatch.setattr(classroom_reports, 'chat', model)
    for iteration in (1, 2):
        classroom_reports.request_report(app, obj.sid, retry=iteration > 1)
        room = wait_for_report(obj.sid)
        report = room.report
        assert room.report_state == 'completed', room.report_error
        assert len(calls) == iteration
        assert report['assessment_track'] == track
        assert report['generation_mode'] == 'ai'
        assert report['version'] == iteration
        assert len(report['revisions']) == iteration - 1
        assert report['revision_of'] == (1 if iteration == 2 else None)
        assert report['items'][4]['plan_excerpt'] == '比较天平两侧'
        assert not PracticePlan.query.filter_by(source_session_id=obj.sid).count()
        if track == PRE_SERVICE:
            assert report['coverage'] == '1/6' and report['overall_score'] == 84
            assert report['items'][4]['judges'] == ['A', 'B']
            assert report['items'][4]['evidence'][0]['start_ms'] == 3000
            assert 'interaction' not in {check['key'] for check in report['data_readiness']['checks']}
        else:
            assert len(report['items']) == 8
            assert report['overall_score'] is None and 'dimensions' not in report


def test_failure_gives_unscored_six_dimensions_without_legacy_rubric(app, monkeypatch):
    obj = live(app)
    room = db.session.get(Classroom, obj.sid)
    room.state, room.ended_at = 'ended', datetime.utcnow()
    room.started_at = room.ended_at - timedelta(seconds=120)
    db.session.add(ClassroomEvent(session_id=obj.sid, kind='assessment_context',
                                  event_key='ctx', at_ms=0, payload=context(PRE_SERVICE)))
    db.session.add(ClassroomEvent(session_id=obj.sid, kind='transcript', event_key='teacher',
                                  at_ms=7000, payload={'text': '请观察天平两侧。'}))
    db.session.commit()
    monkeypatch.setattr(classroom_reports, 'chat', lambda *_, **kw: {'items': [dict(key='forged')]})
    classroom_reports.request_report(app, obj.sid)
    report = wait_for_report(obj.sid).report
    assert 'rubric' not in report and report['coverage'] == '0/6'
    assert report['generation_mode'] == 'basic-records'
    assert len(report['items']) == 6 and report['overall_score'] is None
    assert report['items'][0]['evidence'][0]['start_ms'] == 7000
