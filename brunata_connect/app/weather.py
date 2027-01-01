"""Optional DWD CDC monthly degree days, filtered by station locally."""

import asyncio
import calendar
import re
from datetime import UTC, datetime, timedelta
from time import time

import aiohttp

from .model import previous

BASE = (
    "https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/"
    "monthly/heating_degreedays/hdd_3807/recent/"
)
DAY = 86400
LIMIT = 128 * 1024


class WeatherUnavailable(Exception):
    """No usable station list. Never expose a remote response to the client."""


def _parse(raw, month):
    days = calendar.monthrange(*map(int, month.split("-")))[1]
    result = {}
    seen = set()
    header = False
    for line in raw.decode("ascii").splitlines():
        fields = [part.strip() for part in line.split(";")]
        if line.startswith("#ID"):
            if header or fields[0] != "#ID" or len(fields) != 9:
                raise ValueError
            if fields[3:8] != [
                "Station", "Monat", "Anzahl Tage", "Monatsgradtage", "Anzahl Heiztage"
            ]:
                raise ValueError
            header = True
        if not line or line.startswith("#"):
            continue
        if not header or len(fields) != 9:
            raise ValueError
        station, _, _, name, period, count, value, heating, _ = fields
        if station in seen:
            result.pop(station, None)
            continue
        seen.add(station)
        if (
            re.fullmatch("[0-9]{5}", station)
            and name and name.isprintable() and len(name) <= 100
            and period == month.replace("-", "")
            and count == str(days)
            and re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]+)?", value)
            and re.fullmatch("[0-9]{1,2}", heating)
            and int(heating) <= days
            and 5 * int(heating) <= float(value) <= 100 * int(heating)
        ):
            result[station] = (name, float(value))
    if not result:
        raise ValueError
    return result


def _session():
    return aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=8, ceil_threshold=9),
        cookie_jar=aiohttp.DummyCookieJar(),
        auto_decompress=False,
        headers={"Accept-Encoding": "identity"},
    )


async def _download(session, month):
    url = BASE + "gradtage_" + month.replace("-", "") + ".csv"
    try:
        async with session.get(url, allow_redirects=False) as response:
            if response.status == 404:
                return None
            if response.status != 200:
                raise WeatherUnavailable
            try:
                await response.content.readexactly(LIMIT + 1)
            except asyncio.IncompleteReadError as exc:
                return _parse(exc.partial, month)
            raise WeatherUnavailable
    except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
        raise WeatherUnavailable from exc


class Weather:
    def __init__(self, db):
        self.db = db
        self._names = {}
        self._job = None
        self._search = None
        self._tasks = set()
        self._stopping = asyncio.Lock()

    def _start(self, coro):
        task = asyncio.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def _catalog(self, today):
        async with _session() as session:
            for _ in range(2):
                rows = await _download(session, previous(today))
                if rows is not None:
                    return rows
                today = today.replace(day=1) - timedelta(days=1)
        return None

    async def stations(self, today):
        if self._stopping.locked() or self._search is not None:
            raise WeatherUnavailable
        self._search = task = self._start(self._catalog(today))
        try:
            rows = await task
            if task is not self._search or not rows:
                raise WeatherUnavailable
            self._names = {key: name for key, (name, _) in rows.items()}
            return [
                {"id": key, "name": name}
                for key, name in sorted(self._names.items(), key=lambda item: item[1])
            ]
        except asyncio.CancelledError:
            # Reset cancels the catalog, but the HTTP handler still needs a response.
            if asyncio.current_task().cancelling():
                raise
            raise WeatherUnavailable from None
        finally:
            if task is self._search:
                self._search = None

    def _cancel(self):
        self._job = self._search = None
        for task in self._tasks:
            task.cancel()

    async def stop(self):
        async with self._stopping:
            self._cancel()
            self._names.clear()
            await asyncio.gather(*self._tasks, return_exceptions=True)

    def select(self, station_id, today):
        if station_id is None:
            self._cancel()
            self._names.clear()
            self.db.put(weather=None)
            return
        if not isinstance(station_id, str) or station_id not in self._names:
            raise ValueError
        if station_id != (self.db.get("weather") or {}).get("id"):
            self._cancel()
            self.db.put(weather=dict(
                id=station_id, name=self._names[station_id], months={}, updated_at=None,
            ))
        self.refresh(today)

    def status(self):
        state = self.db.get("weather")
        if not state:
            return None
        entries = state["months"]
        values = {m: row["value"] for m, row in entries.items() if "value" in row}
        if self._job and not self._job.done():
            status = "pending"
        elif not values:
            status = "unavailable"
        elif any(row.get("failed") for row in entries.values()):
            status = "partial"
        else:
            status = "ok"
        return dict(
            source="DWD CDC", method="VDI 3807 20/15",
            station_id=state["id"], station_name=state["name"],
            updated_at=state["updated_at"], status=status, monthly_degree_days=values,
        )

    def refresh(self, today, *, force=False):
        if self._stopping.locked() or (self._job and not self._job.done()):
            return
        state = self.db.get("weather")
        if not state or self.db.needs_repair:
            return
        earliest = max("2018-01", f"{today.year - 5:04}-{today.month:02}")
        last = previous(today)
        entries = state["months"]
        months = {
            m: entries.get(m, {"failed": True})
            for m in self.db.months(False) if earliest <= m <= last
        }
        if entries != months:
            state["months"] = months
            self.db.put(weather=state)
        now = time()
        if not force and now < state.get("blocked_until", 0):
            return
        due = [m for m, row in months.items() if force or now >= row.get("due", 0)]
        if due:
            self._job = self._start(self._update(state, sorted(due, reverse=True)))

    async def _update(self, state, due):
        async with _session() as session:
            for month in due:
                if self._job is not asyncio.current_task():
                    return
                row = state["months"][month]
                # Persist the attempt first, including across interrupted restarts.
                row.update(failed=True, due=time() + DAY)
                self.db.put(weather=state)
                try:
                    rows = await _download(session, month)
                except WeatherUnavailable:
                    if self._job is asyncio.current_task():
                        state["blocked_until"] = time() + DAY
                        self.db.put(weather=state)
                    return
                # A switch or reset may have invalidated this task during I/O.
                if self._job is not asyncio.current_task():
                    return
                state.pop("blocked_until", None)
                if rows and state["id"] in rows:
                    now = time()
                    row.update(value=rows[state["id"]][1], failed=False, due=now + 30 * DAY)
                    state["updated_at"] = datetime.fromtimestamp(now, UTC).isoformat()
                self.db.put(weather=state)
