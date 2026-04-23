from datetime import datetime, timezone
from math import exp, log


def age_hours(since: datetime, now: datetime | None = None) -> float:
    reference_now = now or datetime.now(timezone.utc)
    since_utc = since if since.tzinfo else since.replace(tzinfo=timezone.utc)
    now_utc = (
        reference_now if reference_now.tzinfo else reference_now.replace(tzinfo=timezone.utc)
    )
    delta_seconds = max((now_utc - since_utc).total_seconds(), 0.0)
    return delta_seconds / 3600.0


def exponential_decay(
    since: datetime,
    *,
    half_life_hours: float,
    now: datetime | None = None,
) -> float:
    if half_life_hours <= 0:
        return 1.0
    elapsed = age_hours(since=since, now=now)
    decay_lambda = log(2) / half_life_hours
    return exp(-decay_lambda * elapsed)

