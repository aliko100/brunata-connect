import asyncio
import hashlib
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from aiohttp import web

from . import portal
from .broker import Broker
from .diagnostics import log, run_id
from .model import DEFAULT, Store, previous, schedule, settings
from .tariff import costs, parse_tariff

STATIC = Path(__file__).parent / "static"


def now():
    return datetime.now(UTC)


class Connect:
    def __init__(self, path):
        self.db = Store(path)
        # Existing publishers keep their two discovery entities. New installs are local.
        if self.db.get("output") is None:
            self.db.put(output="mqtt" if self.db.get("sync_date") else "local")
        self.broker = Broker()
        self.last_device_read = 0
        self.token = secrets.token_urlsafe(32)
        self.busy = False
        self.message = (
            "Monatskorrektur ausstehend. Bitte Verlauf importieren."
            if self.db.needs_repair
            else ""
        )
        self.job = None

    @property
    def output(self):
        return self.db.get("output", "local")

    async def device_data(self,r):
        # Only this read-only route is reachable outside Ingress, on the internal
        # Supervisor network. The pairing secret is independent of the portal login.
        digest=self.db.get("device_digest")
        auth=r.headers.get("Authorization","")
        if (self.output!="device" or not digest or not auth.startswith("Bearer ")
                or not secrets.compare_digest(digest,hashlib.sha256(auth[7:].encode()).hexdigest())):
            raise web.HTTPUnauthorized
        self.last_device_read=time.monotonic()
        payload=self.payload() or {}
        keys=("year_to_date","year","last_month","last_month_period","through",
              "forecast_year","prior_year_same_period","change_percent","sync_at")
        return web.json_response({k:payload.get(k) for k in keys})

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

    def status(self):
        db = self.db
        due = schedule(db, now())
        today = self.today()
        data = db.payload(today)
        repair = db.needs_repair
        visible = data["monthly_kwh"] if data else {}
        sync_error = db.get("sync_error")
        if sync_error and due and not self.busy and db.get("retry"):
            sync_error += " Wiederholung geplant."
        estimates = {} if repair else db.months(True)
        tariff = db.get("tariff")
        month, ytd = costs(
            tariff, db.months(False) if tariff and data else {},
            data["last_month_period"] if data else None,
        )
        login = db.get("login")
        errors = db.errors()
        can_reset = not login and bool(
            repair or errors or tariff or self.output != "local" or db.get("device_digest")
            or db.get("settings") or db.get("identity") or sync_error
            or db.conn.execute("SELECT 1 FROM readings LIMIT 1").fetchone()
        )
        return {
            "csrf": self.token,
            "email": (login or {}).get("email", ""),
            "can_reset": can_reset,
            "output": self.output,
            "paired":bool(db.get("device_digest")),
            "device_connected": bool(self.last_device_read and time.monotonic()-self.last_device_read<180),
            "mqtt": self.broker.online,
            "published": bool(self.broker.sent and self.broker.sent == data),
            "busy": self.busy,
            "message": self.message,
            "blocked": db.get("blocked", False),
            "settings": db.get("settings", DEFAULT),
            "next": due[0].isoformat() if due else None,
            "errors": errors,
            "last": db.get("sync_date"),
            "data": data,
            "target": previous(today),
            "forecast_kwh": {m: float(v) for m, v in estimates.items() if m not in visible},
            "needs_repair": repair,
            "sync_error": sync_error,
            "tariff": tariff,
            "cost_month_eur": month,
            "cost_ytd_eur": ytd,
        }

    def start(self, mode, login, key=None, count=0):
        if self.busy:
            raise web.HTTPConflict
        if self.db.needs_repair and mode != "test":
            mode = "history"
            self.db.put(repair_started=True)
            log.info("Monatskorrektur: vollständiger Neuimport vor Veröffentlichung.")
        self.message = "Portal wird gelesen …"
        if mode != "test":
            changes = {"last_attempt": now().timestamp(), "retry": None}
            if key:
                changes[key] = True
                # Recover an interrupted scheduled import once, within the same retry budget.
                if count < 2:
                    changes["retry"] = {
                        "key": key,
                        "count": count + 1,
                        "at": now().timestamp() + 900,
                    }
            self.db.put(**changes)
        self.busy = True
        self.job = asyncio.create_task(self.sync(mode, login, key, count))

    def sync_failure(self, mode):
        if mode != "test":
            self.db.put(sync_error=self.message)
        self.log(self.message)

    async def sync(self, mode, login, key=None, count=0):
        token = run_id.set(secrets.token_hex(3))
        started = time.monotonic()
        log.info("Abruf gestartet. Modus=%s Versuch=%d", mode, count + 1)
        try:
            async with asyncio.timeout(300):
                rows = await portal.fetch(login, mode)
            source = getattr(rows, "source", "Portal")
            log.info(
                "Lesen erfolgreich. Quelle=%s Ist-Monate=%d Prognosen=%d",
                source,
                sum(not flag for _, flag in rows),
                sum(flag for _, flag in rows),
            )
            if mode == "test":
                log.info(
                    "Verbindungstest abgeschlossen, keine Speicherung oder Veröffentlichung."
                )
                self.message = f"Anmeldung erfolgreich. Datenzugriff über {source}."
                return
            target = previous(self.today())
            if not any(not f and m <= target for m, f in rows):
                raise portal.FormatError("actual")
            data = {(m, f): v for (m, f), v in rows.items() if f or m <= target}
            repair = self.db.needs_repair
            if repair and not self.db.covers_history(data):
                raise portal.FormatError("repair")
            self.db.save(
                data,
                now()
                .astimezone(ZoneInfo(self.db.get("settings", DEFAULT)["zone"]))
                .isoformat(),
                mode,
            )
            log.info(
                "SQLite aktualisiert. Vormonat vorhanden=%s. Ausgabe=%s.",
                target in self.db.months(False), self.output,
            )
            if repair:
                log.info("Monatskorrektur abgeschlossen. Altbestand separat gesichert.")
            self.db.put(sync_error=None)
            self.broker.wake.set()
            self.message = f"Import über {source} abgeschlossen."
            if target not in self.db.months(False):
                self.message += " Der Vormonat fehlt noch."
        except portal.AuthError:
            if mode != "test" and login.get("email") == (self.db.get("login") or {}).get("email"):
                self.db.put(blocked=True, retry=None)
            self.message = "Anmeldung fehlgeschlagen. Zugangsdaten oder zusätzliche Bestätigung im Portal prüfen."
            self.sync_failure(mode)
        except portal.FormatError as error:
            if key:
                self.db.put(retry=None)
            self.message = str(error)
            self.sync_failure(mode)
        except Exception as exc:
            log.error("Technischer Fehler. Typ=%s", type(exc).__name__)
            self.message = "Technischer Abruffehler. Portal und Netzwerk prüfen."
            if key and count < 2:
                self.db.put(
                    retry={
                        "at": now().timestamp() + [900, 3600][count],
                        "key": key,
                        "count": count + 1,
                    }
                )
                log.info("Wiederholung in %d Minuten.", [15, 60][count])
            self.sync_failure(mode)
        finally:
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

    async def timer(self):
        self.repair_on_start()
        previous_due = False
        while True:
            if not self.busy:
                due = schedule(self.db, now())
                if due != previous_due:
                    log.info(
                        "Zeitplan. Nächster Abruf=%s",
                        due[0].isoformat() if due else "inaktiv",
                    )
                    previous_due = due
                if due and due[0] <= now():
                    retry = self.db.get("retry") or {}
                    self.start(
                        "auto", self.db.get("login"), due[1], retry.get("count", 0)
                    )
            await asyncio.sleep(15)

    async def api(self, r):
        if r.method == "GET":
            return web.json_response(self.status())
        if r.content_type != "application/json" or not secrets.compare_digest(
            r.headers.get("X-CSRF", "").encode(), self.token.encode()
        ):
            raise web.HTTPForbidden
        if self.busy:
            raise web.HTTPConflict(text="Ein Abruf läuft bereits.")
        try:
            body = await r.json()
            action = body["action"]
            login = self.db.get("login")
            if action=="output":
                output=body["output"]
                if output not in ("local","device","mqtt"):
                    raise ValueError
                if output != self.output:
                    self.db.put(output=output,device_digest=None)
                    self.last_device_read=0
                    await self.broker.output_changed()
                    self.message="Ausgabe gespeichert."
                    log.info("Ausgabe geändert. Modus=%s",output)
            elif action=="pair" and self.output=="device":
                key=secrets.token_urlsafe(24)
                self.db.put(device_digest=hashlib.sha256(key.encode()).hexdigest())
                self.last_device_read=0
                log.info("Verbindungscode für das Gerät erstellt.")
                return web.json_response({**self.status(),"pairing_code":key})
            elif action in ("save", "test"):
                email = body["email"].strip()
                pw = body["password"]
                if not pw and login and email == login["email"]:
                    pw = login["password"]
                if not email or not isinstance(pw, str) or not pw:
                    raise ValueError
                identity = hashlib.sha256(email.casefold().encode()).hexdigest()
                if self.db.get("identity", identity) != identity and self.db.months(
                    False
                ):
                    raise web.HTTPConflict(
                        text="Anderes Konto erkannt. Erst lokale Messdaten zurücksetzen."
                    )
                login = {"email": email, "password": pw}
                if action == "save":
                    self.db.put(
                        login=login,
                        identity=identity,
                        since=now().timestamp(),
                        blocked=False,
                        retry=None,
                    )
                    self.message = "Zugangsdaten gespeichert. Für den ersten Abruf „Verlauf importieren“ wählen."
                else:
                    self.start("test", login)
            elif action == "delete":
                self.db.put(login=None, retry=None, blocked=False)
                self.message = "Zugangsdaten gelöscht. Verlauf bleibt erhalten."
            elif action == "reset" and not login:
                with self.db.conn:
                    self.db.conn.execute("DELETE FROM readings")
                    self.db.conn.execute("DROP TABLE IF EXISTS readings_before_013")
                    self.db.conn.execute("DELETE FROM meta")
                    self.db.conn.execute("DELETE FROM errors")
                    # Fresh imports must never be treated as pre-migration readings.
                    self.db.put(calendar_version=1, output="local")
                self.last_device_read=0
                await self.broker.output_changed()
                self.message = "Lokale Daten zurückgesetzt."
            elif action == "tariff":
                try:
                    tariff = parse_tariff(body["tariff"])
                except (KeyError, ValueError):
                    raise web.HTTPBadRequest(
                        text="Beide Preise ab 0 mit höchstens 6 Vorkommastellen eingeben. "
                        "Für den Arbeitspreis sind bis zu 4 Nachkommastellen erlaubt, "
                        "für den Grundpreis bis zu 2."
                    ) from None
                self.db.put(tariff=tariff)
                self.message = "Tarif entfernt." if tariff is None else "Tarif gespeichert."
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
        if action in ("save", "delete", "reset", "schedule"):
            log.info("Einstellung geändert. Aktion=%s", action)
        return web.json_response(self.status())


def create(path, ingress="172.30.32.2", background=True):
    service = Connect(path)

    @web.middleware
    async def guard(r, handler):
        if r.remote != ingress and r.path!="/device/v1":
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

    async def health(r):
        service.db.get("settings")
        return web.Response(text="ok")

    async def lifecycle(app):
        tasks = (
            [
                asyncio.create_task(f())
                for f in (service.timer, lambda: service.broker.run(service))
            ]
            if background
            else []
        )
        yield
        for task in tasks + ([service.job] if service.job else []):
            task.cancel()
        await asyncio.gather(
            *tasks, *([service.job] if service.job else []), return_exceptions=True
        )
        service.db.conn.close()
        log.info("App beendet.")

    app = web.Application(middlewares=[guard], client_max_size=8192)
    app.cleanup_ctx.append(lifecycle)
    app.add_routes(
        [
            web.get("/device/v1",service.device_data,allow_head=False),
            web.get("/", static),
            web.get(r"/{asset:app\.js|style\.css|chart\.js|chart\.css}", static),
            web.get("/api", service.api),
            web.post("/api", service.api),
            web.get("/health", health),
        ]
    )
    return app
