"""Exercise the private manual-review boundary with a real login and a temporary database."""
import pytest
from werkzeug.security import generate_password_hash

from test_classroom_base import app
from classroom_models import Classroom, ClassroomEvent, PracticePlan
from extensions import db
from models import AiFeedback, TrainingSession, User


URL = '/api/classroom/in-service/review'
DURATION = 40 * 60 * 1000


@pytest.fixture
def teacher(app):
    credentials = {'account': 'local-math-reviewer', 'password': 'test-only-math-lesson'}
    db.session.add(User(account=credentials['account'], name='初中数学教师', role='teacher',
                        password_hash=generate_password_hash(credentials['password'])))
    db.session.commit()
    client = app.test_client()
    login = client.post('/api/auth/login', json=credentials)
    assert login.status_code == 200, login.json
    return client, {'Authorization': 'Bearer ' + login.json['access_token']}


def annotation(key, level, at, fact):
    return dict(key=key, level=level, status='scored',
                rationale='录像中可以核对该项具体教学行为。', next_step='再请学生说明推理依据。',
                evidence=[dict(start_ms=at, end_ms=at + 2500, fact=fact)])


@pytest.fixture
def lesson():
    return dict(assessment_track='in_service_lesson', rubric_version='in-service-math-v0.2',
                complete_recording=True, simulated=False, duration_ms=DURATION,
                subject='初中数学', grade='七年级', topic='等式的性质',
                lesson_goal='能说明等式两边同时加同一个数后仍然相等。',
                items=[
                    annotation('alignment', 3, 3000, '教师用天平介绍等式两侧变化的观察任务。'),
                    annotation('organization', 3, 59000, '教师布置同桌实验并说明汇报时间。'),
                    annotation('participation', 3, 180000, '两位同学依次解释两侧砝码的变化。'),
                    annotation('feedback', 3, 196000, '教师追问只增加一侧砝码的结果。'),
                    annotation('math_content', 4, 480000, '教师将天平状态与等式逐一对应。'),
                    dict(key='math_reasoning_expression', status='NE', level=None, rationale='讨论音轨缺失。'),
                    dict(key='math_response', status='no_opportunity', level=None, rationale='未观察到第二次展示机会。'),
                    annotation('math_accuracy', 2, DURATION - 2500, '教师板书省略了同加一个数的条件。'),
                ])


def test_annotations_require_login(app, lesson):
    assert app.test_client().post(URL, json=lesson).status_code == 401


def test_coverage_threshold_domains_and_isolated_result(teacher, lesson):
    client, headers = teacher
    # A caller must not be able to override any server-owned weight, threshold or score.
    lesson.update(overall_score=100, coverage_pct=100, min_coverage_pct=0)
    lesson['items'][0]['weight'] = 99
    result = client.post(URL, json=lesson, headers=headers)
    assert result.status_code == 200, result.json
    report = result.json
    assert report['assessment_track'] == 'in_service_lesson'
    assert report['rubric_version'] == 'in-service-math-v0.2'
    assert report['review_type'] == 'manual' and report['simulated'] is False
    assert report['coverage_pct'] == 70
    # 4 general items at 3/4, math content at 4/4, accuracy at 2/4.
    assert report['overall_score'] == 78.57
    assert [(d['weight'], d['score']) for d in report['domain_scores']] == [(40, 75), (60, 83.33)]
    assert report['items'][5]['level'] is None and report['items'][5]['status'] == 'NE'
    assert report['items'][6]['status'] == 'no_opportunity'
    assert report['items'][-1]['evidence'][0]['end_ms'] == DURATION

    lesson['items'].pop()
    partial = client.post(URL, headers=headers, json=lesson)
    assert partial.status_code == 200, partial.json
    assert partial.json['coverage_pct'] == 60
    assert partial.json['overall_score'] is None
    assert len(partial.json['items']) == 8 and partial.json['items'][-1]['level'] is None
    assert partial.json['domain_scores'][1]['score'] == 100
    assert client.get('/api/classroom/sessions', headers=headers).json['items'] == []
    assert all(table.query.count() == 0 for table in
               (Classroom, ClassroomEvent, TrainingSession, AiFeedback, PracticePlan))


@pytest.mark.parametrize('changes', [
    {'assessment_track': 'pre_service_microteaching'}, {'rubric_version': 'link-six-dimensions-v1'},
    {'simulated': True}, {'complete_recording': False}, {'duration_ms': True},
    {'grade': '小学三年级'}, {'subject': '信息科技'},
])
def test_no_cross_track_or_incomplete_recording(teacher, lesson, changes):
    client, headers = teacher
    response = client.post(URL, headers=headers, json={**lesson, **changes})
    assert response.status_code == 400 and response.json['message']


@pytest.mark.parametrize('changes', [
    {'event_id': 42}, {'simulated': True}, {'source_type': 'student'},
    {'start_ms': -1}, {'start_ms': 10000, 'end_ms': 9999},
    {'start_ms': DURATION, 'end_ms': DURATION}, {'end_ms': DURATION + 1},
    {'start_ms': True}, {'fact': '   '},
])
def test_requires_local_real_video_location_and_fact(teacher, lesson, changes):
    client, headers = teacher
    lesson['items'][0]['evidence'][0].update(changes)
    response = client.post(URL, headers=headers, json=lesson)
    assert response.status_code == 400 and response.json['message']


@pytest.mark.parametrize('changes', [
    {'key': 'posture'}, {'key': 'math_accuracy'}, {'level': 5},
    {'evidence': []}, {'status': 'NE'}, {'rationale': ''},
])
def test_rejects_invalid_items_before_scoring(teacher, lesson, changes):
    client, headers = teacher
    lesson['items'][0].update(changes)
    response = client.post(URL, headers=headers, json=lesson)
    assert response.status_code == 400 and response.json['message']
