import hashlib
import os
import secrets
import threading
import time
import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from flask import Blueprint, abort, current_app, jsonify, request, send_file
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_sock import Sock
from werkzeug.formparser import parse_form_data
from werkzeug.exceptions import RequestEntityTooLarge
from sqlalchemy import update
from extensions import db
from study_routes import active_attempt, study_session
from services.fraction_study import ROUNDS
from models import Course, TrainingSession, User
from classroom_models import Classroom, ClassroomEvent, ClassroomTicket, PracticePlan
from services import classroom_budget as budget
from services.classroom_speech import describe, probe_asr, speak
from services.classroom_runtime import ACTIVE, active_lock, LiveClassroom
from services.classroom_reports import jobs, locks as report_lock, request_report
from services.classroom_readiness import MIN_CLASS_SECONDS, report_readiness
from services.classroom_behaviors import analyze_behaviors
from services.classroom_scenarios import scenario_brief
from services.assessment_context import JUDGES, PRE_SERVICE, get_context, parse_context
from services.classroom_practice import ensure_plans
from services.classroom_mm_tba import start_mm_tba, validate_segments, available as mm_tba_available
from services.classroom_providers import chat as classroom_chat, ProviderError
from services.assistant_quota import QuotaExceeded
from services import classroom_recordings
from itsdangerous import URLSafeTimedSerializer, BadSignature
from services.classroom_clock import timing, transition, clock_lock

bp = Blueprint('classroom', __name__, url_prefix='/api/classroom')
from services.public_access import capacity, public_mode, public_budget
probe_results = {}
probe_lock = threading.Lock()
probe_times = {}


@bp.before_request
def validate_body():
    if request.method == 'POST':
        limit = {'classroom.create': 64 * 1024, 'classroom.in_service_review': 160 * 1024}.get(request.endpoint, 8192)
        if request.endpoint not in ('classroom.run_mm_tba', 'classroom.upload_recording') and request.content_length and request.content_length > limit:
            return jsonify(message='请求内容过大'), 413
        data = request.get_json(silent=True)
        if data is not None and not isinstance(data, dict):
            return jsonify(message='请求必须是JSON对象'), 400


