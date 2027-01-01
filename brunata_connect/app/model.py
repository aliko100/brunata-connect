import calendar
import json
import re
import sqlite3
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from . import notifications

DEFAULT = {
    "enabled": True,
    "regular": 16,
    "check": 26,
    "time": "06:00",
    "zone": "Europe/Berlin",
}


def settings(d):
    if set(d) != set(DEFAULT) or type(d["enabled"]) is not bool:
        raise ValueError
    if (
        not all(type(d[k]) is int for k in ("regular", "check"))
        or not 1 <= d["regular"] < d["check"] <= 28
    ):
        raise ValueError
    datetime.strptime(d["time"], "%H:%M")
    if not re.fullmatch(r"\d\d:\d\d", d["time"]):
        raise ValueError
    ZoneInfo(d["zone"])
    return d


def previous(day):
    return (day.replace(day=1) - timedelta(days=1)).isoformat()[:7]


def scheduled_retry(db, due):
    """Only the selected slot may use its saved retry budget."""
    retry = db.get("retry")
    return retry if due and retry and due[1] == retry["key"] else None


def schedule(db, now):
    cfg = db.get("settings", DEFAULT)
    if not cfg["enabled"] or not db.get("login") or db.get("blocked"):
        return None
    local = now.astimezone(ZoneInfo(cfg["zone"]))
    retry = db.get("retry")
    first = local.date().replace(day=1)
    dates = [
        (first - timedelta(days=1)).replace(day=1),
        first,
        (first + timedelta(days=32)).replace(day=1),
    ]
    values = db.months(False)
    pending = upcoming = None
    for month in dates:
        target = previous(month)
        for tag in ("regular", "check"):
            when = datetime.combine(
                month.replace(day=cfg[tag]),
                datetime.strptime(cfg["time"], "%H:%M").time(),
                local.tzinfo,
            )
            # Round-trip normalizes skipped wall times in spring.
            when = datetime.fromtimestamp(when.timestamp(), local.tzinfo)
            key = f"{month:%Y-%m}-{tag}"
            if tag == "check" and target in values:
                continue
            # Keep retries in their original slot, so a newer missed run wins.
            if retry and retry["key"] == key:
                when = datetime.fromtimestamp(retry["at"], local.tzinfo)
            elif db.get(key):
                continue
            if when.timestamp() < db.get("since", 0) or (
                month < first and target in values
            ):
                continue
            if when.timestamp() <= now.timestamp():
                if db.get("last_attempt", 0) >= when.timestamp():
                    continue
                pending = when, key
            elif upcoming is None or when.timestamp() <= upcoming[0].timestamp():
                # A catch-up retry can fall just after the next regular or check slot.
                upcoming = when, key
    return pending or upcoming


