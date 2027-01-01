"""Decode monthly heating data from HTML using only the standard library."""

import html
import json
import re
from datetime import datetime
from decimal import Decimal
from html.parser import HTMLParser
from zoneinfo import ZoneInfo

PORTAL_ZONE = ZoneInfo("Europe/Berlin")


FORECAST = re.compile(
    r"[*∗]|prognos|geschätzt|schätzung|hochrechnung|forecast|voraussichtlich",
    re.IGNORECASE,
)


class FormatError(Exception):
    messages = {
        "repair": "Verlauf unvollständig. Bisherige Daten bleiben gespeichert. Bitte den Verlauf erneut importieren.",
        "http_status": "Monatsseite hat eine unerwartete HTTP-Antwort geliefert.",
        "http_series": "Datenreihen in der HTTP-Antwort nicht eindeutig.",
        "http_point": "Datum oder Prognosekennzeichen nicht eindeutig.",
        "period": "Abrechnungszeitraum nicht eindeutig erkannt.",
        "year": "Diagramm und ausgewähltes Kalenderjahr stimmen nicht überein.",
        "month": "Monatsachse konnte nicht zugeordnet werden.",
        "chart": "Keine auswertbare Heizungsreihe gefunden.",
        "overview": "Kein Link zum Heizungsvergleich in der Verbrauchsübersicht.",
        "empty": "Die ausgewählte Datenreihe enthält keine Monatswerte.",
        "unit": "Die Einheit der ausgewählten Reihe ist nicht eindeutig kWh.",
        "actual": "Kein abgeschlossener Monat mit Ist-Wert verfügbar.",
        "conflict": "Widersprüchliche Werte für denselben Monat.",
    }

    def __init__(self, reason=None):
        self.reason = reason if reason in self.messages else "format"
        super().__init__(
            self.messages.get(
                reason, "Monatswerte nicht eindeutig. Diagramm und Einheit prüfen."
            )
        )


def absolute_kwh(label):
    # Chart options can contain JSON escapes even outside the series array.
    label = re.sub(
        r"\\(?:/|u[0-9a-fA-F]{4})",
        lambda match: json.loads(f'"{match[0]}"'),
        label,
    )
    label = html.unescape(label)
    return bool(re.search(r"\bkWh\b", label, re.I)) and not re.search(
        r"\b[MGT]?Wh\b|kWh\s*(?:[/⁄∕]|(?:je|pro|per)\b|[·⋅*×]?\s*m\s*\^?[⁻−-][²2])",
        label,
        re.I,
    )


