"""Local operator console. Start with python platform_admin.py serve."""
import argparse
import getpass
import hashlib
import hmac
import os
import secrets
import time
from collections import deque
from datetime import datetime, timedelta
from threading import Lock

from flask import Flask, abort, g, redirect, render_template, request, session, url_for
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from admin_models import AccountEvent, Operator, OperatorSession, log_event
from config import Config
from extensions import db
from models import TrainingSession, User
from classroom_models import Classroom
from services.operator_metrics import REPORT_LABELS, overview_metrics
from tenancy import Tenant, TenantMembership, personal_tenant_for


STATES = {'active':'启用', 'disabled':'停用', 'deleted':'已归档'}
ROLES = {'student':'学生', 'teacher':'教师', 'admin':'机构管理员', 'owner':'所有者'}
ACTIONS = {'register':'自主注册', 'create':'后台新建', 'login':'用户登录', 'login_denied':'用户登录未通过',
           'state':'账号状态', 'rename':'修改姓名', 'member_role':'成员角色', 'member_add':'加入机构',
           'member_remove':'移出机构', 'operator_login':'管理员登录', 'operator_denied':'管理员登录未通过',
           'operator_logout':'管理员退出'}
PAGE_SIZE = 25


def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()


def create_console(config=Config, *, local_demo=False):
    app = Flask(__name__)
    app.config.from_object(config)
    app.config.update(SECRET_KEY=secrets.token_hex(32), SESSION_COOKIE_NAME='link_operator',
                      SESSION_COOKIE_PATH='/admin', SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict',
                      SESSION_COOKIE_SECURE=os.environ.get('LINK_ADMIN_HTTPS') == '1', MAX_CONTENT_LENGTH=16384,
                      TRUSTED_HOSTS=['localhost','127.0.0.1','[::1]'])
    if local_demo and app.config.get('PUBLIC_DEPLOYMENT'):
        raise ValueError('演示口令仅限本机环境')
    db.init_app(app)
    if local_demo:
        with app.app_context():
            if not Operator.query.filter_by(account='demo').first():
                # The demo login is enabled only in this process, not by a reusable database password.
                set_operator('demo', secrets.token_urlsafe(32))
    attempts = deque()
    guard = Lock()
    dummy_hash = generate_password_hash(secrets.token_urlsafe(32))

    @app.before_request
    def authorize():
        if not request.endpoint:
            return
        csrf = session.setdefault('csrf', secrets.token_urlsafe(32))
        if request.method == 'POST' and not hmac.compare_digest(
                csrf.encode(), request.form.get('csrf','').encode()):
            abort(403, description='表单已失效，请刷新页面')
        g.operator = None
        token = session.get('token')
        if token:
            record = db.session.get(OperatorSession, digest(token))
            if record and record.expires_at > datetime.utcnow() and record.csrf == csrf:
                g.operator = db.session.get(Operator, record.operator_id)
        if request.endpoint not in ('login', 'root', 'style', 'cover') and not g.operator:
            return redirect(url_for('login'))

    @app.after_request
    def headers(response):
        response.headers.update({'Cache-Control':'no-store','X-Frame-Options':'DENY',
            'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
            'Content-Security-Policy':"default-src 'none'; img-src 'self'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"})
        return response

    @app.context_processor
    def labels():
        return dict(states=STATES, roles=ROLES, actions=ACTIONS, csrf=session.get('csrf'))

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(409)
    @app.errorhandler(429)
    def error(exc):
        db.session.rollback()
        return render_template('operator.html', page='error', message=exc.description), exc.code

    @app.errorhandler(IntegrityError)
    def conflict(_exc):
        db.session.rollback()
        return render_template('operator.html', page='error', message='记录已存在或已变更，请刷新。'),409

    @app.get('/')
    def root():
        return redirect(url_for('dashboard'))

    @app.get('/admin/style.css')
    def style():
        return app.send_static_file('operator.css')

    @app.get('/admin/cover.png')
    def cover():
        return app.send_static_file('operator-cover.png')

    @app.get('/admin/overview')
    def overview():
        return render_template('operator.html', page='overview', data=overview_metrics())

    @app.get('/admin/reports')
    def reports():
        state = request.args.get('state','')
        query = db.session.query(Classroom.session_id, Classroom.report_state, Classroom.started_at,
                                 User.id.label('uid'), User.name).join(User, User.id == Classroom.user_id)
        if state:
            query = query.filter(Classroom.report_state == state)
        rows = query.order_by(Classroom.started_at.desc(),Classroom.session_id.desc()).paginate(
            page=request.args.get('p',1,type=int),per_page=PAGE_SIZE)
        return render_template('operator.html',page='reports',records=rows.items,rows=rows,
                               state=state,labels=REPORT_LABELS)

    @app.route('/admin/login', methods=['GET','POST'])
    def login():
        if request.method=='GET':
            if g.operator:
                return redirect(url_for('overview'))
            return render_template('operator.html',page='login', default_account='demo' if local_demo else '')
        with guard:
            now=time.monotonic()
            while attempts and attempts[0]<now-300:
                attempts.popleft()
            if len(attempts)>=12:
                abort(429, description='尝试过多，请在五分钟后重试')
            attempts.append(now)
        operator = Operator.query.filter_by(account=request.form.get('account','')[:64]).first()
        password=request.form.get('password','')[:256]
        ok = check_password_hash(operator.password_hash if operator else dummy_hash,password)
        if operator and operator.account == 'demo' and password == '123456':
            ok = (local_demo and request.remote_addr in ('127.0.0.1','::1')
                  and not any(h in request.headers for h in ('Forwarded','X-Forwarded-For','X-Forwarded-Host')))
        if not ok or not operator:
            log_event('console','operator_denied')
            db.session.commit()
            return render_template('operator.html',page='login',message='管理账号或口令有误'),401
        if session.get('token'):
            OperatorSession.query.filter_by(digest=digest(session['token'])).delete()
        session.clear()
        session.update(token=secrets.token_urlsafe(32),csrf=secrets.token_urlsafe(32))
        OperatorSession.query.filter(OperatorSession.expires_at<=datetime.utcnow()).delete()
        db.session.add(OperatorSession(digest=digest(session['token']),csrf=session['csrf'], operator_id=operator.id,
                                       expires_at=datetime.utcnow()+timedelta(hours=2)))
        log_event('operator:'+operator.account,'operator_login')
        db.session.commit()
        with guard:
            attempts.clear()
        return redirect(url_for('overview'))

    @app.post('/admin/logout')
    def logout():
        OperatorSession.query.filter_by(digest=digest(session['token'])).delete()
        log_event('operator:'+g.operator.account,'operator_logout')
        db.session.commit()
        session.clear()
        return redirect(url_for('login'))

    @app.get('/admin/')
    def dashboard():
        q = request.args.get('q','').strip()[:64]
        state = request.args.get('state','')
        if state and state not in STATES:
            abort(400)
        query = User.query
        if q:
            query = query.filter(or_(User.account.contains(q,autoescape=True),User.name.contains(q,autoescape=True)))
        if state:
            query = query.filter_by(account_status=state)
        users = query.order_by(User.id.desc()).paginate(page=request.args.get('p',1,type=int),per_page=PAGE_SIZE)
        ids=[u.id for u in users.items]
        last=dict(db.session.query(AccountEvent.user_id,func.max(AccountEvent.created_at))
                  .filter(AccountEvent.action=='login',AccountEvent.user_id.in_(ids)).group_by(AccountEvent.user_id).all())
        since=datetime.utcnow()-timedelta(days=7)
        active=db.session.query(func.count(func.distinct(AccountEvent.user_id))).filter(
            AccountEvent.action=='login',AccountEvent.created_at>=since).scalar()
        orgs=(db.session.query(Tenant,func.count(TenantMembership.id)).outerjoin(
            TenantMembership,(TenantMembership.tenant_id==Tenant.id)&(TenantMembership.status=='active'))
            .filter(Tenant.kind!='personal',Tenant.status=='active').group_by(Tenant.id).order_by(Tenant.id).all())
        return render_template('operator.html',page='dashboard',users=users,q=q,state=state,last=last,orgs=orgs,
                               total=User.query.count(),active=active,new=User.query.filter(User.created_at>=since).count())

    @app.post('/admin/users')
    def add_user():
        account=request.form.get('account','').strip()
        name=request.form.get('name','').strip()
        password=request.form.get('password','')
        role=request.form.get('role')
        if not (1<=len(account)<=64 and 1<=len(name)<=64 and 8<=len(password)<=128 and role in ('student','teacher')):
            abort(400,description='请填写账号、姓名、身份及至少八位的密码')
        u=User(account=account,name=name,password_hash=generate_password_hash(password),role=role)
        db.session.add(u)
        db.session.flush()
        personal_tenant_for(u)
        log_event('operator:'+g.operator.account,'create',u.id)
        db.session.commit()
        return redirect(url_for('detail',uid=u.id))

    @app.get('/admin/users/<int:uid>')
    def detail(uid):
        u=db.get_or_404(User,uid)
        members=(db.session.query(TenantMembership,Tenant).join(Tenant,Tenant.id==TenantMembership.tenant_id)
                 .filter(TenantMembership.user_id==uid,TenantMembership.status=='active').order_by(Tenant.id).all())
        member_ids={t.id for _,t in members}
        choices=[t for t in Tenant.query.filter(Tenant.kind!='personal',Tenant.status=='active').order_by(Tenant.name)
                 if t.id not in member_ids]
        history=AccountEvent.query.filter_by(user_id=uid).order_by(AccountEvent.id.desc()).limit(20).all()
        activity = (db.session.query(func.count(TrainingSession.id),func.sum(TrainingSession.duration_minutes),
                                     func.max(TrainingSession.started_at)).filter_by(user_id=uid).one())
        return render_template('operator.html',page='detail',u=u,members=members,choices=choices,
                               history=history,activity=activity)

    @app.post('/admin/users/<int:uid>/update')
    def update(uid):
        u=db.get_or_404(User,uid,with_for_update=True)
        op=request.form.get('action')
        actor='operator:'+g.operator.account
        if op=='rename':
            value=request.form.get('name','').strip()
            if not 1<=len(value)<=64:
                abort(400)
            if u.name!=value:
                log_event(actor,'rename',uid,before=u.name,after=value)
                u.name=value
        elif op=='state':
            value=request.form.get('state')
            if value not in STATES or request.form.get('prior')!=u.account_status:
                abort(409,description='状态已变化，请重新打开账号')
            if u.account_status!=value:
                log_event(actor,'state',uid,before=u.account_status,after=value)
                u.account_status=value
                u.auth_version+=1
        else:
            abort(400)
        db.session.commit()
        return redirect(url_for('detail',uid=uid))

    @app.post('/admin/users/<int:uid>/membership')
    def membership(uid):
        u=db.get_or_404(User,uid,with_for_update=True)
        tid=request.form.get('tenant_id',type=int)
        org=db.get_or_404(Tenant,tid,with_for_update=True) if tid else None
        if not org or org.kind=='personal' or org.status!='active':
            abort(400,description='请选择有效机构')
        member=TenantMembership.query.filter_by(user_id=uid,tenant_id=tid).with_for_update().first()
        old=member.role if member and member.status=='active' else None
        value=request.form.get('role')
        if old=='owner' or value not in ('remove','student','teacher','admin'):
            abort(403,description='机构所有者须通过所有权移交流程变更')
        if request.form.get('prior','')!=(old or ''):
            abort(409,description='成员记录已变化，请刷新')
        if value=='remove' and old:
            member.status='removed'
            log_event('operator:'+g.operator.account,'member_remove',uid,tid,before=old)
        elif value!='remove' and value!=old:
            if not old and (TenantMembership.query.filter_by(tenant_id=tid,status='active').count()>=100
                            or TenantMembership.query.filter_by(user_id=u.id,status='active').count()>=10):
                abort(409,description='已达到机构或账号成员上限')
            if not member:
                member=TenantMembership(user_id=uid,tenant_id=tid)
                db.session.add(member)
            member.role,member.status=value,'active'
            log_event('operator:'+g.operator.account,'member_role' if old else 'member_add',uid,tid,old,value)
        db.session.commit()
        return redirect(url_for('detail',uid=uid))

    @app.get('/admin/events')
    def events():
        action=request.args.get('action','')
        query=AccountEvent.query
        if action:
            if action not in ACTIONS:
                abort(400)
            query=query.filter_by(action=action)
        period=request.args.get('period','')
        actor=request.args.get('actor','').strip()[:100]
        if period not in ('','1','7','30'):
            abort(400)
        if period:
            query=query.filter(AccountEvent.created_at>=datetime.utcnow()-timedelta(days=int(period)))
        if actor:
            query=query.filter(AccountEvent.actor.contains(actor,autoescape=True))
        history=query.order_by(AccountEvent.id.desc()).paginate(page=request.args.get('p',1,type=int),per_page=PAGE_SIZE)
        return render_template('operator.html',page='events',history=history,action=action,period=period,actor=actor)

    return app


