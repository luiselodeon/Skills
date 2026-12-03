from dataclasses import dataclass
from datetime import datetime, timedelta

GRACE_PERIOD = timedelta(days=7)


@dataclass(frozen=True)
class Invoice:
    id: str
    amount_cents: int
    issued_at: datetime
    due_at: datetime

    def is_overdue(self, at: datetime) -> bool:
        return at > self.due_at + GRACE_PERIOD
