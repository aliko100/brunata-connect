"""Ingress users compare measured heating costs with actual payments."""

from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from aiohttp.test_utils import AioHTTPTestCase

from app.model import Store
from app.server import create

BASE = {"price_ct": "10", "base_eur": "2"}
NEXT = {"price_ct": "15", "base_eur": "1.50"}


class Billing(AioHTTPTestCase):
    async def get_application(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "db"
        self.db = Store(path)
        self.addCleanup(self.db.conn.close)
        self.now = datetime(2026, 6, 1, tzinfo=UTC)
        self.enterContext(patch("app.server.now", return_value=self.now))
        return create(path, "127.0.0.1", False)

    async def status(self):
        return await (await self.client.get("/api")).json()

    async def post(self, action, code=200, **values):
        token = (await self.status())["csrf"]
        response = await self.client.post(
            "/api", headers={"X-CSRF": token}, json={"action": action, **values}
        )
        self.assertEqual(response.status, code, await response.text())
        return await response.json() if code == 200 else await response.text()

    def save(self, data):
        self.db.save(data, self.now.isoformat(), "manual")

    async def test_old_base_tariff_and_changes_are_weighted_until_replaced(self):
        self.db.put(tariff=BASE)
        self.save({
            ("2026-01", False): 100, ("2026-02", False): 40,
            ("2026-03", False): 0, ("2026-04", False): 10,
        })
        await self.post("tariff_change", month="2026-04", tariff=BASE, expected=None)
        status = await self.post(
            "tariff_change", month="2026-02",
            tariff=dict(NEXT, base_eur="1,50"), expected=None,
        )
        self.assertEqual(status["tariff"], BASE)
        self.assertEqual(status["tariff_changes"], {"2026-02": NEXT, "2026-04": BASE})
        self.assertEqual(status["cost_month_eur"], "3.00")
        self.assertEqual(status["cost_ytd_eur"], "24.00")  # 12 + 7.50 + 1.50 + 3
        status = await self.post("tariff_change", month="2026-02", tariff=None, expected=NEXT)
        self.assertEqual(status["tariff_changes"], {"2026-04": BASE})
        self.assertEqual(status["cost_ytd_eur"], "23.00")

    async def test_previous_year_tariff_and_half_cent_rounding(self):
        self.save({("2026-01", False): 1, ("2026-02", False): 1})
        await self.post("tariff_change", month="2025-12", expected=None,
                        tariff={"price_ct": "0.5", "base_eur": "0"})
        status = await self.post("tariff_change", month="2026-02", expected=None,
                                 tariff={"price_ct": "0.5", "base_eur": "1"})
        self.assertEqual(status["cost_month_eur"], "1.01")
        self.assertEqual(status["cost_ytd_eur"], "1.01")

    async def test_forecast_does_not_close_gaps_or_extend_period(self):
        self.save({
            ("2026-01", True): 99, ("2026-02", False): 0,
            ("2026-03", True): 90, ("2026-06", False): 70,
        })
        await self.post("tariff_change", month="2026-02", tariff=NEXT, expected=None)
        status = await self.post("payment", month="2026-01", amount_eur="0", expected=None)
        self.assertEqual(status["billing"], {
            "start": "2026-01", "end": "2026-02",
            "missing_readings": ["2026-01"], "missing_tariffs": ["2026-01"],
            "missing_payments": ["2026-02"], "paid_eur": None, "balance_eur": None,
        })
        self.assertIsNone(status["cost_ytd_eur"])
        self.assertEqual(status["cost_month_eur"], "1.50")
        status = await self.post("payment", month="2026-02", amount_eur="3", expected=None)
        self.assertEqual(status["billing"]["paid_eur"], "3.00")
        self.assertIsNone(status["billing"]["balance_eur"])
        self.save({("2026-01", False): 0})
        status = await self.status()
        self.assertIsNone(status["cost_ytd_eur"])
        self.assertIsNone(status["billing"]["balance_eur"])
        status = await self.post("tariff", tariff=BASE, expected=None)
        self.assertEqual(status["billing"]["balance_eur"], "0.50")
        self.db.put(calendar_version=0)
        self.assertIsNone((await self.status())["billing"])

    async def test_paid_zero_credit_and_corrections_only_in_measurement_period(self):
        self.db.put(tariff=BASE)
        self.save({("2026-01", False): 0})
        for month in ("2025-12", "2026-02"):
            await self.post("payment", month=month, amount_eur="19", expected=None)
        for previous, value, paid, balance in (
            (None, "0", "0.00", "2.00"),
            ("0", "2,05", "2.05", "-0.05"),
            ("2.05", "2", "2.00", "0.00"),
            ("2", None, None, None),
        ):
            status = await self.post("payment", month="2026-01", amount_eur=value,
                                     expected=previous)
            self.assertEqual(status["billing"]["paid_eur"], paid)
            self.assertEqual(status["billing"]["balance_eur"], balance)
        self.assertEqual(status["payments"], {"2025-12": "19", "2026-02": "19"})

    async def test_conflicting_changes_are_rejected_and_retries_are_safe(self):
        for action, fields, key, initial, updated in (
            ("payment", {"month": "2026-01"}, "amount_eur", "1", "2"),
            ("tariff_change", {"month": "2026-01"}, "tariff", BASE, NEXT),
            ("tariff", {}, "tariff", BASE, NEXT),
        ):
            with self.subTest(action=action):
                for _ in range(2):
                    await self.post(action, **fields, **{key: initial}, expected=None)
                message = await self.post(action, 409, **fields, **{key: updated}, expected=None)
                self.assertIn("geändert", message)
                await self.post(action, **fields, **{key: updated}, expected=initial)
                await self.post(action, 409, **fields, **{key: None}, expected=initial)
                for _ in range(2):
                    await self.post(action, **fields, **{key: None}, expected=updated)
                await self.post(action, 409, **fields, **{key: initial}, expected=updated)

    async def test_invalid_payments_months_and_unconditional_updates_preserve_data(self):
        month = "2026-01"
        await self.post("payment", month=month, amount_eur="999999,99", expected=None)
        await self.post("tariff_change", month=month, tariff=BASE, expected=None)
        for bad in (None, 202601, "2026-00", "2026-13", "2026-1", "1999-12",
                    "0000-01", "2100-01", "2026-01-01", "2026-01\n", "２０２６-０１"):
            await self.post("payment", 400, month=bad, amount_eur="0", expected=None)
            await self.post("tariff_change", 400, month=bad, tariff=NEXT, expected=None)
        for bad in (True, 1, [], {}, "-1", "", "1,002", "1000000", "NaN", "1e2", " 1"):
            await self.post("payment", 400, month=month, amount_eur=bad, expected="999999.99")
        await self.post("tariff_change", 400, month=month, tariff={}, expected=BASE)
        await self.post("tariff_change", 400, month=month, tariff=None)
        await self.post("payment", 400, month=month, amount_eur=None)
        await self.post("payment", 400, month=month, expected="999999.99")
        status = await self.status()
        self.assertEqual(status["payments"], {month: "999999.99"})
        self.assertEqual(status["tariff_changes"], {month: BASE})

    async def test_local_data_survives_login_deletion_until_reset(self):
        for action, key, value in (("payment", "amount_eur", "1"), ("tariff_change", "tariff", BASE)):
            with self.subTest(action=action):
                body = dict(action=action, month="2026-01", expected=None, **{key: value})
                self.assertEqual((await self.client.post("/api", json=body)).status, 403)
                status = await self.post(**body)
                self.assertIsNone(status["billing"])
                self.assertTrue(status["can_reset"])
                await self.post("save", email="test@example.org", password="demo")
                kept = await self.post("delete")
                for name in ("payments", "tariff_changes"):
                    self.assertEqual(kept[name], status[name])
                reset = await self.post("reset")
                self.assertEqual(reset["payments"], {})
                self.assertEqual(reset["tariff_changes"], {})
                self.assertFalse(reset["can_reset"])

    async def test_only_final_total_is_rounded_even_just_below_a_half_cent(self):
        self.db.put(tariff={"price_ct": "1", "base_eur": "0"})
        self.save({("2026-01", False): "0.4999999999999999999999999999999"})
        status = await self.post("payment", month="2026-01", amount_eur="1", expected=None)
        self.assertEqual(status["cost_month_eur"], "0.00")
        self.assertEqual(status["cost_ytd_eur"], "0.00")
        self.assertEqual(status["billing"]["balance_eur"], "-1.00")
        self.save({("2026-01", False): "0.5"})
        status = await self.status()
        self.assertEqual(status["cost_ytd_eur"], "0.01")
        self.assertEqual(status["billing"]["balance_eur"], "-0.99")

    async def test_device_response_excludes_price_and_payment_details(self):
        self.db.put(device_token="synthetic", tariff=BASE)
        self.save({("2026-01", False): 12})
        await self.post("tariff_change", month="2026-01", tariff=NEXT, expected=None)
        await self.post("payment", month="2026-01", amount_eur="42.24", expected=None)
        response = await self.client.get(
            "/device/v1", headers={"Authorization": "Bearer synthetic"}
        )
        self.assertEqual(response.status, 200)
        self.assertEqual((await response.json())["last_month"], 12)
        for key in ("tariff", "tariff_changes", "price_ct", "base_eur", "payments"):
            self.assertNotIn(f'"{key}"', await response.text())

    async def test_account_change_requires_reset_for_each_kind_of_billing_data(self):
        old = {"email": "old@example.org", "password": "demo"}
        new = {"email": "new@example.org", "password": "demo"}
        for action, fields, key in (
            ("payment", {"month": "2026-01", "amount_eur": "42"}, "payments"),
            ("tariff_change", {"month": "2026-01", "tariff": NEXT}, "tariff_changes"),
            ("tariff", {"tariff": BASE}, "tariff"),
        ):
            await self.post("save", **old)
            saved = await self.post(action, expected=None, **fields)
            await self.post("delete")
            with self.subTest(action=action), patch("app.server.Connect.start"):
                for attempt in ("save", "setup", "test"):
                    message = await self.post(attempt, 409, **new)
                    self.assertIn("zurücksetzen", message)
                    self.assertEqual((await self.status())["email"], "")
                restored = await self.post("save", email="OLD@example.org", password="demo")
                self.assertEqual(restored[key], saved[key])
            await self.post("delete")
            await self.post("reset")
            switched = await self.post("save", **new)
            self.assertFalse(switched[key])

    async def test_first_login_typo_can_be_corrected_without_account_data(self):
        await self.post("save", email="typo@example.org", password="demo")
        corrected = await self.post("save", email="correct@example.org", password="demo")
        self.assertEqual(corrected["email"], "correct@example.org")
