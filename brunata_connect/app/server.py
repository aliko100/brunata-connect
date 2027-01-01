import asyncio
import hashlib
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from aiohttp import web

from . import notifications, portal
from .diagnostics import log, run_id
from .discovery import Discovery
from .export import monthly_csv
from .model import DEFAULT, Store, previous, schedule, scheduled_retry, settings
from .tariff import BillingConflict, billing_status, update_billing
from .weather import Weather, WeatherUnavailable

STATIC = Path(__file__).parent / "static"
RETRY_MINUTES = (15, 60)
REENTER_PASSWORD = "Gib dein Passwort erneut ein und speichere den Zugang."


def now():
    return datetime.now(UTC)


def next_retry(key, count):
    if not key or count >= len(RETRY_MINUTES):
        return None
    return {
        "key": key,
        "count": count + 1,
        "at": now().timestamp() + 60 * RETRY_MINUTES[count],
    }


class Connect:
    def __init__(self, path):
        self.db = Store(path)
        self.weather = Weather(self.db)
        self.discovery = Discovery(self.db)
        self.last_device_read = 0
        self.token = secrets.token_urlsafe(32)
        self.busy = False
        self.message = (
            "Monatskorrektur ausstehend. Bitte Verlauf importieren."
            if self.db.needs_repair
            else ""
        )
        self.job = None
        self.recover_login()

    def mark_login_pending(self, pending):
        self.db.put(login_pending=pending)

    def block_login(self):
        self.db.put(
            login_pending=False, blocked=True, retry=None, sync_error=self.message,
            **notifications.failure(self.db, blocked=True),
        )

    def recover_login(self):
        # A previous process may have stopped while waiting for the login response.
        if self.db.get("login_pending"):
            self.message = "Anmeldung unterbrochen. Bitte Zugang prüfen und erneut speichern."
            self.block_login()
            self.log(self.message)

    def start_discovery(self):
        # Discovery is independent of the already committed portal import.
        try:
            self.discovery.start()
        except Exception as exc:
            self.discovery.state = "error"
            log.warning("Geräteerkennung nicht gestartet. Typ=%s", type(exc).__name__)

    def device_state(self):
        if self.last_device_read and time.monotonic() - self.last_device_read < 180:
            return "connected"
        return self.discovery.state

    async def device_data(self, r):
        # Only this read-only route is reachable outside Ingress, on the internal
        # Supervisor network. The pairing secret is independent of the portal login.
        key = self.db.get("device_token")
        auth = r.headers.get("Authorization", "")
        if not key or not secrets.compare_digest(auth.encode(), ("Bearer " + key).encode()):
            raise web.HTTPUnauthorized
        payload = self.payload() or {}
        keys = (
            "year_to_date", "year", "last_month", "last_month_period", "through",
            "forecast_year", "prior_year_same_period", "change_percent", "sync_at",
        )
        data = {k: payload.get(k) for k in keys}
        if r.query.get("notices") == "1":
            data["notices"] = notifications.notices(self.db)
        if r.query.get("view") == "dashboard":
            data["dashboard"] = self.dashboard(payload)
        response = web.json_response(data)
        # A Supervisor announcement alone does not mean the user chose sensors.
        self.last_device_read = time.monotonic()
        if self.db.get("setup_pending") and self.db.get("sync_date"):
            self.db.put(setup_pending=False)
        return response

    def dashboard(self, payload):
        """Read-only card projection. Never send the full Ingress status."""
        readings = payload.get("monthly_kwh", {})
        estimates = {} if self.db.needs_repair else self.db.months(True)
        financials = billing_status(self.db, payload)
        totals = financials["billing"]
        summary = None
        if totals and any(financials[k] for k in ("tariff", "tariff_changes", "payments")):
            # Expose only period totals and counts. Keep individual payments in Ingress.
            summary = {
                "start": totals["start"],
                "end": totals["end"],
                "paid_eur": totals["paid_eur"],
                "balance_eur": totals["balance_eur"],
                "reading_gaps": len(totals["missing_readings"]),
                "price_gaps": len(totals["missing_tariffs"]),
                "payment_gaps": len(totals["missing_payments"]),
            }
        state = "ok"
        if self.busy:
            state = "busy"
        elif self.db.get("blocked"):
            state = "login"
        elif self.db.needs_repair:
            state = "repair"
        elif self.db.get("sync_error"):
            state = "error"
        elif not self.db.get("login"):
            state = "setup"
        weather = self.weather.status() if readings else None
        climate = None
        if weather:
            climate = {k: weather[k] for k in ("source", "method", "status", "updated_at")}
            climate["monthly_degree_days"] = {
                m: value for m, value in weather["monthly_degree_days"].items() if m in readings
            }
        return {
            "target": previous(self.today()),
            "monthly_kwh": readings,
            "weather": climate,
            "forecast_kwh": {m: float(v) for m, v in estimates.items() if m not in readings},
            "cost_month_eur": financials["cost_month_eur"],
            "cost_ytd_eur": financials["cost_ytd_eur"],
            "billing": summary,
            "sync_state": state,
        }

    def log(self, msg):
        entries = self.db.errors()
        if not entries or entries[0][1] != msg:
            self.db.error(now().isoformat(), msg)
            log.error("%s", msg)

    def today(self):
        return (
            now().astimezone(ZoneInfo(self.db.get("settings", DEFAULT)["zone"])).date()
        )

    def payload(self):
        return self.db.payload(self.today())

    def setup_stage(self, login, can_reset):
        if not login and not can_reset:
            return "login"
        if not self.db.get("setup_pending"):
            return "done"
        if self.db.get("sync_date"):
            # A later login failure belongs in settings, even if step 2 was left open.
            return "done" if self.db.get("blocked") else "sensors"
        if not login or self.db.get("blocked"):
            return "login"
        return "import"

    def status(self):
        db = self.db
        due = schedule(db, now())
        today = self.today()
        data = db.payload(today)
        repair = db.needs_repair
        visible = data["monthly_kwh"] if data else {}
        sync_error = db.get("sync_error")
        if sync_error and due and not self.busy and scheduled_retry(db, due):
            sync_error += " Wiederholung geplant."
        estimates = {} if repair else db.months(True)
        billing = billing_status(db, data)
        login = db.get("login")
        errors = db.errors()
        can_reset = not login and bool(
            repair or errors or billing["tariff"] or billing["tariff_changes"]
            or billing["payments"] or db.get("device_token")
            or db.get("settings") or db.get("identity") or sync_error
            or db.get("notifications") or db.get("weather")
            or db.conn.execute("SELECT 1 FROM readings LIMIT 1").fetchone()
        )
        device_state = self.device_state()
        next_reason = None
        if due:
            next_reason = "retry" if scheduled_retry(db, due) else due[1].rsplit("-", 1)[-1]
        return {
            "csrf": self.token,
            "email": (login or {}).get("email", ""),
            "can_reset": can_reset,
            "setup": self.setup_stage(login, can_reset),
            "device_state": device_state,
            "device_connected": device_state == "connected",
            "busy": self.busy,
            "message": self.message,
            "blocked": db.get("blocked", False),
            "settings": db.get("settings", DEFAULT),
            "notifications": notifications.preferences(db),
            "weather": self.weather.status(),
            "next": due[0].isoformat() if due else None,
            "next_reason": next_reason,
            "missing_months": db.missing_months(today),
            "sync_result": db.get("sync_result"),
            "errors": errors,
            "last": db.get("sync_date"),
            "data": data,
            "target": previous(today),
            "forecast_kwh": {m: float(v) for m, v in estimates.items() if m not in visible},
            "needs_repair": repair,
            "sync_error": sync_error,
            **billing,
        }

    def start(self, mode, login, key=None, count=0):
        if self.busy:
            raise web.HTTPConflict
        if mode != "test" and self.db.get("blocked"):
            raise web.HTTPConflict(text=REENTER_PASSWORD)
        if mode != "test" and self.db.get("setup_pending") and not self.db.get("sync_date"):
            # A scheduled retry of the first import must also fetch older years.
            mode = "history"
        if self.db.needs_repair and mode != "test":
            mode = "history"
            self.db.put(repair_started=True)
            log.info("Monatskorrektur: vollständiger Neuimport.")
        self.message = "Portal wird gelesen …"
        if mode != "test":
            # Reserve the next attempt before I/O, even if the process exits mid-read.
            changes = {"last_attempt": now().timestamp(), "retry": next_retry(key, count)}
            if key:
                changes[key] = True
            self.db.put(**changes)
        self.busy = True
        self.job = asyncio.create_task(self.sync(mode, login, key, count))

    def sync_failure(self, mode):
        if mode != "test" and not self.db.get("login_pending"):
            self.db.put(
                sync_error=self.message,
                **notifications.failure(self.db, blocked=self.db.get("blocked")),
            )
        self.log(self.message)

    async def sync(self, mode, login, key=None, count=0):
        token = run_id.set(secrets.token_hex(3))
        started = time.monotonic()
        log.info("Abruf gestartet. Modus=%s Versuch=%d", mode, count + 1)
        try:
            # A test can use either a draft or the credentials used by automation.
            saved = self.db.get("login") or {}
            same_login = (
                saved.get("email", "").casefold() == login["email"].casefold()
                and saved.get("password") == login["password"]
            )
            years = set()
            if mode in ("manual", "auto"):
                years = {int(m[:4]) for m in self.db.missing_months(self.today())}
            async with asyncio.timeout(300):
                rows = await portal.fetch(
                    login, mode, years=years,
                    mark_pending=self.mark_login_pending if mode != "test" or same_login else None,
                )
            source = getattr(rows, "source", "Portal")
            log.info(
                "Lesen erfolgreich. Quelle=%s Ist-Monate=%d Prognosen=%d",
                source,
                sum(not flag for _, flag in rows),
                sum(flag for _, flag in rows),
            )
            if mode == "test":
                log.info(
                    "Verbindungstest abgeschlossen, keine Speicherung."
                )
                self.message = f"Anmeldung erfolgreich. Datenzugriff über {source}."
                return
            target = previous(self.today())
            if not any(not f and m <= target and value is not None
                       for (m, f), value in rows.items()):
                raise portal.FormatError("actual")
            data = {(m, f): v for (m, f), v in rows.items() if f or m <= target}
            repair = self.db.needs_repair
            if repair and not self.db.covers_history(data):
                raise portal.FormatError("repair")
            first_import = not self.db.get("sync_date")
            result = self.db.save(
                data,
                now()
                .astimezone(ZoneInfo(self.db.get("settings", DEFAULT)["zone"]))
                .isoformat(),
                mode,
                closed_through=target,
            )
            log.info(
                "SQLite aktualisiert. Vormonat vorhanden=%s. Neu=%d. Korrigiert=%d.",
                target in self.db.months(False), len(result["new"]), len(result["corrected"]),
            )
            if repair:
                log.info("Monatskorrektur abgeschlossen. Altbestand separat gesichert.")
            if first_import or repair or self.discovery.state == "error":
                self.start_discovery()
            self.message = f"Import über {source} abgeschlossen."
            if not (result["new"] or result["corrected"]):
                self.message = "Abruf erfolgreich. Keine neuen Messwerte."
            if target not in self.db.months(False):
                self.message += " Der Vormonat fehlt noch."
        except portal.AuthError:
            self.message = "Anmeldung fehlgeschlagen. Zugangsdaten oder zusätzliche Bestätigung im Portal prüfen."
            if same_login:
                self.block_login()
            self.log(self.message)
        except portal.FormatError as error:
            if mode != "test":
                self.db.put(login_pending=False, retry=None)
            elif same_login and error.reason == "overview":
                # The profile was verified, but the heating link is missing.
                self.mark_login_pending(False)
            self.message = str(error)
            self.sync_failure(mode)
        except Exception as exc:
            log.error("Technischer Fehler. Typ=%s", type(exc).__name__)
            self.message = "Technischer Abruffehler. Portal und Netzwerk prüfen."
            retry = next_retry(key, count)
            if retry and not self.db.get("login_pending"):
                self.db.put(retry=retry)
                log.info("Wiederholung in %d Minuten.", RETRY_MINUTES[count])
            self.sync_failure(mode)
        finally:
            self.recover_login()
            self.busy = False
            log.info(
                "Abruf beendet nach %.1f s. %s",
                time.monotonic() - started,
                self.message,
            )
            run_id.reset(token)

    def repair_on_start(self):
        if (
            self.db.needs_repair
            and not self.db.get("repair_started")
            and self.db.get("login")
            and not self.db.get("blocked")
            and self.db.get("settings", DEFAULT)["enabled"]
        ):
            self.start("history", self.db.get("login"))

    def check_schedule(self, previous_due):
        due = schedule(self.db, now())
        if due != previous_due:
            log.info(
                "Zeitplan. Nächster Abruf=%s",
                due[0].isoformat() if due else "inaktiv",
            )
        if due and due[0] <= now():
            retry = scheduled_retry(self.db, due) or {}
            self.start(
                "auto", self.db.get("login"), due[1], retry.get("count", 0)
            )
        return due

    async def timer(self):
        startup = True
        previous_due = False
        while True:
            if not self.busy:
                try:
                    if startup:
                        self.repair_on_start()
                        startup = False
                    if not self.busy:
                        previous_due = self.check_schedule(previous_due)
                except Exception as exc:
                    log.error("Zeitplan konnte nicht geprüft werden. Typ=%s", type(exc).__name__)
                # Weather also runs when portal automation is off.
                try:
                    self.weather.refresh(self.today())
                except Exception as exc:
                    log.warning("Wetteraktualisierung nicht gestartet. Typ=%s", type(exc).__name__)
            await asyncio.sleep(15)

    async def reset(self):
        self.busy = True
        try:
            await self.weather.stop()
            message_id = self.db.get("discovery_uuid")
            await self.discovery.stop()
            with self.db.conn:
                self.db.conn.execute("DELETE FROM readings")
                self.db.conn.execute("DROP TABLE IF EXISTS readings_before_013")
                self.db.conn.execute("DELETE FROM meta")
                self.db.conn.execute("DELETE FROM errors")
                self.db.put(calendar_version=1)
            self.last_device_read = 0
            await self.discovery.withdraw(message_id)
            self.message = "Lokale Daten zurückgesetzt."
        finally:
            self.busy = False

    async def read_request(self, r):
        if r.content_type != "application/json" or not secrets.compare_digest(
            r.headers.get("X-CSRF", "").encode(), self.token.encode()
        ):
            raise web.HTTPForbidden
        try:
            body = await r.json()
        except ValueError:
            raise web.HTTPBadRequest(text="Anfrage konnte nicht gelesen werden.") from None
        if not isinstance(body, dict):
            raise web.HTTPBadRequest(text="Ungültige Anfrage.")
        return body

    async def export_csv(self, r):
        body = await self.read_request(r)
        if self.db.needs_repair or self.busy:
            raise web.HTTPConflict(text="Warte, bis der Import abgeschlossen ist.")
        try:
            contents = monthly_csv(self.db, self.today(), body)
        except ValueError as exc:
            raise web.HTTPBadRequest(text=str(exc)) from None
        filename = f'brunata-{body["start"]}-{body["end"]}.csv'
        return web.Response(
            body=contents, content_type="text/csv", charset="utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    async def stations(self, r):
        body = await self.read_request(r)
        if body:
            raise web.HTTPBadRequest(text="Die Stationssuche benötigt keine Standortangaben.")
        if self.busy:
            raise web.HTTPConflict(text="Ein Abruf läuft bereits.")
        try:
            stations = await self.weather.stations(self.today())
        except WeatherUnavailable:
            raise web.HTTPServiceUnavailable(
                text="Die DWD-Stationen sind derzeit nicht verfügbar. Versuche es später erneut."
            ) from None
        return web.json_response({"stations": stations})

    async def api(self, r):
        if r.method == "GET":
            return web.json_response(self.status())
        body = await self.read_request(r)
        try:
            # A second request or the timer can start while the body is arriving.
            if self.busy:
                raise web.HTTPConflict(text="Ein Abruf läuft bereits.")
            action = body["action"]
            login = self.db.get("login")
            if action == "discover":
                if not self.db.get("sync_date"):
                    raise ValueError
                self.start_discovery()
            elif action == "finish_setup":
                if not self.db.get("sync_date"):
                    raise ValueError
                self.db.put(setup_pending=False)
            elif action in ("setup", "save", "test"):
                if action == "setup" and self.db.get("sync_date"):
                    raise web.HTTPConflict(text="Der erste Import ist bereits abgeschlossen.")
                email = body["email"].strip()
                pw = body["password"]
                if not pw and self.db.get("blocked"):
                    raise web.HTTPConflict(text=REENTER_PASSWORD)
                if not pw and login and email == login["email"]:
                    pw = login["password"]
                if not email or not isinstance(pw, str) or not pw:
                    raise ValueError
                identity = hashlib.sha256(email.casefold().encode()).hexdigest()
                if self.db.get("identity", identity) != identity and (
                    self.db.months(False) or self.db.get("tariff")
                    or self.db.get("tariff_changes") or self.db.get("payments")
                ):
                    raise web.HTTPConflict(
                        text="Anderes Konto erkannt. Vor dem Wechsel die lokalen Daten "
                        "zurücksetzen, damit Messwerte, Tarife und Abschläge getrennt bleiben."
                    )
                login = {"email": email, "password": pw}
                if action in ("setup", "save"):
                    self.db.put(
                        login=login,
                        identity=identity,
                        since=now().timestamp(),
                        blocked=False,
                        retry=None,
                        setup_pending=action == "setup",
                    )
                    if action == "setup":
                        self.start("history", login)
                    else:
                        self.message = "Zugangsdaten gespeichert."
                else:
                    self.start("test", login)
            elif action == "delete":
                self.db.put(
                    login=None, retry=None, blocked=False, setup_pending=False,
                    notice_readings=None, notice_errors=None, notice_failures=0,
                )
                self.message = "Zugangsdaten gelöscht. Verlauf bleibt erhalten."
            elif action == "reset" and not login:
                await self.reset()
            elif action in ("tariff", "tariff_change", "payment"):
                try:
                    self.message = update_billing(self.db, body)
                except BillingConflict:
                    raise web.HTTPConflict(
                        text="Eintrag wurde inzwischen geändert. Bitte aktuellen Stand prüfen."
                    ) from None
                except ValueError as exc:
                    raise web.HTTPBadRequest(text=str(exc)) from None
            elif action == "notifications":
                notifications.configure(self.db, body["notifications"])
                self.message = "Benachrichtigungen gespeichert."
            elif action == "weather":
                try:
                    self.weather.select(body["station_id"], self.today())
                except (KeyError, ValueError):
                    raise web.HTTPBadRequest(
                        text="Lade die Stationsliste erneut und wähle eine Station."
                    ) from None
                self.message = (
                    "Wetterstation gespeichert." if body["station_id"] else "Wetterbereinigung ausgeschaltet."
                )
            elif action == "weather_refresh":
                if not self.db.get("weather"):
                    raise web.HTTPBadRequest(text="Wähle zuerst eine Wetterstation.")
                self.weather.refresh(self.today(), force=True)
                self.message = "Aktualisierung der Wetterdaten angefordert."
            elif action == "schedule":
                self.db.put(
                    settings=settings(body["settings"]),
                    retry=None,
                    since=now().timestamp(),
                )
                self.message = "Zeitplan gespeichert."
            elif action in ("manual", "history") and login:
                self.start(action, login)
            else:
                raise ValueError
        except (ValueError, TypeError, KeyError, AttributeError):
            raise web.HTTPBadRequest(
                text="Eingaben, Zeitzone und Zugangsdaten prüfen."
            ) from None
        if action in ("setup", "save", "delete", "reset", "schedule"):
            log.info("Einstellung geändert. Aktion=%s", action)
        return web.json_response(self.status())


def create(path, ingress="172.30.32.2", background=True):
    service = Connect(path)

    @web.middleware
    async def guard(r, handler):
        if r.remote != ingress and r.path != "/device/v1":
            raise web.HTTPForbidden
        response = await handler(r)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'",
            }
        )
        return response

    async def static(r):
        return web.FileResponse(STATIC / r.match_info.get("asset", "index.html"))

    timer_task = None

    async def health(r):
        if timer_task is not None and timer_task.done():
            return web.Response(status=503, text="Zeitplan beendet")
        # A failed write can leave a completed job awaiting login recovery.
        # Keep the durable marker intact until startup can safely block retries.
        if service.job is not None and service.job.done() and service.db.get("login_pending"):
            return web.Response(status=503, text="Anmeldestatus nicht gespeichert")
        service.db.get("settings")
        return web.Response(text="ok")

    async def lifecycle(app):
        nonlocal timer_task
        if background:
            timer_task = asyncio.create_task(service.timer())
        # Also resume after a crash between committing the first import and
        # sending discovery, or an upgrade with a completed 0.3.0 import.
        if background and (
            service.db.get("device_token")
            or (service.db.get("sync_date") and not service.db.needs_repair)
        ):
            service.start_discovery()
        yield
        # Stop producers first so no new import or discovery can race shutdown.
        tasks = [task for task in (timer_task, service.job) if task is not None]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await service.discovery.stop()
        await service.weather.stop()
        service.db.conn.close()
        log.info("App beendet.")

    app = web.Application(middlewares=[guard], client_max_size=8192)
    app.cleanup_ctx.append(lifecycle)
    app.add_routes(
        [
            web.get("/device/v1", service.device_data, allow_head=False),
            web.get("/", static),
            web.get(r"/{asset:app\.js|style\.css|chart\.js|chart\.css|extras\.js|analysis\.js|weather\.js}", static),
            web.post("/export.csv", service.export_csv),
            web.post("/weather/stations", service.stations),
            web.get("/api", service.api),
            web.post("/api", service.api),
            web.get("/health", health),
        ]
    )
    return app
