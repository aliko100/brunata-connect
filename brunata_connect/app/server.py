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

STATIC = Path(__file__).parent / "static"


def now():
    return datetime.now(UTC)


class Connect:
    def __init__(self, path):
        self.db = Store(path)
        self.broker = Broker()
        self.token = secrets.token_urlsafe(32)
        self.busy = False
        self.message = (
            "Monatskorrektur ausstehend. Bitte Verlauf importieren."
            if self.db.needs_repair
            else ""
        )
        self.job = None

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
        return {
            "csrf": self.token,
            "email": (db.get("login") or {}).get("email", ""),
            "mqtt": self.broker.online,
            "published": bool(self.broker.sent and self.broker.sent == self.payload()),
            "busy": self.busy,
            "message": self.message,
            "blocked": db.get("blocked", False),
            "settings": db.get("settings", DEFAULT),
            "next": due[0].isoformat() if due else None,
            "errors": db.errors(),
            "last": db.get("sync_date"),
            "data": self.payload(),
            "target": previous(self.today()),
        }

    def start(self, mode, login, key=None, count=0):
        if self.busy:
            raise web.HTTPConflict
        if self.db.needs_repair and mode != "test":
            mode = "history"
            self.db.put(repair_started=True)
            log.info("Monatskorrektur: vollständiger Neuimport vor MQTT-Freigabe.")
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
                "SQLite aktualisiert. Vormonat vorhanden=%s. MQTT angefordert.",
                target in self.db.months(False),
            )
            if repair:
                log.info("Monatskorrektur abgeschlossen. Altbestand separat gesichert.")
            self.broker.wake.set()
            self.message = f"Import über {source} abgeschlossen."
            if target not in self.db.months(False):
                self.message += " Der Vormonat fehlt noch."
        except portal.AuthError:
            if login.get("email") == (self.db.get("login") or {}).get("email"):
                self.db.put(blocked=True, retry=None)
            self.message = "Anmeldung fehlgeschlagen. Zugangsdaten oder zusätzliche Bestätigung im Portal prüfen."
            self.log(self.message)
        except portal.FormatError as error:
            if key:
                self.db.put(retry=None)
            self.message = str(error)
            self.log(self.message)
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
                self.message += " Wiederholung geplant."
                log.info("Wiederholung in %d Minuten.", [15, 60][count])
            self.log(self.message)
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
            if action in ("save", "test"):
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
                self.message = "Lokale Daten zurückgesetzt."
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
        if r.remote != ingress:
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
            web.get("/", static),
            web.get(r"/{asset:app\.js|style\.css}", static),
            web.get("/api", service.api),
            web.post("/api", service.api),
            web.get("/health", health),
        ]
    )
    return app
