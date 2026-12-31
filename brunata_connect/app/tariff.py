import re
from decimal import ROUND_HALF_UP, Decimal


def parse_tariff(value):
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"price_ct", "base_eur"}:
        raise ValueError

    def price(key, places):
        text = value[key]
        if not isinstance(text, str) or not re.fullmatch(
            rf"[0-9]{{1,6}}(?:[.,][0-9]{{1,{places}}})?", text
        ):
            raise ValueError
        return text.replace(",", ".")

    return {"price_ct": price("price_ct", 4), "base_eur": price("base_eur", 2)}


def costs(tariff, actual, last):
    """Estimate the latest month and complete January-to-last period."""
    if tariff is None or last is None:
        return None, None
    rate = Decimal(tariff["price_ct"]) / 100
    base = Decimal(tariff["base_eur"])

    def euros(kwh, count):
        total = kwh * rate + count * base
        return str(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    count = int(last[-2:])
    months = [actual.get(f"{last[:4]}-{i:02}") for i in range(1, count + 1)]
    ytd = euros(sum(months), count) if None not in months else None
    return euros(actual[last], 1), ytd
