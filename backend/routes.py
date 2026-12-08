from flask import Blueprint, current_app, jsonify, request, send_file
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from werkzeug.wsgi import get_input_stream
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from admin_models import log_event
from models import AiFeedback, BoardMailReceipt, TrainingJournal, User
from datetime import date, datetime
from uuid import UUID, uuid4
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.exc import IntegrityError
from services.board_mail import MailUnavailable, send_board_mail
from tenancy import tenant_id_for_request
from services.dashboard import build_dashboard_overview, list_courses, list_resources
from services.growth import build_growth, get_feedback, list_feedbacks
from services.studio import CORRECTION_OPTIONS, add_journal, build_profile, list_journals, update_profile
from services.training import (
    ask_ai_review_question,
    complete_session,
    generate_ai_review,
    start_session,
    update_session,
)
from tenancy import personal_tenant_for, TenantMembership
import re


auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')
dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/api/dashboard')
content_bp = Blueprint('content', __name__, url_prefix='/api')
SECURITY_QUESTIONS = ('你的第一所学校叫什么？', '你最喜欢的老师姓什么？', '你童年居住的城市是？', '你最喜欢的书是什么？')


def current_user():
    identity = get_jwt_identity()
    if identity is None:
        return None
    return db.session.get(User, int(identity))


@auth_bp.post('/register')
def register():
    data = request.get_json(silent=True) or {}
    fields = ('account', 'password', 'name', 'role', 'security_question', 'security_answer')
    if not isinstance(data, dict) or any(not isinstance(data.get(k, ''), str) for k in fields):
        return jsonify(message='请求字段必须为文字'), 400
    account = (data.get('account') or '').strip()
    password = data.get('password') or ''
    name = (data.get('name') or '').strip()
    role = data.get('role') or 'student'
    security_question = (data.get('security_question') or '').strip()
    security_answer = (data.get('security_answer') or '').strip()
    if len(account) > 64 or len(name) > 64 or len(password) > 128:
        return jsonify(message='注册字段长度超限'), 400
    if not account or not password or not name or not security_question or not security_answer:
        return jsonify(message='请填写姓名、账号、密码并设置安全问题及答案'), 400
    if len(password) < 6:
        return jsonify(message='密码至少需要 6 位'), 400
    if role not in {'student', 'teacher'}:
        return jsonify(message='角色无效'), 400
    if security_question not in SECURITY_QUESTIONS or len(security_answer) > 128:
        return jsonify(message='安全问题或答案格式不正确'), 400
    if User.query.filter_by(account=account).first():
        return jsonify(message='该账号已经注册，请直接登录'), 409
    user = User(
        account=account,
        password_hash=generate_password_hash(password),
        security_question=security_question,
        security_answer_hash=generate_password_hash(security_answer.casefold()),
        name=name,
        role=role,
    )
    db.session.add(user)
    try:
        db.session.flush()
        personal_tenant_for(user)
        log_event('user:'+str(user.id), 'register', user.id)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(message='该账号已经注册，请直接登录'), 409
    return jsonify(message='注册成功', user=user.to_dict()), 201


@auth_bp.post('/reset-password')
def reset_password():
    data = request.get_json(silent=True) or {}
    fields = ('account', 'security_question', 'security_answer', 'password')
    if not isinstance(data, dict) or any(not isinstance(data.get(key, ''), str) for key in fields):
        return jsonify(message='请求字段必须为文字'), 400
    account = data['account'].strip()
    security_question = data['security_question'].strip()
    security_answer = data['security_answer'].strip()
    password = data['password']
    if not account or security_question not in SECURITY_QUESTIONS or not security_answer or len(account) > 64 or len(security_answer) > 128 or len(password) < 6 or len(password) > 128:
        return jsonify(message='填写的信息不完整或格式不正确'), 400
    user = User.query.filter_by(account=account, account_status='active').first()
    if (not user or user.security_question != security_question or not user.security_answer_hash
            or not check_password_hash(user.security_answer_hash, security_answer.casefold())):
        return jsonify(message='账号或安全问题答案不匹配。'), 400
    user.password_hash = generate_password_hash(password)
    user.auth_version = (user.auth_version or 0) + 1
    log_event('user:'+str(user.id), 'password_reset', user.id)
    db.session.commit()
    return jsonify(message='密码已重置，请使用新密码登录。')

