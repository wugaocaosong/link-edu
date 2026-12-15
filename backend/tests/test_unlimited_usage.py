from datetime import datetime

from test_classroom_base import app
from services import assistant_quota, classroom_budget, classroom_credits, delivery_budget


def test_public_usage_has_no_cny_or_per_user_cap(app, monkeypatch):
    monkeypatch.setenv('AI_PRICING_CONFIRMED', 'true')
    monkeypatch.setenv('DELIVERY_BUDGET_CNY', '1')
    monkeypatch.setenv('DELIVERY_BUDGET_START', datetime.utcnow().isoformat())
    usage_id = classroom_budget.reserve('dialogue', 250, assistant_user_id=1)
    assert usage_id
    with app.app_context():
        with classroom_budget.db.engine.connect() as connection:
            assert assistant_quota.balance(connection, 1) == {
                'allowance_cny': None, 'remaining_cny': None, 'unlimited': True}
            assert assistant_quota.check(connection, 1, 250) is None
            assert delivery_budget.check(connection, 250) is None
    assert classroom_budget.status()['unlimited'] is True
    assert classroom_budget.status()['stopped'] is False


def test_openai_next_usage_has_no_purpose_ceiling(app, monkeypatch):
    monkeypatch.setenv('OPENAI_NEXT_PRICING_CONFIRMED', 'true')
    monkeypatch.setenv('OPENAI_NEXT_DIALOGUE_LIMIT_USD', '0.01')
    usage_id = classroom_credits.reserve('dialogue', 'dialogue', 'synthetic-model', 1)
    assert usage_id
    result = classroom_credits.status()
    assert result['unlimited'] is True
    assert result['accounts']['dialogue']['stopped'] is False
    assert result['accounts']['dialogue']['limit_usd'] is None
