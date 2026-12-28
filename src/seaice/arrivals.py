"""Prospective records. Public port ETAs never enter Arctic scoring."""

import json
import re
import subprocess
from datetime import UTC, datetime, timedelta
from html import unescape

from seaice import paths
from seaice.bookings import score
from seaice.daily import read_table
from seaice.feeds import ROOT
from seaice.live_gas import normal
from seaice.outlook import read, write_once

FR = "https://swing.nantes.port.fr"
UK = "https://vts.mhpa.co.uk/Default.aspx?id="
HOUR = timedelta(hours=1)
DAY = 24 * HOUR
STORE = ROOT / "arrival-ledger.json"


def fetch(url):
    args = ["curl", "-fsSL", "--max-time", "15", "--retry", "1"]
    if url.startswith(FR):
        args += ["-H", "X-Requested-With: XMLHttpRequest"]
    return subprocess.check_output([*args, url], timeout=35).decode(errors="replace")


ERRORS = (OSError, ValueError, IndexError, subprocess.SubprocessError)


def rows(page):
    for line in re.findall(r"<tr\b[^>]*>(.*?)</tr>", page, re.S | re.I):
        cells = re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", line, re.S | re.I)
        yield [" ".join(unescape(re.sub("<[^>]+>", " ", x)).split()) for x in cells], line


def france(text):
    return datetime.strptime(text, "%d/%m/%Y %H:%M").isoformat(timespec="minutes") if text else None


def french_detail(page, name):
    table = [cells for cells, _ in rows(page)]
    if (
        ["ETA", "Arrivé sur rade"] != table[2][:2]
        or table[6][4] != "Accostage"
        or table[10][0] != "Nom Bateau " + name
    ):
        raise ValueError("French detail mismatch")
    imo = table[10][1].split()[-1]
    if not re.fullmatch(r"\d{7}", imo):
        raise ValueError("Missing IMO")
    return dict(
        imo=imo, eta=france(table[3][0]), actual=france(table[3][1]), berth=france(table[7][4])
    )


def french(calls, get):
    page = get(FR + "/show/128")
    if "Nom navire" not in page or "Provenance" not in page:
        raise ValueError("French list unavailable")
    pending = {
        c["key"]: c
        for c in calls
        if c["port"] == "FR"
        and c["status"] != "missing"
        and not c.get("berth")
        and datetime.fromisoformat(c["eta"]) > datetime.now(UTC).replace(tzinfo=None) - 8 * DAY
    }
    for row, line in rows(page):
        if len(row) < 7 or row[1] != "LNG Tanker" or row[4] != "ETA":
            continue
        link = re.search(r'href="(/show/448\?elt=(\d+)&k=[a-f0-9]+)"', unescape(line))
        if not link:
            raise ValueError("Missing event")
        key = "FR-" + link[2]
        pending[key] = dict(key=key, port="FR", name=row[0], origin=row[6], link=link[1])
    out = []
    for item in pending.values():
        try:
            detail = french_detail(get(FR + item["link"]), item["name"])
        except ERRORS:
            out.append(None)
            continue
        out.append({k: item[k] for k in ("key", "port", "name", "origin", "link")} | detail)
    return out


def british(calls, get):
    out = []
    for i, heading in [("4", "ETA"), ("3", "Arrival time")]:
        page = get(UK + i)
        if not any(row[:3] == [heading, "Ship", "Ship Type"] for row, _ in rows(page)):
            raise ValueError("UK list unavailable")
        for row, _ in rows(page):
            if len(row) != 7 or row[2] != "LNG Tanker":
                continue
            time, name, _, gt, origin, dest, _ = row
            terminal = next((t for t in ("South Hook", "Dragon") if dest.startswith(t)), None)
            if terminal:
                stamp = datetime.fromisoformat(time).isoformat(timespec="minutes")
                out.append(
                    dict(
                        key=f"UK-{name.upper()}-{gt}-{terminal}",
                        port="UK",
                        name=name,
                        origin=origin,
                        eta=stamp if i == "4" else None,
                        actual=stamp if i == "3" else None,
                    )
                )
    return out


