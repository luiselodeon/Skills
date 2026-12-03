from dataclasses import dataclass
from datetime import timedelta

from app.domain.ports import Clock


@dataclass
class Subscription:
    plan: str
    renews_every: timedelta

    def next_renewal(self, clock: Clock):
        return clock.now() + self.renews_every
