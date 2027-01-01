"""Fetch the selected heating months using one fresh resident session."""

from . import account, monthly_client
from .monthly import FormatError
from .monthly_http import AuthError as AuthError


class Readings(dict):
    def __init__(self, rows, source):
        super().__init__(rows)
        self.source = source


async def fetch(login, mode, *, years=(), mark_pending=None):
    """Read all requested years before returning anything to the storage layer."""

    def credentials():
        # Called only after the public form and its session have been verified.
        pair = login["email"], login["password"]
        if mark_pending:
            mark_pending(True)
        return pair

    async with account.resident_session(credentials) as session:
        if mark_pending:
            mark_pending(False)
        rows = await monthly_client.fetch_months(session, mode == "history", years=years)
    if not rows:
        raise FormatError("empty")
    return Readings(rows, "HTTP")
