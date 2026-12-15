"""Per-account assistant usage accounting without trial-grant limits."""
import math
import os

from sqlalchemy import func, select, union_all

from classroom_models import ApiUsage, CreditUsage
from extensions import db


class AssistantTrialGrant(db.Model):
    __tablename__ = 'assistant_trial_grants'

    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    amount_cents = db.Column(db.Integer, nullable=False)


class QuotaExceeded(ValueError):
    pass


def conversion_rate():
    rate = float(os.getenv('USD_CNY_BUDGET_RATE', '8'))
    if not math.isfinite(rate) or rate < 1:
        raise ValueError('美元额度换算配置无效')
    return rate


def check(connection, user_id, amount, currency='CNY'):
    # Keep per-account usage receipts, but do not enforce trial grants as a quota.
    return None


def status(user_id):
    with db.engine.connect() as connection:
        return balance(connection, user_id)


def balance(connection, user_id):
    return {'allowance_cny': None, 'remaining_cny': None, 'unlimited': True}


def usage_query(user_id, turn=None):
    sources = []
    for table, reserved, charged, rate in (
            (ApiUsage, ApiUsage.reserved_cny, ApiUsage.charged_cny, 1),
            (CreditUsage, CreditUsage.reserved_usd, CreditUsage.charged_usd, conversion_rate())):
        query = select(table.id, table.service, table.created_at, table.assistant_turn,
                       (reserved * rate).label('reserved'), (charged * rate).label('charged')).where(
                           table.assistant_user_id == user_id)
        if turn is not None:
            query = query.where(table.assistant_turn == turn)
        sources.append(query)
    return union_all(*sources).subquery()


def receipt(user_id, turn):
    usage = usage_query(user_id, turn)
    with db.engine.connect() as connection:
        rows = connection.execute(select(usage.c.charged, usage.c.reserved)).all()
        return {**balance(connection, user_id),
                'charged_cny': round(sum(row.charged or 0 for row in rows), 6),
                'pending_cny': round(sum(row.reserved for row in rows if row.charged is None), 6),
                'calls': len(rows)}


def history(user_id, page):
    usage = usage_query(user_id)
    rows_query = select(usage).order_by(usage.c.created_at.desc(), usage.c.id.desc(), usage.c.service).offset(page * 25).limit(26)
    with db.engine.connect() as connection:
        rows = connection.execute(rows_query).all()
        return {**balance(connection, user_id), 'has_more': len(rows) > 25,
                'items': [{'service': row.service, 'turn': row.assistant_turn,
                           'at': row.created_at.isoformat()+'Z',
                           'status': 'pending' if row.charged is None else 'settled',
                           'amount_cny': round(row.reserved if row.charged is None else row.charged, 6)}
                          for row in rows[:25]]}
