"""Aggregate operational facts without loading private classroom evidence."""
from datetime import datetime, time, timedelta

from sqlalchemy import func

from admin_models import AccountEvent
from classroom_models import ApiUsage, Classroom, CreditUsage
from extensions import db
from models import TrainingSession, User


REPORT_LABELS = {'idle':'未生成','queued':'排队中','running':'生成中','completed':'已完成',
                 'failed':'失败','insufficient':'证据不足','deleted':'已删除'}


def weekly_counts(timestamp, count, start, until, *conditions):
    day = func.date(timestamp)
    rows = (db.session.query(day, count).filter(timestamp >= start, timestamp < until, *conditions)
            .group_by(day).all())
    return {str(date): value for date, value in rows}


def overview_metrics(today=None):
    today = today or datetime.utcnow().date()
    days = [today - timedelta(days=i) for i in reversed(range(7))]
    start = datetime.combine(days[0], time.min)
    until = datetime.combine(today + timedelta(days=1), time.min)
    logins = weekly_counts(AccountEvent.created_at, func.count(func.distinct(AccountEvent.user_id)),
                          start, until, AccountEvent.action == 'login')
    training = weekly_counts(TrainingSession.started_at, func.count(TrainingSession.id), start, until)
    trend = [dict(day=d.strftime('%m-%d'), users=logins.get(d.isoformat(), 0),
                  training=training.get(d.isoformat(), 0)) for d in days]
    counts = dict(db.session.query(Classroom.report_state,func.count(Classroom.session_id))
                  .group_by(Classroom.report_state).all())
    report_total = sum(counts.values())
    reports = [(k, REPORT_LABELS.get(k,k), n, round(100*n/report_total,1)) for k,n in
               sorted(counts.items(), key=lambda item:-item[1])]
    events = AccountEvent.query.filter(AccountEvent.created_at>=start,AccountEvent.created_at<until)
    active = events.filter_by(action='login').with_entities(func.count(func.distinct(AccountEvent.user_id))).scalar()
    usage = []
    for ledger, charge, currency in [(ApiUsage, ApiUsage.charged_cny,'CNY'),(CreditUsage,CreditUsage.charged_usd,'USD')]:
        rows = (db.session.query(ledger.service,func.count(ledger.id),func.count(charge),func.sum(charge))
                .filter(ledger.created_at>=start,ledger.created_at<until).group_by(ledger.service)
                .order_by(ledger.service).all())
        usage.extend((service,currency,n,billed,amount) for service,n,billed,amount in rows)
    minutes = db.session.query(func.sum(TrainingSession.duration_minutes)).scalar() or 0
    return dict(trend=trend, maximum=max([1]+[max(d['users'],d['training']) for d in trend]),
                accounts=User.query.count(),active=active,training=TrainingSession.query.count(),
                minutes=minutes,reports=reports,completed=counts.get('completed',0),classrooms=report_total,
                usage=usage,denied=events.filter(AccountEvent.action.in_(('login_denied','operator_denied'))).count(),
                recent=AccountEvent.query.order_by(AccountEvent.id.desc()).limit(6).all(),
                new_users=User.query.filter(User.created_at>=start,User.created_at<until).count(),
                disabled=User.query.filter_by(account_status='disabled').count(),date=today.isoformat())
