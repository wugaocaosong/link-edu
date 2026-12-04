import pytest

from extensions import db
from services import study_delivery as delivery
from services.fraction_study import study_evidence
from study_models import StudyParticipant
from test_classroom_api import headers
from test_classroom_base import app
from test_fraction_study import ready_events, seal


def diagnostic(packet):
    return {
        'items': [dict(key=i['key'], score=4, reason='根据师生原话判断。', turns=[1]) for i in delivery.ITEMS],
        'episodes': [dict(key=delivery.ITEMS[0]['key'], turn=1, last_turn=2,
                          fact='教师提出了问题。', suggestion='请学生补充理由。')]
    }


def test_projections_preserve_content_and_separate_location(app):
    inputs = {g: study_evidence(ready_events(interrupted=True), g) for g in 'ABC'}
    packet, places = inputs['A']
    assert inputs['B'] == inputs['A']
    assert inputs['C'][0]['transcript'] == packet['transcript']
    assert places[1]['at_ms'] is None and places[1]['end_ms'] == 300
    review = delivery.checked(packet, diagnostic(packet))
    views = {g: delivery.participant_view(g, *inputs[g], review) for g in 'ABC'}
    assert views['A']['transcript'] == views['B']['transcript'] == views['C']['transcript']
    assert views['A']['domains'] == views['B']['domains']
    assert views['A']['total'] == 4
    for g, v in views.items():
        html = delivery.render_view(v)
        assert ('data-first=' in html) == (g != 'A')
        assert ('data-turn=' in html) == (g != 'A')
        assert ('多模态课堂过程' in html) == (g == 'C')
        assert ('start' in v['episodes'][0]) == (g != 'A')
    review['items'][0].update(score=None, turns=[])
    incomplete = delivery.participant_view('C', *inputs['C'], review)
    assert incomplete['total'] is None and incomplete['scored'] == 11


@pytest.mark.parametrize('invalid', ('id', 'time', 'score', 'empty'))
def test_rejects_unverifiable_reviews(invalid):
    packet, _ = study_evidence(ready_events(), 'A')
    raw = diagnostic(packet)
    if invalid == 'id':
        raw['episodes'][0]['turn'] = 25
    elif invalid == 'time':
        raw['items'][0]['reason'] = '可见于02:15'
    elif invalid == 'score':
        raw['items'][0]['turns'] = []
    else:
        raw['items'][0] = {}
    with pytest.raises(ValueError):
        delivery.checked(packet, raw)


def test_evidence_requires_issuance_and_returns_only_the_group_view(app):
    packet, anchors = study_evidence(ready_events(), 'A')
    row = seal(packet)
    row.version = delivery.VERSION
    p = db.session.get(StudyParticipant, row.participant_id)
    p.arm = 'A'
    client = app.test_client()
    auth = headers(p.user_id)
    room = client.post('/api/classroom/sessions', headers=auth,
                       json={'audio_consent': True, 'camera_consent': True}).json
    row.session_id = room['session_id']
    row.reflection = {'text':'准备调整讲解', 'at_ms':0}
    db.session.commit()
    url = f'/api/study/attempts/{row.id}/evidence'
    assert client.get(url, headers=auth).status_code == 409
    row.issued = {'review':delivery.checked(packet, diagnostic(packet)), 'positions':anchors,
                  'issued_at':'2026-12-03T00:00:00Z'}
    db.session.commit()
    result = client.get(url, headers=auth)
    assert result.status_code == 200 and set(result.json) == {'version','html'}
    assert 'data-seek=' not in result.json['html'] and 'data-turn=' not in result.json['html']
    overview = client.get('/api/study', headers=auth).json
    assert set(overview['attempts'][0]['report']) == {'version','issued_at'}
    assert client.get(url, headers=headers(p.user_id+999)).status_code == 404