def merge(calls, events, now):
    stamp = now.isoformat()
    clock = now.replace(tzinfo=None)
    parse = datetime.fromisoformat
    for e in events:
        same = [c for c in calls if c["key"] == e["key"]]
        candidates = [
            c
            for c in same
            if c["status"] == "waiting" or (c["port"] == "FR" and c["status"] == "arrived")
        ]
        if len(candidates) > 1:
            continue
        if not candidates:
            if (
                e.get("actual")
                or e.get("berth")
                or not e["eta"]
                or parse(e["eta"]) <= clock + 2 * HOUR
            ):
                continue
            if same and (
                e["port"] == "FR"
                or any(abs(parse(c["eta"]) - parse(e["eta"])) <= 7 * DAY for c in same)
            ):
                continue
            calls.append(e | dict(seen=stamp, status="waiting", changes=[]))
            continue
        c = candidates[0]
        if c.get("imo") != e.get("imo"):
            continue
        first = parse(c["eta"])
        seen = parse(c["seen"]).replace(tzinfo=None)
        for k in ("actual", "berth"):
            if e.get(k) and not c.get(k):
                ts = parse(e[k])
                if seen + 2 * HOUR < ts <= clock + 2 * HOUR and abs(ts - first) <= 7 * DAY:
                    c[k] = e[k]
                    c[k + "Seen"] = stamp
                    if k == "actual":
                        c.update(status="arrived", minutes=int((ts - first).total_seconds() / 60))
        latest = c["changes"][-1]["eta"] if c["changes"] else c["eta"]
        if not e.get("actual") and e["eta"] and c["status"] == "waiting" and e["eta"] != latest:
            c["changes"].append(dict(seen=stamp, eta=e["eta"]))
    for c in calls:
        if c["status"] == "waiting" and clock > parse(c["eta"]) + 7 * DAY:
            c["status"] = "missing"


def freeze(now, root=ROOT):
    day = now.date()
    filename = f"{day}.json"
    issue = root / "trend" / filename
    dest = root / "arrival-signals" / filename
    if dest.exists() or not issue.exists():
        return
    record = read(issue)
    (f,) = [v for v in record["forecasts"] if v["lead"] == 7]
    target = day + 7 * DAY
    if f["target"] != str(target) or record["issued"][:10] != str(day):
        raise ValueError("Trend date")
    baseline = normal(read_table(paths.DAILY_TABLE), day, target)
    eligible = 7 <= day.month <= 11 and record["input"] == str(day - 2 * DAY) and not f["fallback"]
    write_once(
        dest,
        dict(
            saved=now.isoformat(),
            issued=record["issued"],
            input=record["input"],
            target=str(target),
            p=f["p"],
            normal=baseline,
            eligible=eligible,
            alert=f["p"] < baseline if eligible else None,
        ),
    )


def public():
    state = read(STORE)
    signals = sorted((ROOT / "arrival-signals").glob("*.json"))
    latest = read(signals[-1]) if signals else None
    calls = sorted(state["calls"], key=lambda c: c["eta"])
    recent = [c for c in calls if c["status"] != "waiting"][-12:]
    active = [c for c in calls if c["status"] == "waiting"]
    visible = active + recent[::-1]
    return dict(
        arctic=score(ROOT),
        sources=state["sources"],
        latest=latest,
        arrived=sum(c["status"] == "arrived" for c in calls),
        missing=sum(c["status"] == "missing" for c in calls),
        calls=[{k: v for k, v in c.items() if k not in ("key", "link")} for c in visible],
    )


def update():
    freeze(datetime.now(UTC))
    state = read(STORE) if STORE.exists() else dict(calls=[], sources={})
    for port, loader in [("FR", french), ("UK", british)]:
        source = state["sources"].setdefault(port, {})
        try:
            events = loader(state["calls"], fetch)
            now = datetime.now(UTC).replace(microsecond=0)
            merge(state["calls"], [e for e in events if e], now)
            source.update(checked=now.isoformat(), failed=None in events)
        except ERRORS as exc:
            print("::warning::Arrival source unavailable", port, type(exc).__name__)
            source["failed"] = True
    merge(state["calls"], [], datetime.now(UTC))
    STORE.write_text(json.dumps(state, indent=1) + "\n")


if __name__ == "__main__":
    update()
