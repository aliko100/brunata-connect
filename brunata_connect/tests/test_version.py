"""The installed app must identify itself consistently without real traffic."""

import json
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

from app import account


class VersionTest(unittest.IsolatedAsyncioTestCase):
    async def test_runtime_version_matches_the_integration(self):
        manifest = Path(__file__).resolve().parents[2] / "custom_components/brunata_connect/manifest.json"
        version = json.loads(manifest.read_text())["version"]
        with (
            patch("app.server.create"),
            patch("aiohttp.web.run_app"),
            patch("os.umask"),
            patch("app.diagnostics.configure"),
            patch("app.diagnostics.log.info") as log,
        ):
            runpy.run_module("app.__main__", run_name="__main__")
            message, *args = log.call_args.args
            self.assertIn(f"BRUNATA Connect {version} startet", message % tuple(args))

        with patch("app.account._preflight", return_value=("demo", "state")) as preflight:
            async with account.resident_session():
                client = preflight.call_args.args[0]
                self.assertEqual(client.headers["User-Agent"], f"BRUNATA-Connect/{version}")
