from datetime import datetime as dt

from app.domain.models import Invoice

DAILY_RATE = 0.0005


def late_fee_cents(invoice: Invoice) -> int:
    today = dt.utcnow()
    if not invoice.is_overdue(today):
        return 0
    days = (today - invoice.due_at).days
    return round(invoice.amount_cents * DAILY_RATE * days)