def forecast_metadata(value):
    """Match forecast labels and flags, including nested Highcharts custom fields."""
    if isinstance(value, dict):
        return any(
            (FORECAST.search(key) and item is not False) or forecast_metadata(item)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(forecast_metadata(item) for item in value)
    return isinstance(value, str) and bool(FORECAST.search(html.unescape(value)))


def number(v):
    if v is None or v in ("", "-", "–", "—"):
        return None
    if isinstance(v, str):
        v = re.sub(r"[\s*∗]|kWh", "", v, flags=re.IGNORECASE)
        if not re.fullmatch(r"(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?", v):
            raise FormatError
        v = v.replace(".", "").replace(",", ".")
    if type(v) not in (int, float, str):
        raise FormatError
    d = Decimal(str(v))
    if not d.is_finite() or not 0 <= d <= 10000000:
        raise FormatError
    return d


def merge(rows, key, value):
    if value is not None:
        if key in rows and rows[key] != value:
            raise FormatError("conflict")
        rows[key] = value


PERIOD = re.compile(r"01\.01\.(20\d\d)\s*[-–]\s*31\.12\.\1")
CURRENT = "ausgewählter abrechnungszeitraum"
MONTH_NAMES = (
    "januar",
    "februar",
    "märz",
    "april",
    "mai",
    "juni",
    "juli",
    "august",
    "september",
    "oktober",
    "november",
    "dezember",
)


def _check_month_name(name, date):
    if not isinstance(name, str):
        return
    label = html.unescape(name).strip().casefold()
    match = re.fullmatch(r"([a-zä]+)\.?(?:\s+(\d{4}))?", label)
    if not match:
        return
    month = {"mrz": "mär", "sept": "sep"}.get(match[1], match[1])
    for index, full in enumerate(MONTH_NAMES, 1):
        if month in (full, full[:3]):
            if index != date.month or (match[2] and int(match[2]) != date.year):
                raise FormatError("http_point")
            return


def period(label):
    match = PERIOD.fullmatch(label.strip())
    if match:
        return int(match[1])
    if re.fullmatch(r"20\d\d", label.strip()):
        return int(label)


class MonthlyPage(HTMLParser):
    """Read only the portal's period options, selected group and chart placeholders."""

    SELECTS = ("StartHp", "Nutzergruppe", "MediumType")

    def __init__(self):
        super().__init__()
        self.options = {}
        self.charts = []
        self.select = self.option = self.chart = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "select":
            if self.select in self.SELECTS:
                raise FormatError("period")
            self.select = a.get("id")
        elif tag == "option" and self.select in self.SELECTS:
            self.option = [a.get("value") or "", "", "selected" in a]
            self.options.setdefault(self.select, []).append(self.option)
        elif (
            tag == "script"
            and a.get("type") == "text/plain"
            and ("data-chart-id" in a or (a.get("id") or "").startswith("chart-data-"))
        ):
            self.chart = ""

    def handle_data(self, data):
        if self.option is not None:
            self.option[1] += data
        if self.chart is not None:
            self.chart += data

    def handle_endtag(self, tag):
        if tag == "select":
            self.select = None
        if tag in ("option", "select"):
            self.option = None
        if tag == "script" and self.chart is not None:
            self.charts.append(self.chart)
            self.chart = None

    def close(self):
        super().close()
        # A truncated picker could hide a second group or an older year.
        if self.select in self.SELECTS:
            raise FormatError("period")
        if self.chart is not None:
            raise FormatError("chart")


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise FormatError("http_series")
    return fields


_MODES = {"cumulated", "relative", "witterungsbereinigt"}
_OPTION_TOKEN = re.compile(r""""(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[\w.$]+|[][{}:]""")


def _option_fields(options):
    """Track nested option keys without evaluating JS formatter references."""
    path = []
    previous = key = ""
    for match in _OPTION_TOKEN.finditer(options):
        token = match[0]
        if token == ":":
            key = previous.strip("'\"").casefold()
        elif token in ("{", "["):
            path.append(key)
            key = ""
        elif token in ("}", "]"):
            if path:
                path.pop()
        elif key:
            yield tuple(path), key, token
            key = ""
        previous = token


def _check_chart_options(options, series, year):
    # Options can contain formatter references. Inspect literal markers only.
    if PERIOD.findall(options) != [str(year)]:
        raise FormatError("year")
    titles = [
        text
        for text in re.split(r"""['"]""", options)
        if "Monatsvergleich Heizung" in text
    ]
    if not titles or any(
        re.search("kumuliert|witterungsbereinigt", t, re.I) for t in titles
    ):
        raise FormatError("chart")
    if any(k.casefold() in _MODES and v is not False for k, v in series.items()):
        raise FormatError("chart")
    for path, key, token in _option_fields(options):
        if key in _MODES and token != "false":
            raise FormatError("chart")
        value = token.strip("'\"").strip()
        if key == "mediumtype" and value.casefold() != "heizung":
            raise FormatError("chart")
        if key == "text" and path and path[-1] == "title" and "yaxis" in path:
            if value and token != "null" and not absolute_kwh(value):
                raise FormatError("unit")
    if "valueType" in series and series["valueType"] != "kWh":
        raise FormatError("unit")
    if "valueType" not in series and not absolute_kwh(options):
        raise FormatError("unit")


def decode_chart(page, year):
    # Options may include JS formatter references. Decode only literal JSON arrays.
    charts = [c for c in page.charts if "Monatsvergleich Heizung" in c]
    if len(charts) != 1:
        raise FormatError("chart")
    chart = charts[0]
    starts = list(re.finditer(r'(?:"series"|\bseries)\s*:\s*\[', chart))
    if len(starts) != 1:
        raise FormatError("http_series")
    try:
        decoder = json.JSONDecoder(object_pairs_hook=_unique_fields)
        start = starts[0].end() - 1
        series, size = decoder.raw_decode(chart[start:])
    except ValueError:
        raise FormatError("http_series") from None
    if not all(isinstance(s, dict) and isinstance(s.get("name"), str) for s in series):
        raise FormatError("http_series")
    current = [s for s in series if s["name"].strip().casefold() == CURRENT]
    if len(current) != 1 or not isinstance(current[0].get("data"), list):
        raise FormatError("http_series")
    # Point hints and comparison series cannot establish the chart's unit or period.
    options = chart[:start] + "[]" + chart[start + size :]
    _check_chart_options(options, current[0], year)
    if not absolute_kwh(chart):
        raise FormatError("unit")
    series_forecast = forecast_metadata({
        key: current[0][key]
        for key in ("isForecast", "isHochrechnung", "custom", "description", "dataLabels")
        if key in current[0]
    })
    rows = {}
    for point in current[0]["data"]:
        if point is None:
            continue
        if not isinstance(point, dict) or "y" not in point:
            raise FormatError("http_point")
        if point["y"] is None:
            continue
        stamp = point.get("x")
        flag = point.get("isHochrechnung")
        if (
            type(flag) is not bool
            or point.get("isForecast", flag) is not flag
            or (not flag and series_forecast)
            or (
                not flag
                and any(
                    forecast_metadata(point.get(field))
                    for field in ("name", "description", "custom", "dataLabels")
                )
            )
            or type(point["y"]) not in (int, float)
            or type(stamp) not in (int, float)
            or not 1e11 < stamp < 5e12
        ):
            raise FormatError("http_point")
        # Local midnight on the first is still the previous day in UTC.
        date = datetime.fromtimestamp(stamp / 1000, PORTAL_ZONE)
        if date.year != year or date.day != 1:
            raise FormatError("http_point")
        _check_month_name(point.get("name"), date)
        month = f"{year}-{date.month:02}"
        if (month, not flag) in rows:
            raise FormatError("conflict")
        merge(rows, (month, flag), number(point["y"]))
    if not rows:
        raise FormatError("empty")
    return rows