@bp.after_request
def private_headers(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    return response


def owned(sid):
    row = Classroom.query.filter_by(session_id=sid, user_id=int(get_jwt_identity())).first()
    if not row:
        abort(404)
    attempt = study_session(sid)
    if attempt:
        from study_routes import owned_attempt
        owned_attempt(attempt.id)
    return row


def recording_serializer():
    return URLSafeTimedSerializer(current_app.config['JWT_SECRET_KEY'], salt='private-classroom-recording-v1')


def recording_response(room, metadata):
    public = {key:value for key,value in metadata.items() if key != 'storedName'}
    token = recording_serializer().dumps({'sid':room.session_id,'uid':room.user_id,'tenant':room.tenant_id})
    public['streamUrl'] = f'/api/classroom/sessions/{room.session_id}/recording/media?ticket={token}'
    public['expiresIn'] = 3600
    return public


@bp.post('/sessions/<int:sid>/recording')
@jwt_required()
def upload_recording(sid):
    room = owned(sid)
    if study_session(sid):
        return jsonify(message='实验录像请保存在获准的研究存储中'), 409
    request.max_content_length = classroom_recordings.MAX_BYTES + 1024 * 1024
    upload = request.files.get('file')
    if not upload:
        return jsonify(message='请选择课堂录像'), 400
    try:
        import json
        raw = request.form.get('metadata','')
        if len(raw) > 50000:
            raise ValueError('录像元数据过大')
        metadata = json.loads(raw)
        if not isinstance(metadata,dict):
            raise ValueError('录像元数据无效')
        result = classroom_recordings.save(sid, upload, metadata)
    except (ValueError, TypeError):
        return jsonify(message='录像或时间映射无效，请重新保存；已有录像保持不变'), 400
    return jsonify(recording_response(room,result)), 201


@bp.get('/sessions/<int:sid>/recording')
@jwt_required()
def get_recording(sid):
    room = owned(sid)
    metadata = classroom_recordings.read(sid)
    if not metadata:
        abort(404)
    return jsonify(recording_response(room,metadata))


@bp.get('/sessions/<int:sid>/recording/media')
def recording_media(sid):
    try:
        claims = recording_serializer().loads(request.args.get('ticket',''),max_age=3600)
        room = db.session.get(Classroom,sid)
        user = db.session.get(User,room.user_id) if room else None
        if not user or user.account_status != 'active' or not isinstance(claims,dict) or claims != {'sid':sid,'uid':room.user_id,'tenant':room.tenant_id}:
            abort(404)
    except BadSignature:
        abort(403)
    metadata = classroom_recordings.read(sid)
    if not metadata:
        abort(404)
    return send_file(classroom_recordings.folder(sid)/metadata['storedName'],mimetype=metadata['mimeType'],
                     download_name=metadata['filename'],as_attachment=request.args.get('download')=='1',conditional=True,max_age=0)


def serialize(room, include_events=False):
    clock = timing(room)
    training = db.session.get(TrainingSession, room.session_id)
    subject = training.course.category if training and training.course else '其他'
    context = get_context(room)
    data = {'session_id': room.session_id, 'topic': room.topic, 'mode': room.mode, 'state': room.state,
            'elapsed': (datetime.utcnow() - room.started_at).total_seconds() if not room.ended_at else (room.ended_at - room.started_at).total_seconds(),
            'cloud_vision': room.cloud_vision, 'report_state': room.report_state,
            'report': room.report, 'report_error': room.report_error, 'report_version': room.report_version,
            'created_at': room.started_at.isoformat(), 'students': room.students,
            'subject': subject, 'scenario': scenario_brief(room.topic, subject, context), **context}
    if context.get('assessment_track') == PRE_SERVICE:
        data['judges'] = JUDGES
    data.update(clock)
    data['elapsed'] = clock['active_elapsed']
    attempt = study_session(room.session_id)
    if attempt:
        data['study_attempt'] = attempt.id
        data['study_stage'] = attempt.stage
        if attempt.version == 'rmtr-feedback-2' and room.state == 'ended':
            data.update(report=None, events=[])
            return data
        from study_models import StudyParticipant
        participant = db.session.get(StudyParticipant, attempt.participant_id)
        data['study_arm'] = participant.arm if participant else None
    phase = ClassroomEvent.query.filter_by(session_id=room.session_id, kind='report_stage').order_by(ClassroomEvent.id.desc()).first()
    data['report_stage'] = room.report_state if room.report_state in ('completed','failed','insufficient','deleted') else phase.payload.get('stage') if phase else room.report_state
    if include_events:
        data['events'] = [e.to_dict() for e in ClassroomEvent.query.filter_by(session_id=room.session_id).order_by(ClassroomEvent.id).all()]
        data['behavior_analysis'] = analyze_behaviors(data['events'])
        data['practice_plans'] = [plan.to_dict() for plan in PracticePlan.query.filter_by(
            source_session_id=room.session_id, source_report_version=room.report_version)
            .order_by(PracticePlan.created_at.desc()).all()]
        active_plan = PracticePlan.query.filter_by(retest_session_id=room.session_id).first()
        data['active_practice_plan'] = active_plan.to_dict() if active_plan else None
        data['report_readiness'] = report_readiness(data['events'], clock['wall_elapsed'], room.cloud_vision,
                                                   active_elapsed=clock['active_elapsed'])
    return data


@bp.get('/capabilities')
@jwt_required()
def capabilities():
    services = {}
    for service in ('dialogue', 'vision', 'asr', 'tts'):
        info = describe(service)
        services[service] = {**info,
            'status': probe_results.get(service, {}).get('status', 'unverified') if info['configured'] else 'unconfigured',
            'message': info.get('message') or probe_results.get(service, {}).get('message', '')}
    return jsonify(services=services, budget=public_budget(budget.status()), scenario=scenario_brief(), mm_tba_available=mm_tba_available(),
        capacity=capacity(), can_probe=not public_mode(),
        motion_assets={name: (Path(current_app.root_path).parent / 'frontend/public/models' / filename).exists()
                       for name, filename in {'body': 'pose_landmarker_lite.task', 'hands': 'gesture_recognizer.task', 'face': 'face_landmarker.task'}.items()},
        pose_assets=(Path(current_app.root_path).parent / 'frontend/public/models/pose_landmarker_lite.task').exists())


@bp.post('/probe')
@jwt_required()
def probe():
    """Explicit, budgeted paid smoke tests; no silent cloud calls on page load."""
    from services.classroom_providers import chat
    if not probe_lock.acquire(blocking=False):
        return jsonify(message='能力验证正在进行'), 409
    try:
        service = (request.get_json(silent=True) or {}).get('service')
        if service not in ('dialogue', 'vision', 'asr', 'tts'):
            return jsonify(message='未知服务'), 400
        probe_key = (get_jwt_identity(), service)
        if time.monotonic() - probe_times.get(probe_key, -30) < 30:
            return jsonify(message='同一服务验证至少间隔30秒，避免重复付费'), 429
        probe_times[probe_key] = time.monotonic()
        try:
            if service in ('dialogue', 'vision'):
                image = None
                if service == 'vision':
                    from services.classroom_fixtures import probe_image
                    image = probe_image()
                    answer = chat('Read the image. Return JSON with left_color and right_color, each one common English color name.',
                                  {'test': 'synthetic two-color image'}, image=image, max_tokens=128, test=True)
                    if answer.get('left_color', '').lower() != 'blue' or answer.get('right_color', '').lower() != 'pink':
                        raise ValueError('视觉接口返回成功，但色块内容验证未通过')
                else:
                    answer = chat('返回JSON对象，包含ok=true。', {'test': 'API smoke test'}, max_tokens=128, test=True)
                    if answer.get('ok') is not True:
                        raise ValueError('对话接口返回成功，但JSON内容验证未通过')
            elif service == 'tts':
                chunks = []
                speak('老师好。', None, 'Cherry', lambda: False, lambda a, rate: chunks.append(a))
                if not chunks:
                    raise ValueError('没有收到合成音频')
            else:
                probe_asr()
            probe_results[service] = {'status': 'available', 'message': '接口验证通过' if service != 'asr' else '会话握手通过；真实识别需麦克风验收'}
            if service in ('dialogue', 'vision') and (
                    describe(service)['provider'] == 'openai_next' or 'DEEPSEEK_TEST_API_KEY' in os.environ):
                probe_results[service]['message'] = '测试密钥模型验证通过；正式课堂使用该用途专属密钥'
        except Exception as exc:
            probe_results[service] = {'status': 'failed', 'message': str(exc)[:160] if isinstance(exc, ValueError) else '接口验证失败，请检查配置与网络'}
        return jsonify(probe_results[service])
    finally:
        probe_lock.release()


@bp.post('/sessions')
@jwt_required()
def create():
    uid = int(get_jwt_identity())
    if not db.session.get(User, uid):
        abort(401)
    data = request.get_json(silent=True) or {}
    if data.get('audio_consent') is not True:
        return jsonify(message='请确认语音上传识别用途'), 400
    if data.get('camera_consent') is not True:
        return jsonify(message='请同意开启摄像头用于本地动作检测与 AI 教态评课'), 400
    mode_value = data.get('mode', 'full')
    if mode_value not in ('full', 'fragment'):
        return jsonify(message='训练模式无效'), 400
    try:
        context = parse_context(data, mode_value)
    except ValueError as exc:
        return jsonify(message=str(exc)), 400
    topic = str(data.get('topic') or '分数的初步认识').strip()
    subject = str(data.get('subject') or '小学数学').strip()
    if not topic or len(topic) > 128:
        return jsonify(message='请输入不超过128个字符的课程名称或课题'), 400
    if not context and subject not in ('小学数学', '信息科技', '其他'):
        return jsonify(message='请选择有效的学科类别'), 400
    from tenancy import tenant_id_for_request
    tenant_id = tenant_id_for_request(db.session.get(User, uid))
    practice_id = data.get('practice_plan_id')
    plan = None
    if practice_id is not None:
        if type(practice_id) is not int or practice_id <= 0:
            return jsonify(message='复练任务编号无效'), 400
        plan = PracticePlan.query.filter_by(id=practice_id, user_id=uid).first()
        if not plan:
            abort(404)
        source = db.session.get(Classroom, plan.source_session_id)
        if (plan.status != 'suggested' or not source or source.report_state != 'completed' or
                source.report_version != plan.source_report_version):
            return jsonify(message='这项复练任务已开始或来源报告已更新，请重新选择'), 409
    with active_lock:
        study_id = data.get('study_attempt')
        attempt = None
        if study_id is not None:
            if type(study_id) is not int or plan:
                abort(400)
            attempt = active_attempt(study_id)
            if attempt.stage not in ROUNDS:
                abort(409)
            if attempt.session_id:
                return jsonify(serialize(owned(attempt.session_id)))
            from study_models import StudyParticipant
            tenant_id = db.session.get(StudyParticipant, attempt.participant_id).tenant_id
            topic = '分数的初步认识' if attempt.version == 'rmtr-feedback-2' else '认识几分之一'
            subject = '小学数学'
            mode_value = 'full'
        active = Classroom.query.filter_by(user_id=uid).filter(Classroom.state.in_(['active', 'paused'])).first()
        if active:
            if attempt or study_session(active.session_id):
                return jsonify(message='请从对应场次继续已有课堂'), 409
            if plan:
                return jsonify(message='请先完成当前课堂，再开始复练任务'), 409
            if context != get_context(active) or (context and (active.topic != topic or active.tenant_id != tenant_id)):
                return jsonify(message='有其他课堂尚未结束，请通过历史课堂继续或结束后再切换。',
                               code='classroom_context_conflict', session_id=active.session_id), 409
            return jsonify(serialize(active)), 200
        current_capacity = capacity()
        if current_capacity['available'] == 0:
            return jsonify(message=f"当前课堂名额已满（并发上限 {current_capacity['limit']} 间），请稍后重试。", code='classroom_capacity'), 503
        if context:
            label = '职前试讲' if context['assessment_track'] == PRE_SERVICE else '职后模拟'
            course_title = f'{label} · {context["grade"]} · {topic}'[:128]
        else:
            course_title = f'{topic}（AI互动课堂）'[:128]
        course = Course.query.filter_by(title=course_title, category=subject, tenant_id=tenant_id).first()
        if not course:
            course = Course(title=course_title, category=subject, tenant_id=tenant_id, stage='AI课堂',
                description=f'自定义课堂：{topic}', is_active=True)
            db.session.add(course)
            db.session.flush()
        session = TrainingSession(user_id=uid, tenant_id=tenant_id, course_id=course.id, status='in_progress',
            progress_percent=0, duration_minutes=0, started_at=datetime.utcnow(), last_trained_at=datetime.utcnow())
        db.session.add(session)
        db.session.flush()
        room = Classroom(session_id=session.id, user_id=uid, tenant_id=tenant_id, mode=mode_value, topic=topic,
                         cloud_vision=data.get('cloud_vision') is True)
        db.session.add(room)
        if context:
            db.session.flush()
            db.session.add(ClassroomEvent(session_id=room.session_id, event_key='assessment_context',
                                          kind='assessment_context', at_ms=0, payload=context))
        if attempt:
            room.cloud_vision = False
            room.topic = topic
            db.session.flush()
            attempt.session_id = session.id
        if plan:
            plan.retest_session_id = session.id
            plan.status = 'active'
        db.session.commit()
        return jsonify(serialize(room)), 201


@bp.get('/sessions')
@jwt_required()
def history():
    return jsonify(items=[serialize(r) for r in Classroom.query.filter_by(user_id=int(get_jwt_identity()))
                         .order_by(Classroom.started_at.desc()).limit(50).all()])


@bp.post('/sessions/<int:sid>/mm-tba')
@jwt_required()
def run_mm_tba(sid):
    room = owned(sid)
    if not mm_tba_available():
        return jsonify(message='当前服务器使用课堂转写与互动记录生成报告，无需运行 MM-TBA。'), 503
    if study_session(sid):
        return jsonify(message='实验课堂使用封存的评课输入'), 409
    if room.state != 'ended':
        return jsonify(message='请先完成课堂并保存本机录像'), 409
    limit = 260 * 1024 * 1024
    incoming_dir = Path(current_app.instance_path) / 'mm-tba' / 'incoming'
    incoming_dir.mkdir(parents=True, exist_ok=True)
    try:
        _, form, files = parse_form_data(request.environ, max_content_length=limit, silent=False,
            stream_factory=lambda **_: tempfile.TemporaryFile(mode='w+b', dir=incoming_dir))
    except RequestEntityTooLarge:
        return jsonify(message='录像超过260 MB，无法分析'), 413
    segments = validate_segments(form.get('segments'))
    upload = files.get('file')
    if not segments or not upload or not upload.filename or not upload.filename.lower().endswith(('.mp4', '.webm')):
        return jsonify(message='请提供已保存的 MP4/WebM 录像及时间映射'), 400
    output_dir = Path(current_app.instance_path) / 'mm-tba' / str(sid) / uuid.uuid4().hex
    output_dir.mkdir(parents=True, exist_ok=True)
    video_path = output_dir / ('recording.mp4' if upload.filename.lower().endswith('.mp4') else 'recording.webm')
    upload.save(video_path)
    if video_path.stat().st_size > limit:
        video_path.unlink(missing_ok=True)
        return jsonify(message='录像超过260 MB，无法分析'), 413
    if not start_mm_tba(current_app._get_current_object(), sid, video_path, output_dir, segments):
        video_path.unlink(missing_ok=True)
        return jsonify(message='本节课堂已有 MM-TBA 分析任务'), 409
    return jsonify(status='running', message='MM-TBA 已开始分析'), 202


@bp.post('/sessions/<int:sid>/mm-tba-advice')
@jwt_required()
def mm_tba_advice(sid):
    room = owned(sid)
    data = request.get_json(silent=True) or {}
    counts = data.get('counts')
    if not isinstance(counts, dict):
        return jsonify(message='缺少 MM-TBA 动作分类数据'), 400
    allowed = ('Normal', 'Writing', 'Pointing')
    if any(type(counts.get(label, 0)) is not int or counts.get(label, 0) < 0 for label in allowed):
        return jsonify(message='动作分类数量无效'), 400
    clean_counts = {label: counts.get(label, 0) for label in allowed}
    total = sum(clean_counts.values())
    if total == 0:
        return jsonify(message='当前没有可供分析的动作分类结果'), 400
    samples = data.get('samples', [])
    if not isinstance(samples, list):
        return jsonify(message='动作时间点格式无效'), 400
    clean_samples = []
    for item in samples[:12]:
        if not isinstance(item, dict) or item.get('label') not in allowed:
            continue
        at_ms = item.get('at_ms')
        if type(at_ms) is int and at_ms >= 0:
            clean_samples.append({'label': item['label'], 'at_ms': at_ms})
    payload = {
        '课堂主题': room.topic,
        '分类模型': 'MM-TBA SlowFast ACRN',
        '动作样本数量': clean_counts,
        '动作时间点摘录': clean_samples,
    }
    system = ('你是课堂录像复盘助手。仅根据提供的 MM-TBA 动作分类摘要，给教师一条简短、具体、可执行的观察建议。'
              '动作类别只是模型线索，不能单独推断教学质量、意图或学生学习效果；Normal 不代表表情正常。'
              '请建议教师结合对应录像片段和课堂转写核对，再给一个下一步做法。不得编造未提供的课堂事实。'
              '只返回 JSON：{"advice":"..."}，建议不超过120个汉字。')
    demo_user = db.session.get(User, room.user_id)
    is_demo_account = bool(demo_user and demo_user.account == 'demo')
    try:
        result = classroom_chat(system, payload, session_id=sid, max_tokens=220,
                                user_id=int(get_jwt_identity()),
                                enforce_assistant_quota=not is_demo_account)
    except QuotaExceeded as exc:
        return jsonify(message=str(exc), code='assistant_quota_exceeded'), 402
    except ProviderError as exc:
        return jsonify(message=str(exc)), 503
    advice = result.get('advice') if isinstance(result, dict) else None
    if not isinstance(advice, str) or not advice.strip():
        return jsonify(message='AI 没有返回有效建议，请重试'), 502
    return jsonify(advice=advice.strip()[:600], model='classroom-dialogue',
                   demo_quota_bypass=is_demo_account)


@bp.get('/practice-plans')
@jwt_required()
def practice_plans():
    return jsonify(items=[plan.to_dict() for plan in PracticePlan.query.filter_by(
        user_id=int(get_jwt_identity())).order_by(PracticePlan.created_at.desc()).limit(100).all()])


@bp.get('/practice-plans/<int:plan_id>')
@jwt_required()
def practice_plan_detail(plan_id):
    plan = PracticePlan.query.filter_by(id=plan_id, user_id=int(get_jwt_identity())).first()
    if not plan:
        abort(404)
    return jsonify(plan.to_dict())


@bp.post('/sessions/<int:sid>/practice-plans')
@jwt_required()
def create_practice_plans(sid):
    room = owned(sid)
    if room.state != 'ended' or room.report_state != 'completed':
        return jsonify(message='请在课堂报告完成后生成复练任务'), 409
    plans = ensure_plans(room)
    db.session.commit()
    return jsonify(items=[plan.to_dict() for plan in plans])


@bp.get('/sessions/<int:sid>')
@jwt_required()
def detail(sid):
    room = owned(sid)
    if room.report_state == 'running' and sid not in jobs:
        room.report_state = 'failed'
        room.report_error = '服务重启中断了报告任务，请重试'
        db.session.commit()
    return jsonify(serialize(room, True))


@bp.post('/sessions/<int:sid>/ticket')
@jwt_required()
def ticket(sid):
    room = owned(sid)
    if room.state != 'active':
        return jsonify(message='课堂已结束'), 409
    with active_lock:
        if sid not in ACTIVE and capacity()['available'] == 0:
            return jsonify(message=f"当前课堂名额已满（并发上限 {capacity()['limit']} 间），请稍后重试。", code='classroom_capacity'), 503
    secret = secrets.token_urlsafe(32)
    # Expired tickets are rejected at consume time. Prune during maintenance;
    # concurrent range DELETEs here create MySQL gap-lock deadlocks on admission.
    row = ClassroomTicket(digest=hashlib.sha256(secret.encode()).hexdigest(), session_id=sid,
                          user_id=room.user_id, expires_at=datetime.utcnow() + timedelta(seconds=45))
    db.session.add(row)
    db.session.commit()
    return jsonify(ticket=secret, expires_in=45)


@bp.post('/sessions/<int:sid>/pause')
@jwt_required()
def pause(sid):
    with active_lock, clock_lock:
        room = owned(sid)
        runtime = ACTIVE.get(sid)
        if runtime and runtime.finish_requested:
            return jsonify(message='课堂正在结束，请等待'), 409
        transition(room, 'paused')
        if runtime and not runtime.finish_requested:
            runtime.closed.set()
        return jsonify(serialize(room))


@bp.post('/sessions/<int:sid>/resume')
@jwt_required()
def resume(sid):
    with active_lock, clock_lock:
        room = owned(sid)
        if room.state == 'ended':
            return jsonify(message='课堂已结束'), 409
        runtime = ACTIVE.get(sid)
        if runtime and runtime.closed.is_set():
            return jsonify(message='上一连接正在关闭，请稍后继续'), 409
        transition(room, 'active')
        return jsonify(serialize(room))


def consume_ticket(secret):
    digest = hashlib.sha256(secret.encode()).hexdigest()
    changed = db.session.execute(update(ClassroomTicket).where(ClassroomTicket.digest == digest,
        ClassroomTicket.used.is_(False), ClassroomTicket.expires_at > datetime.utcnow()).values(used=True))
    db.session.commit()
    ticket = db.session.get(ClassroomTicket, digest) if changed.rowcount == 1 else None
    user = db.session.get(User, ticket.user_id) if ticket else None
    return ticket if user and user.account_status == 'active' else None


@bp.post('/sessions/<int:sid>/finish')
@jwt_required()
def finish(sid):
    room = owned(sid)
    elapsed = timing(room)['active_elapsed']
    if room.state in ('active', 'paused') and elapsed < MIN_CLASS_SECONDS:
        return jsonify(message='授课至少满 10 秒后才能结束并评课', minimum_seconds=MIN_CLASS_SECONDS,
                       remaining_seconds=max(0, MIN_CLASS_SECONDS - elapsed)), 409
    with active_lock:
        runtime = ACTIVE.get(sid)
        if runtime and not runtime.closed.is_set():
            runtime.finish_requested = True
            return jsonify(state='draining'), 202
    if room.state in ('active', 'paused'):
        room.state = 'ended'
        room.ended_at = datetime.utcnow()
        session = db.session.get(TrainingSession, sid)
        session.status = 'completed'
        max_minutes = get_context(room).get('duration_seconds', 600) // 60
        session.duration_minutes = min(max_minutes, max(1, round(elapsed / 60)))
        session.progress_percent = 100
        db.session.commit()
    request_report(current_app._get_current_object(), sid)
    return jsonify(serialize(room)), 202


@bp.delete('/sessions/<int:sid>/report')
@jwt_required()
def delete_report(sid):
    with report_lock:
        room = owned(sid)
        db.session.refresh(room, with_for_update=True)
        if room.report_state == 'running' or sid in jobs:
            return jsonify(message='正在生成报告，请稍后再删除'), 409
        if room.report is None:
            return '', 204
        version = request.args.get('version')
        if version is not None and version != str(room.report_version):
            return jsonify(message='报告已更新，请刷新后再删除'), 409
        room.report = None
        room.report_state = 'deleted'
        room.report_error = None
        db.session.commit()
    return '', 204


@bp.post('/sessions/<int:sid>/report')
@jwt_required()
def report(sid):
    room = owned(sid)
    if study_session(sid):
        return jsonify(message='请在实验场次提交独立自评并领取本组报告'), 409
    if room.state != 'ended':
        return jsonify(message='请先结束课堂'), 409
    data = request.get_json(silent=True) or {}
    with active_lock:
        if sid in jobs:
            return jsonify(serialize(room)), 202
        objection = str(data.get('objection', '')).strip()[:2000]
        if objection:
            room.correction = objection
            db.session.add(ClassroomEvent(session_id=sid, event_key=secrets.token_hex(16), kind='correction',
                at_ms=int((room.ended_at - room.started_at).total_seconds() * 1000), payload={'objection': objection}))
            db.session.commit()
        request_report(current_app._get_current_object(), sid, retry=True)
    return jsonify(serialize(room)), 202


@bp.get('/sessions/<int:sid>/evidence/<int:event_id>')
@jwt_required()
def evidence(sid, event_id):
    owned(sid)
    attempt = study_session(sid)
    if attempt and attempt.version == 'rmtr-feedback-2':
        abort(404)
    row = ClassroomEvent.query.filter_by(id=event_id, session_id=sid, kind='vision').first_or_404()
    filename = row.payload.get('image', '')
    if not filename or Path(filename).name != filename:
        abort(404)
    return send_file(Path(current_app.instance_path) / 'classroom_evidence' / str(sid) / filename,
                     mimetype='image/jpeg', max_age=0)


def register_classroom(app):
    app.register_blueprint(bp)
    app.config['SOCK_SERVER_OPTIONS'] = {'max_message_size': 450000, 'ping_interval': 20}
    sock = Sock(app)
    @sock.route('/api/classroom/live')
    def live(ws):
        # JWT and ticket travel in the first frame, never in access-log URLs.
        try:
            import json
            raw = ws.receive(timeout=5)
            auth = json.loads(raw or '{}')
            t = consume_ticket(str(auth.get('ticket', ''))[:128])
            if not t:
                ws.close(reason='invalid ticket')
                return
            room = Classroom.query.filter_by(session_id=t.session_id, user_id=t.user_id, state='active').first()
            if not room:
                ws.close(reason='classroom unavailable')
                return
            with active_lock:
                if room.session_id in ACTIVE:
                    ws.close(reason='classroom already connected')
                    return
                if capacity()['available'] == 0:
                    ws.send(json.dumps({'type': 'error', 'message': f"当前课堂名额已满（并发上限 {capacity()['limit']} 间），请稍后重试。", 'code': 'classroom_capacity'}))
                    ws.close(reason='classroom capacity reached')
                    return
                runtime = LiveClassroom(app, ws, room)
                ACTIVE[room.session_id] = runtime
            try:
                runtime.run()
            finally:
                with active_lock:
                    if ACTIVE.get(room.session_id) is runtime:
                        ACTIVE.pop(room.session_id, None)
        except Exception:
            app.logger.exception('Classroom websocket disconnected')
            ws.close()


@bp.post('/in-service/review')
@jwt_required()
def in_service_review():
    """Compute a private manual trial from local-video annotations, without a training score."""
    if not db.session.get(User, int(get_jwt_identity())):
        abort(401)
    from services.in_service_annotations import review_annotations
    try:
        return jsonify(review_annotations(request.get_json(silent=True)))
    except ValueError as exc:
        return jsonify(message=str(exc)), 400