def set_operator(account, password, replace=False):
    if not 1<=len(account)<=64 or not 14<=len(password)<=128:
        raise ValueError('管理账号为1至64字，独立口令为14至128字')
    operator=Operator.query.filter_by(account=account).first()
    if operator and not replace:
        raise ValueError('管理员已存在；如需重置请显式选择 reset')
    if not operator:
        operator=Operator(account=account)
        db.session.add(operator)
    else:
        OperatorSession.query.filter_by(operator_id=operator.id).delete()
    operator.password_hash=generate_password_hash(password)
    db.session.commit()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=['serve','create','reset'])
    parser.add_argument('--account',default='operator')
    parser.add_argument('--port',type=int,default=5101)
    parser.add_argument('--local-demo', action='store_true', help='启用仅限本机的 demo 管理登录')
    args=parser.parse_args()
    console=create_console(local_demo=args.command=='serve' and args.local_demo)
    if args.command=='serve':
        from werkzeug.serving import run_simple
        run_simple('127.0.0.1',args.port,console,threaded=True,use_reloader=False,use_debugger=False)
    else:
        with console.app_context():
            secret=getpass.getpass('管理口令：')
            if secret!=getpass.getpass('再次输入：'):
                raise SystemExit('两次口令不一致')
            set_operator(args.account,secret,replace=args.command=='reset')
