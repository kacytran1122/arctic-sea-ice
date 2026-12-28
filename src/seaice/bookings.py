"""Score only reviewed, attributable bookings against saved prospective calls."""

from datetime import UTC, datetime, timedelta

from seaice.outlook import read


def utc(value):
    t = datetime.fromisoformat(value)
    if t.utcoffset() != timedelta(0) or "T" not in value:
        raise ValueError("UTC timestamp required")
    return t.astimezone(UTC)


def label(row):
    if not row.get("booking"):
        return None
    b = row["booking"]
    dep = utc(b["departure"])
    if (
        dep.date().isoformat() != row["day"]
        or utc(b["published"]) > dep
        or utc(b["scheduled"]) <= dep
        or not b["source"]
    ):
        raise ValueError("Invalid original berth schedule")
    if not row.get("arrival"):
        return None
    a = row["arrival"]
    if not a["source"] or a["source"] == b["source"] or utc(a["time"]) <= dep:
        raise ValueError("Invalid arrival")
    return utc(a["time"]) - utc(b["scheduled"]) > timedelta(hours=48)


def score(root):
    seen = set()
    calls = late = detected = false = 0
    for path in sorted((root / "arrival-evidence").glob("*.json")):
        row = read(path)
        k = row["day"], row["imo"]
        if (
            k in seen
            or len(k[1]) != 7
            or not k[1].isdigit()
            or not row["terminal"]
            or row["origin"] != "Sabetta"
            or row["country"] not in {"China", "Japan", "South Korea", "Hong Kong", "Taiwan"}
        ):
            raise ValueError("Invalid voyage")
        seen.add(k)
        y = label(row)
        if y is None:
            continue
        signal = root / "arrival-signals" / f"{k[0]}.json"
        if not signal.exists():
            continue
        s = read(signal)
        if (
            not s["eligible"]
            or s["alert"] is None
            or utc(s["saved"]) >= utc(row["booking"]["departure"])
            or s["saved"][:10] != k[0]
        ):
            continue
        calls += 1
        late += int(y)
        detected += int(y and s["alert"])
        false += int(not y and s["alert"])
    return dict(calls=calls, late=late, detected=detected, falseAlarms=false)
