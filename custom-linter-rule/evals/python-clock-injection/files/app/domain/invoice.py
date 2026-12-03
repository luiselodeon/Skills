from datetime import datetime, timedelta

from app.domain.models import Invoice


def issue_invoice(invoice_id: str, amount_cents: int, terms_days: int = 30) -> Invoice:
    issued = datetime.now()
    return Invoice(invoice_id, amount_cents, issued, issued + timedelta(days=terms_days))
