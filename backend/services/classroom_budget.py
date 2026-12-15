"""Usage ledger. Keep accounting records, but never stop calls at a spend ceiling."""
import os
import math
import threading
from sqlalchemy import func
from extensions import db
from classroom_models import ApiUsage
from services.classroom_locks import budget_file_lock
from services.assistant_billing_context import assistant_turn

lock = threading.RLock()


def status():
    total = float(db.session.query(func.coalesce(func.sum(
        func.coalesce(ApiUsage.charged_cny, ApiUsage.reserved_cny)), 0)).scalar())
    result = {'spent_and_reserved_cny': round(total, 4), 'warning': False,
            'stopped': False, 'unlimited': True, 'limit_cny': None, 'stop_cny': None,
            'pricing_confirmed': os.getenv('AI_PRICING_CONFIRMED', '').lower() == 'true'}
    if os.getenv('CLASSROOM_LLM_PROVIDER', '').lower() == 'openai_next':
        from services.classroom_credits import status as credit_status
        result['credits'] = credit_status()
        result['pricing_confirmed'] = result['pricing_confirmed'] and result['credits']['pricing_confirmed']
        result['stopped'] = result['stopped'] or result['credits']['accounts']['dialogue']['stopped']
        result['warning'] = result['warning'] or any(a['warning'] for a in result['credits']['accounts'].values())
    return result


def reserve(service, amount, session_id=None, assistant_user_id=None, *, enforce_assistant_quota=True):
    if os.getenv('AI_PRICING_CONFIRMED', '').lower() != 'true':
        raise ValueError('请先核对云服务单价并配置 AI_PRICING_CONFIRMED=true')
    with lock, budget_file_lock():
        # A fresh transaction avoids a stale snapshot from the caller's earlier reads.
        with db.engine.begin() as connection:
            if not math.isfinite(amount) or amount <= 0:
                raise ValueError('调用金额无效')
            result = connection.execute(ApiUsage.__table__.insert().values(
                service=service, session_id=session_id, assistant_user_id=assistant_user_id,
                assistant_turn=assistant_turn.get() if assistant_user_id is not None else None, reserved_cny=amount))
            return result.inserted_primary_key[0]


def settle(usage_id, charge, units):
    if not math.isfinite(charge) or charge < 0:
        raise ValueError('人民币用量无效，保留原预留')
    with lock, budget_file_lock():
        with db.engine.begin() as connection:
            connection.execute(ApiUsage.__table__.update().where(ApiUsage.id == usage_id).values(
                charged_cny=max(0, float(charge)), units=units, state='settled'))


def price(name):
    try:
        value = float(os.getenv(name, '0'))
    except ValueError:
        raise ValueError(f'请配置有效单价 {name}') from None
    if not 0 < value < 10000:
        raise ValueError(f'请配置有效单价 {name}')
    return value