@auth_bp.post('/login')
def login():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or any(not isinstance(data.get(k, ''), str) for k in ('account', 'password', 'name', 'role')):
        return jsonify(message='请求字段必须为文字'), 400
    account = (data.get('account') or '').strip()
    password = data.get('password') or ''

    if not account or not password:
        return jsonify(message='请填写账号和密码', code='invalid_credentials'), 400

    user = User.query.filter_by(account=account).first()
    if not user or not check_password_hash(user.password_hash, password) or user.account_status != 'active':
        log_event('login', 'login_denied', user.id if user else None)
        db.session.commit()
        return jsonify(message='账号或密码错误，或账号不可用'), 401

    token = create_access_token(identity=str(user.id), additional_claims={'av': user.auth_version})
    memberships = TenantMembership.query.filter_by(user_id=user.id, status='active').all()
    if not memberships:
        personal_tenant_for(user, commit=True)
        memberships = TenantMembership.query.filter_by(user_id=user.id, status='active').all()
    from tenancy import current_tenant
    active = current_tenant(user)
    log_event('user:'+str(user.id), 'login', user.id, active.id)
    db.session.commit()
    return jsonify(access_token=token, user=user.to_dict(),
                   tenants=[{**item.tenant.to_dict(item.role), 'active': item.tenant_id == active.id}
                            for item in memberships])


@auth_bp.get('/me')
@jwt_required()
def me():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    return jsonify(user.to_dict())


@dashboard_bp.get('/overview')
@jwt_required()
def overview():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    return jsonify(build_dashboard_overview(user))


@content_bp.get('/courses')
@jwt_required()
def courses():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    return jsonify(items=list_courses(user))


@content_bp.get('/resources')
@jwt_required()
def resources():
    return jsonify(items=list_resources())


@content_bp.post('/training/sessions')
@jwt_required()
def create_training_session():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True) or {}
    course_id = data.get('course_id')
    if course_id is None or (isinstance(course_id, str) and not course_id.strip()):
        return jsonify(message='请选择课程'), 400
    try:
        course_id = int(course_id)
    except (TypeError, ValueError):
        return jsonify(message='课程参数无效'), 400
    if course_id <= 0:
        return jsonify(message='课程参数无效'), 400
    from tenancy import tenant_id_for_request
    session, error = start_session(user, course_id, tenant_id=tenant_id_for_request(user))
    if error:
        return jsonify(message=error), 404
    return jsonify(session=session.to_dict()), 201


@content_bp.patch('/training/sessions/<int:session_id>')
@jwt_required()
def patch_training_session(session_id):
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True) or {}
    session, error = update_session(
        user,
        session_id,
        progress_percent=data.get('progress_percent'),
        duration_minutes=data.get('duration_minutes'),
    )
    if error:
        return jsonify(message=error), 404
    return jsonify(session=session.to_dict())


@content_bp.post('/training/sessions/<int:session_id>/complete')
@jwt_required()
def finish_training_session(session_id):
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True) or {}
    session, feedback, error = complete_session(
        user,
        session_id,
        duration_minutes=data.get('duration_minutes') or 1,
        scene=data.get('scene') or '导入',
        mode=data.get('mode') or 'fragment',
    )
    if error:
        return jsonify(message=error), 404
    return jsonify(session=session.to_dict(), feedback=feedback.to_dict())


@content_bp.post('/training/sessions/<int:session_id>/visual-evidence')
@jwt_required()
def upload_training_visual_evidence(session_id):
    from services.training_visual import save_visual_evidence

    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message='请求内容必须是 JSON 对象'), 400
    frames = data.get('frames')
    result, error = save_visual_evidence(user.id, session_id, frames)
    if error:
        status = 404 if error == '训练不存在' else 400
        return jsonify(message=error), status
    return jsonify(result)


