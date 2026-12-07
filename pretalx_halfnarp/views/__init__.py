import contextlib
from datetime import datetime, timedelta

from django.utils import timezone

HASH_COOKIE = "halfnarp_hash"


def voting_is_enabled(event):
    until = None
    with contextlib.suppress(AttributeError):
        until = event.settings.halfnarp_allow_voting_until
    if until is None:
        return not event.current_schedule

    # `until` is a date; voting is allowed through the end of the selected
    # day, interpreted in the event's own timezone.
    deadline = timezone.make_aware(
        datetime.combine(until + timedelta(days=1), datetime.min.time()), event.tz
    )
    return timezone.now() < deadline
