import io
import json
from pathlib import Path
from itsdangerous import URLSafeTimedSerializer
from test_classroom_base import app
from test_classroom_api import headers
from extensions import db
from models import User


def setup_room(app, tmp_path):
    app.instance_path = str(tmp_path / 'instance')
    for uid in (1,2):
        db.session.add(User(id=uid,account=f'recording-{uid}',name='test',password_hash='unused'))
    db.session.commit()
    client=app.test_client()
    sid=client.post('/api/classroom/sessions',headers=headers(1),json={'audio_consent':True,'camera_consent':True}).json['session_id']
    return client,sid


def upload(client,sid,raw=b'\x1aE\xdf\xa3'+bytes(64),uid=1,segments=None):
    return client.post(f'/api/classroom/sessions/{sid}/recording',headers=headers(uid),data={
        'file':(io.BytesIO(raw),'lesson.webm'),
        'metadata':json.dumps({'durationMs':600000,'segments':segments or [{'wallStart':0,'wallEnd':600000,'videoStart':0}]})})


def test_private_recording_persists_and_supports_range_and_download(app,tmp_path):
    client,sid=setup_room(app,tmp_path)
    response=upload(client,sid)
    assert response.status_code==201
    assert 'storedName' not in response.json
    assert client.get(f'/api/classroom/sessions/{sid}/recording',headers=headers(2)).status_code==404
    assert upload(client,sid,uid=2).status_code==404
    metadata=client.get(f'/api/classroom/sessions/{sid}/recording',headers=headers(1)).json
    url=metadata['streamUrl']
    assert metadata['durationMs']==600000
    ranged=client.get(url,headers={'Range':'bytes=0-7'})
    assert ranged.status_code==206 and len(ranged.data)==8
    assert 'attachment' in client.get(url+'&download=1').headers['Content-Disposition']
    assert client.get(f'/api/classroom/sessions/{sid}/recording/media').status_code==403
    assert list((Path(app.instance_path)/'classroom_recordings'/str(sid)).glob('*.webm'))


def test_invalid_replacement_preserves_recording_and_signed_links_are_scoped(app,tmp_path):
    client,sid=setup_room(app,tmp_path)
    first=upload(client,sid).json
    assert upload(client,sid,raw=b'<html>not a video</html>').status_code==400
    assert upload(client,sid,segments=[{'wallStart':0,'wallEnd':800000,'videoStart':0}]).status_code==400
    current=client.get(f'/api/classroom/sessions/{sid}/recording',headers=headers(1)).json
    assert current['byteLength']==first['byteLength']
    token=URLSafeTimedSerializer(app.config['JWT_SECRET_KEY'],salt='private-classroom-recording-v1').dumps({'sid':sid,'uid':2,'tenant':None})
    assert client.get(f'/api/classroom/sessions/{sid}/recording/media?ticket={token}').status_code==404


def test_public_upload_exceeds_json_limit_but_keeps_json_endpoints_bounded(app,tmp_path):
    client,sid=setup_room(app,tmp_path)
    app.config.update(PUBLIC_DEPLOYMENT=True,PUBLIC_ORIGINS=['https://example.test'],MAX_CONTENT_LENGTH=2000000)
    assert upload(client,sid,raw=b'\x1aE\xdf\xa3'+bytes(2100000)).status_code==201
    assert client.post('/api/classroom/sessions',headers=headers(1),data=b' '*9000,content_type='application/json').status_code==413
