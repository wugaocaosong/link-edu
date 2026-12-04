"""Platform operators and account activity. All times are UTC."""
from datetime import datetime

from extensions import db


class Operator(db.Model):
    __tablename__ = 'platform_operators'
    id = db.Column(db.Integer, primary_key=True)
    account = db.Column(db.String(64), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)


class OperatorSession(db.Model):
    __tablename__ = 'platform_operator_sessions'
    digest = db.Column(db.String(64), primary_key=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('platform_operators.id'), nullable=False)
    csrf = db.Column(db.String(64), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)


class AccountEvent(db.Model):
    __tablename__ = 'platform_account_events'
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    actor = db.Column(db.String(100), nullable=False)
    action = db.Column(db.String(32), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey('tenants.id'))
    before = db.Column(db.String(128))
    after = db.Column(db.String(128))


def log_event(actor, action, user_id=None, tenant_id=None, before=None, after=None):
    db.session.add(AccountEvent(actor=actor, action=action, user_id=user_id, tenant_id=tenant_id,
                                before=before, after=after))
