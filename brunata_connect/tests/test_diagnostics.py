import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from app import diagnostics, portal
from app.server import Connect


class Diagnostics(unittest.IsolatedAsyncioTestCase):
    async def test_stdout(self):
        app = Connect(":memory:")
        self.addCleanup(app.db.conn.close)
        old_handlers = diagnostics.log.handlers[:]
        old_level = diagnostics.log.level
        self.addCleanup(setattr, diagnostics.log, "handlers", old_handlers)
        self.addCleanup(diagnostics.log.setLevel, old_level)
        out = io.StringIO()
        login = {"email": "demo@example.org", "password": "dummy-secret"}
        with redirect_stdout(out), patch.object(app.discovery, "start"):
            diagnostics.configure()
            with patch(
                "app.portal.fetch", side_effect=RuntimeError("cookie=private-text")
            ):
                await app.sync("test", login)
            with patch(
                "app.portal.fetch",
                return_value=portal.Readings({("2024-01", False): 12345.678}, "HTTP"),
            ):
                await app.sync("manual", login)
            with patch("app.portal.fetch", side_effect=portal.FormatError("chart")):
                await app.sync("history", login)
        output = out.getvalue()
        self.assertIn("Typ=RuntimeError", output)
        self.assertIn("SQLite aktualisiert", output)
        self.assertIn("Quelle=HTTP", output)
        self.assertIn(str(portal.FormatError("chart")), output)
        self.assertRegex(output, r"\[BRUNATA [a-f0-9]{6}\]")
        for secret in (*login.values(), "private-text", "cookie", "12345.678"):
            self.assertNotIn(secret, output)