class Store:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.executescript("""
        PRAGMA secure_delete=ON;
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
        CREATE TABLE IF NOT EXISTS readings(
            year INTEGER, month TEXT, medium TEXT, forecast INTEGER, kwh TEXT,
            PRIMARY KEY(year,month,medium,forecast));
        CREATE TABLE IF NOT EXISTS errors(at TEXT, message TEXT);
        """)

        # Only databases populated by versions predating the calendar fix need repair.
        if self.get("calendar_version") is None:
            self.put(
                calendar_version=0
                if self.conn.execute("SELECT 1 FROM readings LIMIT 1").fetchone()
                else 1
            )

    @property
    def needs_repair(self):
        return self.get("calendar_version", 1) == 0

    def covers_history(self, data):
        # A partial first year can move from November to December. Check coverage
        # per year, not month equality, so that a shifted key can disappear.
        from collections import Counter

        old = Counter(m[:4] for m in self.months(False))
        new = Counter(m[:4] for (m, f), v in data.items() if not f and v is not None)
        return bool(new) and new >= old

    def get(self, k, default=None):
        row = self.conn.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, **items):
        with self.conn:
            self.conn.executemany(
                "INSERT OR REPLACE INTO meta VALUES (?,?)",
                [(k, json.dumps(v)) for k, v in items.items()],
            )

    def error(self, at, msg):
        with self.conn:
            self.conn.execute("INSERT INTO errors VALUES (?,?)", (at, msg))
            self.conn.execute(
                "DELETE FROM errors WHERE rowid NOT IN (SELECT rowid FROM errors ORDER BY rowid DESC LIMIT 25)"
            )

    def errors(self):
        return self.conn.execute("SELECT * FROM errors ORDER BY rowid DESC").fetchall()

    def missing_months(self, day):
        if self.needs_repair:
            return []
        actual = self.months(False)
        if not actual:
            return []
        # The first available year can start partway through a tenancy.
        start, end = min(actual), previous(day)
        months = (
            f"{year:04}-{month:02}"
            for year in range(int(start[:4]), int(end[:4]) + 1)
            for month in range(1, 13)
        )
        return [m for m in months if start <= m <= end and m not in actual]

    def save(self, data, at, mode, *, closed_through=None):
        repair = self.needs_repair
        if repair and (mode != "history" or not self.covers_history(data)):
            raise ValueError("Incomplete calendar repair")
        before = self.months(False)
        with self.conn:
            if repair:
                self.conn.execute(
                    "INSERT OR REPLACE INTO meta VALUES ('calendar_version','1')"
                )
                self.conn.execute(
                    "CREATE TABLE readings_before_013 AS SELECT * FROM readings"
                )
                self.conn.execute("DELETE FROM readings")
            for (m, forecast), value in data.items():
                datetime.strptime(m, "%Y-%m")
                if value is None:
                    continue
                # A zone change can reopen a measured month. Keep its forecast
                # up to date without replacing the measurement in the other zone.
                if (
                    forecast and not repair and m in before
                    and (closed_through is None or m <= closed_through)
                    and data.get((m, False)) is None
                ):
                    continue
                self.conn.execute(
                    "INSERT OR REPLACE INTO readings VALUES (?,?,?,?,?)",
                    (int(m[:4]), m, "Heizung", forecast, str(value)),
                )
                if not forecast:
                    self.conn.execute(
                        "DELETE FROM readings WHERE month=? AND forecast=1", (m,)
                    )
            after = self.months(False)
            result = {
                "new": sorted(after.keys() - before.keys()),
                "corrected": sorted(
                    m for m in after.keys() & before.keys() if after[m] != before[m]
                ),
            }
            self.put(
                sync_date=at, sync_mode=mode, sync_result=result, retry=None, blocked=False,
                sync_error=None, **notifications.success(self, result["new"] and not repair),
            )
        return result

    def months(self, forecast):
        return {
            m: Decimal(v)
            for m, v in self.conn.execute(
                "SELECT month,kwh FROM readings WHERE forecast=? ORDER BY month",
                (forecast,),
            )
        }

    def payload(self, day):
        if self.needs_repair:
            return None
        actual = {m: v for m, v in self.months(False).items() if m <= previous(day)}
        estimates = self.months(True)
        last = max(actual, default=None)
        if not last:
            return None
        y, n = map(int, last.split("-"))

        def total(year):
            seq = [actual.get(f"{year}-{i:02}") for i in range(1, n + 1)]
            return sum(seq) if None not in seq else None

        current, prior = total(y), total(y - 1)
        change = None
        if prior and current is not None:
            hundredths = 10000 * (current - prior) / prior
            rounded = hundredths.to_integral_value(rounding=ROUND_HALF_UP)
            change = float(rounded / 100) or 0.0
        projection = [
            actual.get(m, estimates.get(m))
            for m in (f"{y}-{i:02}" for i in range(1, 13))
        ]
        annual = float(sum(projection)) if n < 12 and None not in projection else None
        dec = estimates.get(f"{y}-12") if n < 12 else None
        return dict(
            year=y,
            through=f"{last}-{calendar.monthrange(y, n)[1]}",
            last_month_period=last,
            last_month=float(actual[last]),
            year_to_date=float(current) if current is not None else None,
            monthly_kwh={m: float(v) for m, v in actual.items()},
            prior_year_same_period=float(prior) if prior is not None else None,
            change_percent=change,
            forecast_year=annual,
            forecast_december=float(dec) if dec is not None else None,
            **{f"forecast_{y}": annual},
            source="BRUNATA Köln/Hürth",
            sync_date=self.get("sync_date")[:10],
            sync_at=self.get("sync_date"),
            sync_mode=self.get("sync_mode"),
        )
