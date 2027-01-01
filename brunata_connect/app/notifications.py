"""Store anonymous notification events alongside the import that caused them."""

import secrets

OFF = {"readings": False, "errors": False}


def preferences(db):
    return db.get("notifications", OFF)


def notices(db):
    """Only these opaque event IDs may travel over the authenticated read API."""
    return {key: db.get(f"notice_{key}") for key in OFF}


def _validate(settings):
    if (
        not isinstance(settings, dict) or settings.keys() != OFF.keys()
        or not all(type(value) is bool for value in settings.values())
    ):
        raise ValueError


def configure(db, settings):
    if isinstance(settings, dict) and "previous" in settings:
        settings = settings.copy()
        previous = settings.pop("previous")
        _validate(previous)
        _validate(settings)
        # Another tab may have changed an untouched switch before the next poll.
        saved = preferences(db)
        settings = {key: value if value != previous[key] else saved[key]
                    for key, value in settings.items()}
    else:
        _validate(settings)
    current = notices(db)
    if not settings["readings"]:
        current["readings"] = None
    if not settings["errors"]:
        current["errors"] = None
    elif db.get("blocked") and current["errors"] is None:
        current["errors"] = secrets.token_hex(16)
    db.put(
        notifications=settings, notice_readings=current["readings"],
        notice_errors=current["errors"], notice_failures=db.get("notice_failures", 0)
        if settings["errors"] else 0,
    )


def success(db, new_months):
    # Store.save calls this before committing the rows. A backfill during
    # calendar repair and the initial import never announce existing history.
    fields = {"notice_failures": 0, "notice_errors": None}
    if new_months and db.get("sync_date") and preferences(db)["readings"]:
        fields["notice_readings"] = secrets.token_hex(16)
    return fields


def failure(db, *, blocked=False):
    if not preferences(db)["errors"]:
        return {}
    count = min(db.get("notice_failures", 0) + 1, 2)
    fields = {"notice_failures": count}
    if (blocked or count == 2) and not db.get("notice_errors"):
        fields["notice_errors"] = secrets.token_hex(16)
    return fields
