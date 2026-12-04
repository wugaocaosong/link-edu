from types import SimpleNamespace

import pytest

from admin_models import AccountEvent
from extensions import db
from platform_admin import create_console, set_operator
from test_classroom_base import app


def test_demo_login_requires_local_demo_listener(app):
    config = type('LocalConsole', (), {'TESTING': True, 'SQLALCHEMY_DATABASE_URI': str(db.engine.url)})
    def login(console, headers=None):
        client = console.test_client()
        client.get('/admin/login')
        with client.session_transaction('/admin/') as state:
            csrf = state['csrf']
        return client.post('/admin/login', data={'account':'demo','password':'123456','csrf':csrf},
                           headers=headers, environ_overrides={'REMOTE_ADDR':'127.0.0.1'})
    local = create_console(config, local_demo=True)
    assert login(local).status_code == 302
    assert login(local, {'X-Forwarded-For':'192.0.2.1'}).status_code == 401
    assert login(create_console(config)).status_code == 401
    config.PUBLIC_DEPLOYMENT = True
    with pytest.raises(ValueError):
        create_console(config, local_demo=True)


@pytest.fixture
def setup(app):
    config=type('TestConsole',(),{'TESTING':True,'SQLALCHEMY_DATABASE_URI':str(db.engine.url)})
    console=create_console(config)
    with console.app_context():
        set_operator('ops','test-password-for-operator')
    regular=app.test_client()
    admin=console.test_client()
    def token():
        with admin.session_transaction('/admin/') as s:
            return s['csrf']
    def post(path,**data):
        return admin.post(path,data={'csrf':token(),**data})
    admin.get('/admin/login')
    assert post('/admin/login',account='ops',password='test-password-for-operator').status_code==302
    return SimpleNamespace(admin=admin,normal=regular,post=post)


def test_console_is_separate_and_requires_its_own_session(app,setup):
    normal,admin=setup.normal,setup.admin
    assert normal.get('/admin/').status_code==404
    assert admin.get('/api/auth/me').status_code==404
    assert admin.get('/admin/').status_code==200
    assert admin.post('/admin/users',data={'name':'test'}).status_code==403
    stolen=admin.get_cookie('link_operator',path='/admin').value
    assert setup.post('/admin/logout').status_code==302
    replay=admin.application.test_client()
    replay.set_cookie('link_operator',stolen,path='/admin')
    assert replay.get('/admin/').location.endswith('/admin/login')
    assert admin.get('/admin/events').location.endswith('/admin/login')
    assert admin.get('/admin/style.css').status_code==200


def test_operating_metrics_keep_unique_users_and_currencies_separate(app, setup):
    from datetime import date, datetime
    from admin_models import log_event
    from classroom_models import ApiUsage, CreditUsage
    from models import User
    from services.operator_metrics import overview_metrics
    user = User(account='metric-user',name='指标测试',password_hash='unused')
    db.session.add(user)
    db.session.flush()
    for _ in range(2):
        log_event('user','login',user.id)
    db.session.add(ApiUsage(service='voice',reserved_cny=0.3,charged_cny=0.2))
    db.session.add(CreditUsage(service='chat',model='test',account='test',reserved_usd=0.1))
    db.session.commit()
    data=overview_metrics(datetime.utcnow().date())
    assert data['active']==1 and data['trend'][-1]['users']==1 and len(data['trend'])==7
    assert ('voice','CNY',1,1,0.2) in data['usage'] and ('chat','USD',1,0,None) in data['usage']
    assert '数据总览' in setup.admin.get('/admin/overview').text
    assert '没有匹配的课堂' in setup.admin.get('/admin/reports?state=failed').text


def test_registered_account_lifecycle_and_authorization(app,setup):
    normal,admin,post=setup.normal,setup.admin,setup.post
    def register(account):
        r=normal.post('/api/auth/register',json=dict(account=account,name=account,password='pass12345'))
        assert r.status_code==201
        return r.json['user']['id']
    def signin(account):
        return normal.post('/api/auth/login',json=dict(account=account,password='pass12345'))
    def auth(account):
        return {'Authorization':'Bearer '+signin(account).json['access_token']}
    uid=register('student1')
    register('founder')
    founder=auth('founder')
    student=auth('student1')
    def school(name):
        return normal.post('/api/tenants',headers=founder,json={'name':name,'kind':'school'}).json['tenant']['id']
    a,b=school('甲校'),school('乙校')
    membership=f'/admin/users/{uid}/membership'
    for tid in (a,b):
        assert post(membership,tenant_id=tid,role='student',prior='').status_code==302
    assert post(membership,tenant_id=a,role='admin',prior='student').status_code==302
    assert normal.get(f'/api/tenants/{a}/members',headers=student).status_code==200
    assert normal.get(f'/api/tenants/{b}/members',headers=student).status_code==403
    assert post(membership,tenant_id=a,role='remove',prior='admin').status_code==302
    assert normal.get(f'/api/tenants/{a}/members',headers=student).status_code==403
    assert post(f'/admin/users/{uid}/update',action='rename',name='新姓名').status_code==302
    assert '新姓名' in admin.get('/admin/?q=student1').text
    for old,new in [('active','disabled'),('disabled','active'),('active','deleted'),('deleted','active')]:
        assert post(f'/admin/users/{uid}/update',action='state',prior=old,state=new).status_code==302
        assert normal.get('/api/auth/me',headers=student).status_code==401
        if new!='active':
            assert signin('student1').status_code==401
    assert signin('student1').status_code==200
    assert post('/admin/users',account='new',name='新增',password='abcdefgh',role='teacher').status_code==302
    assert post('/admin/users',account='new',name='重复',password='abcdefgh',role='teacher').status_code==409
    assert admin.get(f'/admin/users/{uid}').status_code==200
    assert admin.get('/admin/events?action=member_role').status_code==200
    audit=AccountEvent.query.filter_by(action='member_role',user_id=uid).one()
    assert (audit.actor,audit.tenant_id,audit.before,audit.after)==('operator:ops',a,'student','admin')
    assert AccountEvent.query.filter_by(user_id=uid,action='login').count()==2
