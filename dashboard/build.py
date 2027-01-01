"""Package the card with the app's original tokens and monthly comparison.

The Marketplace installs only custom_components/brunata_connect. The app's
Docker build can see only brunata_connect. Ship a reproducible, self-contained
module and check that it always matches the two source trees.
"""

import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATIC = HERE.parent / "brunata_connect" / "app" / "static"
OUTPUT = (
    HERE.parent
    / "custom_components"
    / "brunata_connect"
    / "www"
    / "brunata-connect-card.js"
)


def build():
    tokens, marker, _ = (STATIC / "style.css").read_text().partition("* {box-sizing:")
    if not marker or ":root[data-scheme=dark]" not in tokens:
        raise ValueError("Check app colour tokens before rebuilding the card.")
    tokens = tokens.replace(":root[data-scheme=dark]", ":host([data-scheme=dark])")
    styles = "\n".join(
        (
            tokens.replace(":root", ":host"),
            (HERE / "card.css").read_text(),
            (STATIC / "chart.css").read_text(),
        )
    )
    if "`" in styles or "${" in styles:
        raise ValueError("Unexpected template expression in CSS.")
    chart = (STATIC / "chart.js").read_text()
    analysis = (STATIC / "analysis.js").read_text()
    return (
        "// Generated with python dashboard/build.py. Edit dashboard/ and app/static/ instead.\n"
        "const styles = String.raw`" + styles + "`\n\n"
        "// Isolate the shared chart from other cards on the same dashboard.\n"
        "const drawChart = ((window) => {\n"
        + chart
        + "return window.renderConsumptionChart\n})({})\n\n"
        + "const heatingAnalysis = ((window) => {\n"
        + analysis
        + "return window.heatingAnalysis\n})({})\n\n"
        + (HERE / "card.js").read_text()
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    module = build()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text() != module:
            raise SystemExit(
                "Run python dashboard/build.py to update the Lovelace card."
            )
    else:
        OUTPUT.parent.mkdir(exist_ok=True)
        OUTPUT.write_text(module)
