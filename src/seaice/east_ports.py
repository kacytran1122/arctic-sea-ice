"""Public port screening only. See docs/east-ports.md."""

import json
import re
import time
from datetime import UTC, datetime, timedelta, timezone
from html import unescape
from urllib.parse import urlencode

from seaice.arrivals import ERRORS, fetch, rows
from seaice.feeds import ROOT
from seaice.outlook import read

STORE = ROOT / "east-ports.json"
TM = "https://tankermap.com"
AREAS = {
    "China": "beihai dalian dapeng rudong tianjin yangshan zhuhai",
    "Japan": "futtsu higashi-ohgishima negishi senboku shin-minato sodegaura tobata",
    "South Korea": "incheon pyeongtaek samcheok tongyeong",
}
PORTS = {p + "-lng": area for area, ports in AREAS.items() for p in ports.split()}
YAMAL = "yamal-lng"
FLEET = set(
    "9737187 9768368 9750696 9768370 9768394 9768382 9750713 9750701 "
    "9750658 9750749 9750660 9750725 9768526 9750737 9750672 "
    "9637507 9655456 9629598 9958298".split()
)
JST = timezone(timedelta(hours=9))
DAY = timedelta(days=1)


def stamp(s):
    return (
        datetime.strptime(s.removesuffix(" UTC"), "%Y-%m-%d %H:%M").replace(tzinfo=UTC).isoformat()
    )


def board(page, port):
    out = []
    for title, kind in [
        ("Recent confirmed arrivals", "in"),
        ("Recent confirmed departures", "out"),
        ("Expected arrivals", "eta"),
    ]:
        match = re.search("<h2[^>]*>" + title + r".*?</h2>.*?<table\b(.*?)</table>", page, re.S)
        if not match:
            raise ValueError("Board layout")
        for cells, line in rows(match[1]):
            link = re.search(r'href="/vessel/(\d{7})"', line)
            if link and len(cells) >= 3 and cells[1] == "LNG Tanker":
                out.append((link[1], cells[0].removesuffix(" →"), kind, port, stamp(cells[2])))
    return out


def history(page, imo):
    title = re.search(r"<title>([^<]+?) IMO " + imo, page)
    table = re.search(r'<table class="port-calls-table">(.*?)</table>', page, re.S)
    if not title or not table or "Date (UTC)" not in table[1]:
        raise ValueError("History unavailable")
    out = []
    for c, line in rows(table[1]):
        if len(c) < 3 or c[0] not in ("Arrival", "Departure"):
            continue
        link = re.search(r'href="/port/([a-z0-9-]+)"', line)
        out.append(
            (
                imo,
                unescape(title[1]),
                "in" if c[0] == "Arrival" else "out",
                link[1] if link else "unknown",
                stamp(c[2]),
            )
        )
    return out


def ingest(state, events, now):
    for imo, name, kind, port, at in events:
        if kind == "eta":
            if port not in PORTS or datetime.fromisoformat(at) <= now:
                continue
            estimates = state["estimates"].setdefault(imo + " " + port, [])
            if not estimates or estimates[-1]["eta"] != at:
                estimates.append(dict(eta=at, seen=now.isoformat()))
        else:
            state["events"].setdefault(imo, {})[at + " " + kind + " " + port] = name


def movements(state):
    departures = []
    matches = []
    for imo, log in state["events"].items():
        events = sorted(k.split() for k in log)
        for i, (at, kind, port) in enumerate(events):
            if (kind, port) != ("out", YAMAL):
                continue
            trip = dict(imo=imo, name=log[f"{at} out {port}"], departed=at)
            departures.append(trip)
            if i and events[i - 1][0] == at:
                continue
            if i + 1 == len(events):
                hints = [
                    (k.split()[1], e[0]["eta"])
                    for k, v in state["estimates"].items()
                    if k.split()[0] == imo and (e := [a for a in v if a["seen"] > at])
                ]
                if len(hints) == 1:
                    trip["port"], trip["eta"] = hints[0]

                continue
            arrival, event, dest = events[i + 1]
            if event != "in" or dest not in PORTS or arrival == at:
                continue
            if i + 2 < len(events) and events[i + 2][0] == arrival:
                continue
            elapsed = datetime.fromisoformat(arrival) - datetime.fromisoformat(at)
            if not DAY <= elapsed <= 60 * DAY:
                continue
            estimates = state["estimates"].get(imo + " " + dest, [])
            eta = next((e["eta"] for e in estimates if at < e["seen"] < arrival), None)
            matches.append(dict(**trip, arrival=arrival, port=dest, eta=eta))
    return sorted(departures, key=lambda r: r["departed"], reverse=True), sorted(
        matches, key=lambda r: r["arrival"], reverse=True
    )


def schedule(day):
    return "https://www.port.city.yokohama.lg.jp/APP/Pves0040InPlanC?" + urlencode(
        dict(
            cbo_cberth="",
            cbo_status="",
            hid_gamenid="Jyoho04",
            hid_sessionid="",
            hid_userid="",
            txt_callsign="",
            txt_cetad=day.day,
            txt_cetam=day.month,
            txt_cetay=day.year,
        )
    )