@content_bp.post('/training/sessions/<int:session_id>/ai-review')
@jwt_required()
def create_ai_review(session_id):
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return jsonify(message='请求内容必须是 JSON 对象'), 400
    transcript_value = data.get('transcript_text')
    notes_value = data.get('teacher_notes')
    regenerate_value = data.get('regenerate', False)
    if transcript_value is not None and not isinstance(transcript_value, str):
        return jsonify(message='课堂转写必须是文本'), 400
    if notes_value is not None and not isinstance(notes_value, str):
        return jsonify(message='教师备注必须是文本'), 400
    if not isinstance(regenerate_value, bool):
        return jsonify(message='regenerate 必须是布尔值'), 400
    transcript_text = (transcript_value or '').strip()
    teacher_notes = (notes_value or '').strip()
    feedback, error = generate_ai_review(
        user,
        session_id,
        transcript_text,
        teacher_notes,
        force_regenerate=regenerate_value,
    )
    if error:
        if error == '训练不存在':
            status = 404
        elif error.startswith('AI 评课请求过于频繁'):
            status = 429
        elif error.startswith('请先') or error.startswith('AI 评课正在生成'):
            status = 409
        else:
            status = 502
        return jsonify(message=error), status
    return jsonify(feedback=feedback.to_dict())


@content_bp.get('/feedbacks')
@jwt_required()
def feedbacks():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    return jsonify(items=list_feedbacks(user))


@content_bp.get('/feedbacks/<int:feedback_id>')
@jwt_required()
def feedback_detail(feedback_id):
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    item = get_feedback(user, feedback_id)
    if not item:
        return jsonify(message='评课不存在'), 404
    return jsonify(item)


@content_bp.delete('/feedbacks/<int:feedback_id>')
@jwt_required()
def delete_feedback(feedback_id):
    row = AiFeedback.query.filter_by(id=feedback_id, user_id=int(get_jwt_identity())).with_for_update().first_or_404()
    if (row.to_dict().get('report') or {}).get('generation_status') == 'generating':
        return jsonify(message='正在生成报告，请稍后再删除'), 409
    db.session.delete(row)
    db.session.commit()
    return '', 204


@content_bp.post('/feedbacks/<int:feedback_id>/ask')
@jwt_required()
def ask_feedback_question(feedback_id):
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return jsonify(message='请求内容必须是 JSON 对象'), 400
    question = data.get('question')
    if not isinstance(question, str):
        return jsonify(message='问题必须是文本'), 400
    if not question.strip():
        return jsonify(message='问题不能为空'), 400

    result, error = ask_ai_review_question(user, feedback_id, question)
    if error:
        if error == '评课不存在':
            status = 404
        elif error.startswith('请先'):
            status = 409
        else:
            status = 502
        return jsonify(message=error), status
    return jsonify(result)


@content_bp.get('/growth')
@jwt_required()
def growth():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    range_key = (request.args.get('range') or 'all').strip()
    if range_key not in {'7d', '30d', 'all'}:
        range_key = 'all'
    return jsonify(build_growth(user, range_key))


@content_bp.post('/feedbacks/<int:feedback_id>/regenerate')
@jwt_required()
def regenerate_review(feedback_id):
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    if not get_feedback(user, feedback_id):
        return jsonify(message='评课不存在'), 404
    return jsonify(message='旧演示报告已设为只读，不再固定加分。请在真实课堂中基于原始证据提交异议重评。'), 409


@content_bp.get('/studio/corrections')
@jwt_required()
def correction_options():
    return jsonify(items=CORRECTION_OPTIONS)


@content_bp.get('/journals')
@jwt_required()
def journals():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    return jsonify(items=list_journals(user))


@content_bp.post('/journals')
@jwt_required()
def create_journal():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True) or {}
    row, error = add_journal(user, data.get('entry_date'), data.get('body'))
    if error:
        return jsonify(message=error), 400
    return jsonify(item=row), 201


