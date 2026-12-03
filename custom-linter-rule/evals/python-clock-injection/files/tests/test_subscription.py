from datetime import datetime, timedelta, timezone

from app.domain.subscription import Subscription


class FixedClock:
    def __init__(self, at):
        self.at = at

    def now(self):
        return self.at


def test_next_renewal():
    at = datetime(2026, 1, 31, 23, 59, tzinfo=timezone.utc)
    sub = Subscription("pro", timedelta(days=30))
    assert sub.next_renewal(FixedClock(at)) == at + timedelta(days=30)


def test_smoke_now_is_recent():
    assert datetime.now(timezone.utc).year >= 2026
