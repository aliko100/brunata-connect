"""One-off Cologne resident compatibility check. No app, profile or database access.

See docs/qa/2027-01-01-direktabruf.md for the public transport reference.
Run from brunata_connect with python -m experiments.portal_check.
"""

import argparse
import asyncio
import getpass
import sys
import warnings
from datetime import datetime

from aiohttp import ClientError

from app.account import Cancelled, Interactive, resident_session
from app.model import previous
from app.monthly import PORTAL_ZONE, FormatError
from app.monthly_client import fetch_months
from app.monthly_http import AuthError


def prompt():
    """Only take interactive input with echo disabled, never through an argument."""
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise Cancelled()
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            name = getpass.getpass(
                "BRUNATA-Benutzername oder E-Mail (verdeckt): "
            ).strip()
            if not name:
                raise Cancelled()
            password = getpass.getpass("BRUNATA-Passwort (verdeckt): ")
        except (getpass.GetPassWarning, EOFError) as error:
            raise Cancelled() from error
    if not password:
        raise Cancelled()
    return name, password


async def probe(credentials=None, *, on_access=None):
    """Use a fresh session; preflight only unless an interactive prompt is supplied."""
    async with resident_session(credentials) as client:
        if client is None:
            return None
        if on_access:
            on_access()
        rows = await fetch_months(client, True)
        last_closed = previous(datetime.now(PORTAL_ZONE).date())
        actual = [m for m, estimate in rows if not estimate and m <= last_closed]
        if not actual:
            raise FormatError("actual")
        return {
            "years": len({m[:4] for m, _ in rows}),
            "actual": len(actual),
            "forecast": sum(estimate for _, estimate in rows),
        }


async def run(live):
    verified = False

    def access():
        nonlocal verified
        verified = True
        print("Zugang zur Verbrauchsübersicht bestätigt. Prüfe Heizdaten …")

    try:
        result = await probe(prompt if live else None, on_access=access)
    except Cancelled:
        print("Abgebrochen. Keine Anmeldung gesendet.")
    except Interactive:
        print(
            "Das Portal erfordert eine manuelle Prüfung. Bitte direkt im Portal anmelden."
        )
    except AuthError:
        if verified:
            print("Die Sitzung wurde beim Monatsabruf beendet. Kein weiterer Versuch.")
        else:
            print(
                "Anmeldung oder Bewohnerzugang nicht bestätigt. Kein weiterer Versuch."
            )
    except FormatError as error:
        print(
            f"Portalantwort nicht eindeutig ({error.reason}). Keine Daten übernommen."
        )
    except (TimeoutError, ClientError):
        print("Verbindung zum Portal fehlgeschlagen. Kein weiterer Versuch.")
    except Exception:
        # Never echo third-party exceptions containing site or account details.
        print("Die Prüfung konnte nicht sicher abgeschlossen werden.")
    else:
        if result is None:
            print("Öffentliche Anmeldeseite erkannt. Kein Konto verwendet.")
        else:
            print("Bewohnerzugang und Heizdaten ohne Browser bestätigt.")
            print(
                f"{result['years']} Jahre mit Daten, {result['actual']} abgeschlossene Messmonate, "
                f"{result['forecast']} Prognosen. Keine Werte gespeichert."
            )
        return 0
    return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Lokale BRUNATA-Prüfung ohne Browser", allow_abbrev=False
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Eigenes Konto einmalig über das Terminal prüfen",
    )
    args = parser.parse_args()
    if args.live:
        print(
            "Einmalige Prüfung bei online.brunata-koeln.de. Beide Eingaben sind unsichtbar."
        )
        print(
            "Leere Eingabe bricht ab. Die Prüfung speichert keine Konto- oder Verbrauchsdaten."
        )
    try:
        raise SystemExit(asyncio.run(run(args.live)))
    except KeyboardInterrupt:
        print("Prüfung beendet.")
        raise SystemExit(130) from None