@content_bp.post('/board-messages')
@jwt_required()
def send_board_message():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message='留言格式无效'), 400
    try:
        request_id = str(UUID(str(data.get('request_id'))))
    except ValueError:
        return jsonify(message='缺少有效的留言编号'), 400
    topic, author, body = (data.get(key) for key in ('topic', 'author', 'body'))
    if (topic not in ('训练故障', '评课异议', '课程资源', '其他') or
            not isinstance(author, str) or len(author) > 64 or
            not isinstance(body, str) or not body.strip() or len(body) > 4000):
        return jsonify(message='请检查主题、落款及留言内容（最多 4000 字）'), 400
    key = (user.id, request_id)
    receipt = db.session.get(BoardMailReceipt, key)
    if receipt:
        return jsonify(item=db.session.get(TrainingJournal, receipt.journal_id).to_dict())
    author = author.strip() or user.name
    note = TrainingJournal(user_id=user.id, tenant_id=tenant_id_for_request(user),
                           entry_date=date.today().isoformat(), body=f'[留言/{topic}] {author}：{body.strip()}')
    try:
        db.session.add(note)
        db.session.flush()
        db.session.add(BoardMailReceipt(user_id=user.id, request_id=request_id, journal_id=note.id))
        db.session.flush()
        send_board_mail(topic, author, body.strip())
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        receipt = db.session.get(BoardMailReceipt, key)
        if not receipt:
            raise
        return jsonify(item=db.session.get(TrainingJournal, receipt.journal_id).to_dict())
    except MailUnavailable as exc:
        db.session.rollback()
        return jsonify(message=str(exc)), 503
    return jsonify(item=note.to_dict()), 201


@content_bp.get('/profile/avatar')
@jwt_required()
def read_avatar():
    user = current_user()
    if not user or not user.avatar_url:
        return '', 404
    path = Path(current_app.instance_path) / 'avatars' / f'{user.id}.jpg'
    if not path.is_file():
        return '', 404
    response = send_file(path, mimetype='image/jpeg', conditional=True)
    response.cache_control.private = True
    response.vary.add('Authorization')
    return response


@content_bp.post('/profile/avatar')
@jwt_required()
def upload_avatar():
    user = current_user()
    if not user:
        return jsonify(message='账号不存在'), 404
    if request.content_length and request.content_length > 5 * 1024 * 1024:
        return jsonify(message='请选择 5 MB 以内的图片'), 413
    stream = get_input_stream(request.environ, max_content_length=5 * 1024 * 1024)
    raw = stream.read(5 * 1024 * 1024 + 1)
    if len(raw) > 5 * 1024 * 1024:
        return jsonify(message='请选择 5 MB 以内的图片'), 413
    try:
        with Image.open(BytesIO(raw)) as source:
            if source.format not in ('JPEG', 'PNG', 'WEBP') or source.width * source.height > 20_000_000:
                raise ValueError()
            avatar = ImageOps.fit(ImageOps.exif_transpose(source).convert('RGBA'), (256, 256), method=Image.Resampling.LANCZOS)
            matte = Image.new('RGB', avatar.size, '#f4eadc')
            matte.paste(avatar, mask=avatar.getchannel('A'))
    except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError):
        return jsonify(message='请上传有效的 JPG、PNG 或 WebP 图片，最多 2000 万像素'), 400
    directory = Path(current_app.instance_path) / 'avatars'
    directory.mkdir(parents=True, exist_ok=True)
    version = uuid4().hex
    temporary = directory / f'{user.id}-{version}.tmp'
    try:
        matte.save(temporary, 'JPEG', quality=89)
        temporary.replace(directory / f'{user.id}.jpg')
        user.avatar_url = f'/api/profile/avatar?v={version}'
        db.session.commit()
    finally:
        temporary.unlink(missing_ok=True)
    return jsonify(avatar_url=user.avatar_url)


@content_bp.get('/profile')
@jwt_required()
def profile():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    return jsonify(build_profile(user))


@content_bp.patch('/profile')
@jwt_required()
def save_profile():
    user = current_user()
    if not user:
        return jsonify(message='用户不存在'), 404
    data = request.get_json(silent=True) or {}
    return jsonify(update_profile(user, data))


@content_bp.get('/health')
def health():
    return jsonify(status='ok', database=db.engine.url.drivername)
