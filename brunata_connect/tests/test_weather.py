"""Offline checks for the DWD boundary and the persistent station selection."""

import asyncio
import unittest
from contextlib import asynccontextmanager
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from app.model import Store

TODAY = date(2024, 3, 5)
HEADER = (
    "#Monatsgradtage VDI 3807; erstellt: DWD, 20240303\n"
    "#ID; geogr. Breite; geogr. Laenge;Station; Monat; Anzahl Tage;"
    " Monatsgradtage; Anzahl Heiztage; Mittelwert 2014-2023\n"
)
ZERO = "00123;52.0;10.0;  West;202402;29;  0.0;0;-999.9\n"
OTHER = "00456;51.0;10.0;  Ost;202402;29;324.5;24;401.1\n"
FEB = (HEADER + ZERO + OTHER).encode()
JAN = FEB.replace(b"202402;29", b"202401;31")
BASE = (
    "https://opendata.dwd.de/climate_environment/CDC/derived_germany/"
    "techn/monthly/heating_degreedays/hdd_3807/recent/gradtage_"
)


class WeatherTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        from app import weather

        self.weather = weather
        self.db = Store(":memory:")
        self.addCleanup(self.db.conn.close)
        self.db.save({("2024-02", False): 0}, "2024-03-05", "history")
        self.service = weather.Weather(self.db)
        self.addAsyncCleanup(self.service.stop)
        self.clock = self.enterContext(patch("app.weather.time", return_value=1709600000))
        self.urls = []
        self.answers = [FEB]
        self.enterContext(patch("aiohttp.ClientSession.get", self.request))

    @asynccontextmanager
    async def request(self, url, *, allow_redirects):
        self.assertFalse(allow_redirects)
        self.urls.append(url)
        result = self.answers.pop(0)
        if callable(result):
            result = await result()
        if isinstance(result, Exception):
            raise result
        content = asyncio.StreamReader()
        if isinstance(result, bytes):
            content.feed_data(result)
        content.feed_eof()
        yield SimpleNamespace(status=result if isinstance(result, int) else 200, content=content)

    async def finish(self):
        async with asyncio.timeout(1):
            while (self.service.status() or {}).get("status") == "pending":
                await asyncio.sleep(0)
        return self.service.status()

    async def choose(self, *answers):
        await self.service.stations(TODAY)
        self.answers.extend(answers)
        self.service.select("00123", TODAY)
        self.assertEqual(self.service.status()["status"], "pending")
        return await self.finish()

    async def test_no_requests_until_explicit_search_and_local_choice(self):
        self.service.refresh(TODAY, force=True)
        self.assertIsNone(self.service.status())
        with self.assertRaises(ValueError):
            self.service.select("00123", TODAY)
        self.assertEqual(self.urls, [])
        self.answers = [404, JAN]
        self.assertEqual(await self.service.stations(TODAY), [
            {"id": "00456", "name": "Ost"}, {"id": "00123", "name": "West"}
        ])
        for invalid in ("00000", 123, [], "../"):
            with self.assertRaises(ValueError):
                self.service.select(invalid, TODAY)
        self.assertIsNone(self.service.status())
        self.assertEqual(self.urls, [BASE + "202402.csv", BASE + "202401.csv"])

    async def test_only_closed_measured_months_in_five_year_window(self):
        self.db.save({
            ("2019-02", False): 1, ("2019-03", False): 2,
            ("2024-01", True): 3, ("2024-03", False): 4,
        }, "2024-03-05", "history")
        status = await self.choose(FEB, 404)
        self.assertEqual(status["monthly_degree_days"], {"2024-02": 0.0})
        self.assertEqual(status["status"], "partial")
        self.assertEqual(status["station_name"], "West")
        self.assertEqual(self.urls[1:], [BASE + "202402.csv", BASE + "201903.csv"])

    async def test_missing_or_invalid_station_is_not_zero(self):
        await self.service.stations(TODAY)
        for data in (
            HEADER + OTHER, HEADER + ZERO * 2, HEADER + ZERO.replace(";29;", ";28;"),
            HEADER + ZERO.replace("202402", "202403"), HEADER + ZERO.replace("0.0;0;", "NaN;0;"),
            HEADER + ZERO.replace("0.0;0;", "-999.9;0;"), HEADER.replace("Monatsgradtage", "Wert") + ZERO,
        ):
            with self.subTest(data=data):
                self.answers.append(data.encode())
                self.service.select("00123", TODAY)
                self.service.refresh(TODAY, force=True)
                result = await self.finish()
                self.assertEqual(result["status"], "unavailable")
                self.assertEqual(result["monthly_degree_days"], {})
                self.assertIsNone(result["updated_at"])

    async def test_search_rejects_bad_http_and_oversize(self):
        for bad in (301, 500, TimeoutError(), b"html", FEB + b" " * 131072):
            self.answers = [bad]
            with self.assertRaises(self.weather.WeatherUnavailable):
                await self.service.stations(TODAY)

    async def test_failure_retains_cache_and_backoff_across_restart(self):
        good = await self.choose(FEB)
        self.assertEqual(good["status"], "ok")
        self.assertTrue(good["updated_at"])
        self.clock.return_value += 29 * 86400
        self.service.refresh(TODAY)
        self.assertEqual(await self.finish(), good)
        self.clock.return_value += 86400
        self.answers = [TimeoutError()]
        self.service.refresh(TODAY)
        self.service.refresh(TODAY, force=True)
        bad = await self.finish()
        self.assertEqual(bad, {**good, "status": "partial"})
        await self.service.stop()
        self.service = self.weather.Weather(self.db)
        self.addAsyncCleanup(self.service.stop)
        self.clock.return_value += 23 * 3600
        self.service.refresh(TODAY)
        self.assertEqual(await self.finish(), bad)
        self.assertEqual(len(self.urls), 3)
        self.clock.return_value += 3600
        self.answers = [FEB]
        self.service.refresh(TODAY)
        self.assertEqual((await self.finish())["status"], "ok")
        self.assertEqual(len(self.urls), 4)

    async def test_abort_transport_error_before_older_months(self):
        self.db.save({("2024-01", False): 1}, "2024-03-05", "history")
        self.assertEqual((await self.choose(503))["status"], "unavailable")
        self.service.refresh(TODAY)
        await self.finish()
        self.assertEqual(len(self.urls), 2)
        self.answers = [FEB, JAN]
        self.service.refresh(TODAY, force=True)
        self.assertEqual((await self.finish())["status"], "ok")

    async def test_late_answer_after_station_change_or_disable(self):
        started = asyncio.Event()

        async def late():
            started.set()
            try:
                await asyncio.Future()
            except asyncio.CancelledError:
                return FEB

        await self.service.stations(TODAY)
        self.answers = [late, FEB, late]
        self.service.select("00123", TODAY)
        await asyncio.wait_for(started.wait(), 1)
        self.service.select("00456", TODAY)
        result = await self.finish()
        self.assertEqual(result["station_id"], "00456")
        self.assertEqual(result["monthly_degree_days"], {"2024-02": 324.5})
        started.clear()
        self.service.refresh(TODAY, force=True)
        await asyncio.wait_for(started.wait(), 1)
        self.service.select(None, TODAY)
        await self.service.stop()
        self.assertIsNone(self.weather.Weather(self.db).status())
        with self.assertRaises(ValueError):
            self.service.select("00123", TODAY)

    async def test_unrecognized_response_stops_backfill(self):
        self.db.save({("2024-01", False): 1}, "2024-03-05", "history")
        status = await self.choose(b"<html>maintenance</html>", JAN)
        self.assertEqual(status["status"], "unavailable")
        self.assertEqual(len(self.urls), 2)

    async def test_late_catalog_does_not_restore_choices_after_reset(self):
        started = asyncio.Event()

        async def late():
            started.set()
            try:
                await asyncio.Future()
            except asyncio.CancelledError:
                return FEB

        self.answers = [late]
        search = asyncio.create_task(self.service.stations(TODAY))
        await asyncio.wait_for(started.wait(), 1)
        await self.service.stop()
        with self.assertRaises(self.weather.WeatherUnavailable):
            await search
        with self.assertRaises(ValueError):
            self.service.select("00123", TODAY)

    async def test_missing_month_retries_without_refreshing_fresh_month(self):
        self.db.save({("2024-01", False): 1}, "2024-03-05", "history")
        status = await self.choose(404, JAN)
        self.assertEqual(status["monthly_degree_days"], {"2024-01": 0.0})
        self.clock.return_value += 86400
        self.answers = [FEB]
        self.service.refresh(TODAY)
        self.assertEqual((await self.finish())["status"], "ok")
        self.assertEqual(self.urls[3:], [BASE + "202402.csv"])

    async def test_repair_blocks_and_2018_limits_requests(self):
        self.db.save({("2017-12", False): 1, ("2018-01", False): 0}, "2018-02-05", "history")
        await self.service.stations(TODAY)
        self.db.put(calendar_version=0)
        self.service.select("00123", date(2018, 2, 5))
        await self.finish()
        self.assertEqual(len(self.urls), 1)
        self.db.put(calendar_version=1)
        self.answers = [JAN.replace(b"202401", b"201801")]
        self.service.refresh(date(2018, 2, 5))
        self.assertEqual((await self.finish())["monthly_degree_days"], {"2018-01": 0.0})
        self.assertEqual(self.urls[1:], [BASE + "201801.csv"])

    async def test_review_refresh_during_stop_cannot_resurrect_reset_store(self):
        started = asyncio.Event()
        cancelling = asyncio.Event()
        finish_cancel = asyncio.Event()
        after_reset = asyncio.Event()

        async def delayed_cancel():
            started.set()
            try:
                await asyncio.Future()
            except asyncio.CancelledError:
                cancelling.set()
                await finish_cancel.wait()
                return FEB

        async def delayed_response():
            await after_reset.wait()
            return FEB

        await self.service.stations(TODAY)
        self.answers = [delayed_cancel, delayed_response]
        self.service.select("00123", TODAY)
        await asyncio.wait_for(started.wait(), 1)
        stopping = asyncio.create_task(self.service.stop())
        await asyncio.wait_for(cancelling.wait(), 1)
        self.service.refresh(TODAY, force=True)
        finish_cancel.set()
        await asyncio.wait_for(stopping, 1)
        with self.db.conn:
            self.db.conn.execute("DELETE FROM meta")
        after_reset.set()
        await asyncio.sleep(0)
        self.assertIsNone(self.service.status())
        self.assertEqual(len(self.urls), 2)

    async def test_review_dwd_timeout_is_not_rounded_up(self):
        async with self.weather._session() as session:
            self.assertEqual(session.timeout.total, 8)
            self.assertGreater(session.timeout.ceil_threshold, 8)

    async def test_review_malformed_header_preserves_previous_cache(self):
        original = await self.choose(FEB)
        changed = FEB.replace(b"  0.0;0;", b"100.0;9;")
        for bad in (
            changed.replace(b"#ID;", b"#ID_alt;"),
            changed.replace(b"; Mittelwert 2014-2023", b""),
        ):
            with self.subTest(header=bad.splitlines()[1]):
                self.answers = [bad]
                self.service.refresh(TODAY, force=True)
                self.assertEqual(await self.finish(), {**original, "status": "partial"})
