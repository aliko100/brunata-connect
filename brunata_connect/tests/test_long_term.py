"""Simulated calendar, real scheduler and on-disk database, no network."""

import asyncio
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import notifications
from app.model import DEFAULT
from app.server import Connect


class LongTerm(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory())) / "connect.sqlite"
        self.clock = self.enterContext(patch("app.server.now"))
        self.at("2023-12-01T12:00")
        self.enterContext(patch("app.server.Discovery.start"))
        self.app = Connect(self.path)
        self.addCleanup(lambda: self.app.db.conn.close())
        self.app.db.put(
            login={"email": "demo@example.invalid", "password": "fixture"},
            since=self.clock.return_value.timestamp(),
        )
        notifications.configure(self.app.db, {"readings": True, "errors": True})

    def at(self, utc):
        self.clock.return_value = datetime.fromisoformat(utc).replace(tzinfo=UTC)

    def restart(self):
        self.app.db.conn.close()
        self.app = Connect(self.path)

    async def tick(self, utc, response):
        """Run one real timer iteration and let the scheduled import finish."""
        self.at(utc)
        old_job = self.app.job
        with patch("app.portal.fetch", side_effect=[response]) as fetch:
            timer = asyncio.create_task(self.app.timer())
            await asyncio.sleep(0)
            timer.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await timer
            self.assertIsNot(self.app.job, old_job, utc)
            await self.app.job
            fetch.assert_awaited_once()
        return self.app.status()

    async def test_restart_prefers_new_month_and_resets_retry_budget(self):
        await self.tick("2023-12-16T05:00", TimeoutError())
        await self.tick("2023-12-16T05:15", TimeoutError())
        self.at("2024-01-17T10:00")
        self.restart()
        status = self.app.status()
        self.assertEqual(status["next"], "2024-01-16T06:00:00+01:00")
        self.assertEqual(status["next_reason"], "regular")
        self.assertNotIn("Wiederholung", status["sync_error"])
        failed = await self.tick("2024-01-17T10:00", TimeoutError())
        self.assertEqual(failed["next"], "2024-01-17T11:15:00+01:00")
        self.assertEqual(failed["next_reason"], "retry")
        self.restart()
        saved = await self.tick("2024-01-17T10:15", {("2023-12", False): 12})
        self.assertEqual(saved["data"]["last_month_period"], "2023-12")
        self.assertEqual(saved["next"], "2024-02-16T06:00:00+01:00")

    async def test_reimport_cannot_restore_replaced_forecast(self):
        await self.tick("2023-12-16T05:00", {("2023-11", False): 2, ("2023-12", True): 10})
        await self.tick("2024-01-16T05:00", {("2023-12", False): 0})
        self.assertEqual(self.app.db.months(True), {})
        await self.tick("2024-02-16T05:00", {("2023-12", True): 9, ("2024-01", False): 3})
        self.restart()
        self.assertEqual(self.app.db.months(False)["2023-12"], 0)
        self.assertEqual(self.app.db.months(True), {})

    async def test_check_supersedes_retry_even_during_backoff(self):
        await self.tick("2023-12-26T04:59", TimeoutError())
        self.assertEqual(self.app.status()["next"], "2023-12-26T06:00:00+01:00")
        self.at("2023-12-26T05:00")
        self.restart()
        self.assertEqual(self.app.status()["next_reason"], "check")
        await self.tick("2023-12-26T05:00", {("2023-11", False): 1})
        self.at("2023-12-26T05:14")
        self.assertEqual(self.app.status()["next_reason"], "regular")

    async def test_retry_expires_outside_catch_up_window(self):
        await self.tick("2023-12-26T05:00", TimeoutError())
        self.at("2024-01-02T10:00")
        self.restart()
        self.assertEqual(self.app.status()["next_reason"], "retry")
        self.at("2024-02-02T10:00")
        self.restart()
        self.assertEqual(self.app.status()["next"], "2024-01-26T06:00:00+01:00")
        self.assertEqual(self.app.status()["next_reason"], "check")

    async def test_leap_year_with_late_reading_gap_and_corrections(self):
        initial = await self.tick("2023-12-16T05:00", {
            ("2023-11", False): 4, ("2023-12", True): 10,
        })
        self.assertEqual(initial["next"], "2024-01-16T06:00:00+01:00")
        revised = await self.tick("2024-01-16T05:00", {
            ("2023-11", False): 4, ("2023-12", True): 11,
        })
        self.assertEqual(revised["data"]["last_month_period"], "2023-11")
        self.assertEqual(revised["forecast_kwh"], {"2023-12": 11})
        self.assertEqual(revised["missing_months"], ["2023-12"])
        self.assertEqual(revised["next_reason"], "check")
        self.assertIsNone(notifications.notices(self.app.db)["readings"])

        self.restart()
        zero = await self.tick("2024-01-26T05:00", {("2023-12", False): 0})
        self.assertEqual(zero["data"]["last_month"], 0)
        self.assertEqual(zero["missing_months"], [])
        self.assertEqual(zero["forecast_kwh"], {})
        self.assertEqual(zero["next"], "2024-02-16T06:00:00+01:00")
        event = notifications.notices(self.app.db)["readings"]
        self.assertIsNotNone(event)

        january = await self.tick("2024-02-16T05:00", {
            ("2024-01", False): 6,
            **{(f"2024-{i:02}", True): 2 for i in range(2, 13)},
        })
        self.assertEqual(january["data"]["forecast_year"], 28)
        self.assertEqual(january["next"], "2024-03-16T06:00:00+01:00")
        self.assertNotIn(notifications.notices(self.app.db)["readings"], (None, event))
        leap = await self.tick("2024-03-16T05:00", {
            ("2024-01", False): 5, ("2024-02", False): 0, ("2024-12", True): 4,
        })
        self.assertEqual(leap["sync_result"], {"new": ["2024-02"], "corrected": ["2024-01"]})
        self.assertEqual(leap["data"]["through"], "2024-02-29")
        self.assertEqual(leap["data"]["year_to_date"], 5)
        self.assertEqual(leap["data"]["forecast_year"], 27)
        self.assertEqual(leap["next"], "2024-04-16T06:00:00+02:00")
        event = notifications.notices(self.app.db)["readings"]

        correction = {("2024-01", False): 7, ("2024-12", True): 3}
        changed = await self.tick("2024-04-16T04:00", correction)
        self.assertEqual(changed["sync_result"], {"new": [], "corrected": ["2024-01"]})
        self.assertEqual(changed["data"]["year_to_date"], 7)
        self.assertEqual(changed["data"]["forecast_year"], 28)
        self.restart()
        repeated = await self.tick("2024-04-26T04:00", correction)
        self.assertEqual(repeated["sync_result"], {"new": [], "corrected": []})
        self.assertEqual(notifications.notices(self.app.db)["readings"], event)

        gap = await self.tick("2024-05-16T04:00", {("2024-04", False): 4})
        self.assertEqual(gap["missing_months"], ["2024-03"])
        self.assertIsNone(gap["data"]["year_to_date"])
        self.assertEqual(gap["next"], "2024-06-16T06:00:00+02:00")
        filled = await self.tick("2024-06-16T04:00", {
            ("2024-03", False): 1, ("2024-05", False): 0,
        })
        self.assertEqual(filled["missing_months"], [])
        self.assertEqual(filled["data"]["year_to_date"], 12)
        self.assertEqual(filled["sync_result"]["new"], ["2024-03", "2024-05"])

    async def test_outage_and_recovery_emit_one_event_each_across_restarts(self):
        await self.tick("2023-12-16T05:00", {("2023-11", False): 1})
        failed = await self.tick("2024-01-16T05:00", TimeoutError())
        self.assertEqual(failed["next"], "2024-01-16T06:15:00+01:00")
        self.assertIsNone(notifications.notices(self.app.db)["errors"])
        self.restart()
        again = await self.tick("2024-01-16T05:15", TimeoutError())
        self.assertEqual(again["next"], "2024-01-16T07:15:00+01:00")
        warning = notifications.notices(self.app.db)["errors"]
        self.assertIsNotNone(warning)
        self.restart()
        exhausted = await self.tick("2024-01-16T06:15", TimeoutError())
        self.assertEqual(exhausted["next_reason"], "check")
        self.assertEqual(exhausted["data"]["last_month_period"], "2023-11")
        self.assertEqual(notifications.notices(self.app.db), {"readings": None, "errors": warning})

        self.at("2024-02-01T10:00")
        self.restart()
        self.assertEqual(self.app.status()["next"], "2024-01-26T06:00:00+01:00")
        saved = await self.tick("2024-02-01T10:00", {("2023-12", False): 1, ("2024-01", False): 0})
        self.assertIsNone(saved["sync_error"])
        self.assertEqual(saved["data"]["last_month_period"], "2024-01")
        notice = notifications.notices(self.app.db)
        self.assertIsNone(notice["errors"])
        self.assertIsNotNone(notice["readings"])
        self.restart()
        await self.tick("2024-02-16T05:00", {("2024-01", False): 0})
        self.assertEqual(notifications.notices(self.app.db), notice)

    async def test_future_actual_cannot_displace_last_closed_month_or_forecast(self):
        await self.tick("2023-12-16T05:00", {("2023-11", False): 5, ("2024-01", True): 9})
        saved = await self.tick("2024-01-16T05:00", {
            ("2023-12", False): 4, ("2024-01", False): 33, ("2024-02", False): 100,
        })
        self.assertEqual(saved["sync_result"]["new"], ["2023-12"])
        self.assertEqual(saved["data"]["last_month_period"], "2023-12")
        self.assertEqual(saved["forecast_kwh"], {"2024-01": 9})
        self.at("2024-03-01T10:00")
        self.restart()
        self.assertEqual(self.app.payload()["last_month_period"], "2023-12")
        self.assertEqual(self.app.status()["missing_months"], ["2024-01", "2024-02"])

    async def test_spring_gap_runs_at_normalized_local_time(self):
        self.at("2027-03-01T10:00")
        self.app.db.put(
            settings=dict(DEFAULT, check=28, time="02:30"), since=self.clock.return_value.timestamp()
        )
        missed = await self.tick("2027-03-16T01:30", {("2027-01", False): 3})
        self.assertEqual(missed["next"], "2027-03-28T03:30:00+02:00")
        saved = await self.tick("2027-03-28T01:30", {("2027-02", False): 2})
        self.assertEqual(saved["next"], "2027-04-16T02:30:00+02:00")

    async def test_repeated_autumn_hour_cannot_repeat_check(self):
        self.at("2024-10-01T10:00")
        self.app.db.put(
            settings=dict(DEFAULT, check=27, time="02:30"), since=self.clock.return_value.timestamp()
        )
        missed = await self.tick("2024-10-16T00:30", {("2024-08", False): 3})
        self.assertEqual(missed["next"], "2024-10-27T02:30:00+02:00")
        await self.tick("2024-10-27T00:30", {("2024-08", False): 3})
        self.at("2024-10-27T01:30")
        self.restart()
        self.assertEqual(self.app.status()["next"], "2024-11-16T02:30:00+01:00")

    async def test_old_retry_stays_skipped_when_previous_target_is_present(self):
        # A manual import already supplied November. The regular job still runs.
        self.app.db.save({("2023-11", False): 0}, "2023-12-10", "manual")
        await self.tick("2023-12-16T05:00", TimeoutError())
        self.at("2024-01-02T10:00")
        self.restart()
        self.assertEqual(self.app.status()["next"], "2024-01-16T06:00:00+01:00")
        self.assertEqual(self.app.status()["next_reason"], "regular")
        self.assertNotIn("Wiederholung", self.app.status()["sync_error"])
        await self.tick("2024-01-16T05:00", {("2023-12", False): 0})
        self.restart()
        self.assertEqual(self.app.status()["next"], "2024-02-16T06:00:00+01:00")

    async def test_timezone_change_reopens_month_for_forecast_updates(self):
        self.at("2026-05-31T23:30")
        april = {("2026-04", False): 5}
        login = self.app.db.get("login")
        with patch("app.portal.fetch", return_value={**april, ("2026-05", False): 0}):
            await self.app.sync("manual", login)
        self.assertEqual(self.app.payload()["last_month"], 0)

        self.app.db.put(settings=dict(DEFAULT, zone="UTC"))
        for estimate in (12, 14):
            with patch("app.portal.fetch", return_value={**april, ("2026-05", True): estimate}):
                await self.app.sync("manual", login)
            status = self.app.status()
            self.assertEqual(status["data"]["monthly_kwh"], {"2026-04": 5})
            self.assertEqual(status["forecast_kwh"], {"2026-05": estimate})

        self.restart()
        self.assertEqual(self.app.status()["forecast_kwh"], {"2026-05": 14})
        self.app.db.put(settings=DEFAULT)
        berlin = self.app.status()
        self.assertEqual(berlin["data"]["monthly_kwh"], {"2026-04": 5, "2026-05": 0})
        self.assertEqual(berlin["forecast_kwh"], {})