def berth_time(s, day):
    if not s:
        return None
    t = datetime.strptime(f"{day.year}/{s}", "%Y/%m/%d %H:%M").replace(tzinfo=JST)
    if abs((t.date() - day).days) > 180:
        t = t.replace(year=day.year + (1 if t.date() < day else -1))
    return t.isoformat()


def yokohama(page, day, names):
    if "予定情報" not in page or "実績情報" not in page:
        raise ValueError("Berth page")
    result = []
    for _, line in rows(page):
        c = [
            unescape(re.sub("<[^>]+>", "", re.sub("<br */?>", "|", v, flags=re.I)))
            .strip()
            .split("|")
            for v in re.findall(r"<td\b[^>]*>(.*?)</td>", line, re.I | re.S)
        ]
        if len(c) != 18 or len(c[0]) < 2:
            continue
        sign, name = c[0][:2]
        prior = c[14][0].strip()
        if not (
            re.search("LNG|液化天然ガス|ＬＮＧ", name + c[4][-1], re.I)
            or name.upper() in names
            or re.search("SABETTA|サベッタ|RUSAB", prior, re.I)
        ):
            continue
        dock = c[6][0].strip()
        if not sign or not dock:
            continue
        result.append(
            (
                f"{day} {sign} {dock}",
                dict(
                    name=name,
                    prior=prior,
                    planned=berth_time(c[8][0].strip(), day),
                    actual=berth_time(c[12][0].strip(), day),
                ),
            )
        )
    return result


def public():
    s = read(STORE)
    departures, matches = movements(s)
    now = datetime.now(UTC)
    cutoff = (now - 30 * DAY).isoformat()

    def status(k):
        f = s["checks"].get(k, {})
        return dict(checked=f.get("checked"), failed=f.get("failed", True))

    countries = []
    for area in AREAS:
        ports = [p for p in PORTS if PORTS[p] == area]
        eta = sum(
            1
            for key, items in s["estimates"].items()
            if key.split()[1] in ports
            and items[-1]["eta"] > now.isoformat()
            and not any(
                event.endswith(" in " + key.split()[1]) and event.split()[0] >= items[-1]["seen"]
                for event in s["events"].get(key.split()[0], {})
            )
        )
        entries = sum(
            1
            for log in s["events"].values()
            for key in log
            if key.split()[1] == "in" and key.split()[2] in ports and key.split()[0] >= cutoff
        )
        countries.append(
            dict(area=area, eta=eta, entries=entries, ports={p: status(p) for p in ports})
        )
    return dict(
        areas=countries,
        origin=status(YAMAL),
        trips=[t for t in departures if t["departed"] >= cutoff],
        matches=matches,
        berths=list(s["berths"].values())[-10:],
        japan=[status("jp/" + str(i)) for i in (-1, 0, 1)],
        historyFailed=sum(f["failed"] for k, f in s["checks"].items() if k.isdigit()),
    )


def update():
    s = read(STORE) if STORE.exists() else dict(events={}, estimates={}, checks={}, berths={})

    started = time.monotonic()

    def collect(key, url, parser):
        status = s["checks"].setdefault(key, {})
        if time.monotonic() - started > 480:
            status["failed"] = True
            return
        try:
            items = parser(fetch(url))
            now = datetime.now(UTC).replace(microsecond=0)
            if key.startswith("jp/"):
                for call, r in items:
                    b = s["berths"].setdefault(
                        call, dict(name=r["name"], prior=r["prior"], planned=None, actual=None)
                    )
                    if (
                        not b["planned"]
                        and r["planned"]
                        and not r["actual"]
                        and datetime.fromisoformat(r["planned"]) > now
                    ):
                        b.update(planned=r["planned"], seen=now.isoformat())
                    if r["actual"] and not b["actual"]:
                        b["actual"] = r["actual"]
            else:
                ingest(s, items, now)
            status.update(checked=now.isoformat(), failed=False, count=len(items))
        except ERRORS as exc:
            status["failed"] = True
            print("::warning::Feed unavailable", key, type(exc).__name__)
        time.sleep(5 if url.startswith(TM) else 0.5)

    for p in [YAMAL, *PORTS]:
        collect(p, TM + "/port/" + p, lambda page, p=p: board(page, p))
    today = datetime.now(UTC).date()
    for imo in sorted(
        FLEET
        | {
            t["imo"]
            for t in movements(s)[0]
            if (today - datetime.fromisoformat(t["departed"]).date()).days <= 60
        }
    ):
        if s["checks"].get(imo, {}).get("checked", "")[:10] != str(today):
            collect(imo, TM + "/vessel/" + imo, lambda page, imo=imo: history(page, imo))
    names = {
        name.upper() for imo, log in s["events"].items() if imo in FLEET for name in log.values()
    }
    for offset in (-1, 0, 1):
        day = datetime.now(JST).date() + offset * DAY
        collect(f"jp/{offset}", schedule(day), lambda page, day=day: yokohama(page, day, names))
    STORE.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n")
    print(len(movements(s)[0]), len(movements(s)[1]), "departures and possible links")


if __name__ == "__main__":
    update()
