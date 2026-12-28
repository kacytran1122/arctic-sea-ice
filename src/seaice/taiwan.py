"""TIPC open-data port watch. Kept outside the booking score."""

import json
import re
import subprocess
from datetime import UTC, datetime, timedelta, timezone
from xml.etree import ElementTree as ET

from seaice.feeds import ROOT
from seaice.outlook import read

URL = "https://tpnet.twport.com.tw/IFAWeb/Reports/OpenData/GetOpenData"
FILE = ROOT / "taiwan.json"
TW = timezone(timedelta(hours=8))


def port_time(raw):
    s = raw.replace("上午", "AM").replace("下午", "PM")
    return datetime.strptime(s, "%Y/%m/%d %p %I:%M:%S").replace(tzinfo=TW)


def parse(body, port, kind):
    root = ET.fromstring(body.decode("cp950", errors="replace"))
    if root.find("SHIPS") is None or ("預報" if kind == 5 else "實際進港") not in root.findtext(
        "DESCRIPTION", ""
    ):
        raise ValueError("Invalid port response")
    events = []
    for r in root.iter("SHIP"):
        d = {x.tag: (x.text or "").strip() for x in r}
        if d["PORT"] != port:
            raise ValueError("Unexpected port")
        if (
            d["STATUS"] != "進港"
            or d["SHIP_TYPE"] != "B73"
            or not d["VISA_NO"]
            or not re.fullmatch("[0-9]{7}", d["IMO"])
        ):
            continue
        raw = d["ETA_DT" if kind == 5 else "ACT_PORT_DT"]
        if not raw:
            continue
        origin = d["BEFORE_PORT"]
        events.append(
            dict(
                key=f"{port}-{d['VISA_NO']}-{d['IMO']}",
                port=port,
                imo=d["IMO"],
                name=d["VESSEL_ENAME"],
                origin=origin,
                at=port_time(raw),
                kind=kind,
                sabetta=bool(re.search(r"\b(?:RUSAB|SABETTA)\b", origin, re.I)),
            )
        )
    return events


def merge(calls, events, now):
    for e in events:
        t = e["at"]
        if (e["kind"] == 5 and t <= now) or (e["kind"] == 6 and t > now):
            continue
        c = calls.setdefault(
            e["key"],
            dict(
                port=e["port"], imo=e["imo"], name=e["name"], origins=[], estimates=[], actual=None
            ),
        )
        if e["origin"] and e["origin"] not in [o["name"] for o in c["origins"]]:
            c["origins"].append(dict(name=e["origin"], sabetta=e["sabetta"]))
        if c["actual"]:
            continue
        point = dict(seen=now.isoformat(), time=t.isoformat())
        if e["kind"] == 6:
            c["actual"] = point
            if c["estimates"] and datetime.fromisoformat(c["estimates"][0]["seen"]) >= t:
                c["estimates"] = []
        elif not c["estimates"] or c["estimates"][-1]["time"] != point["time"]:
            c["estimates"].append(point)


def candidates(state):
    out = []
    for c in state["calls"].values():
        flags = {o["sabetta"] for o in c["origins"]}
        if True in flags:
            out.append({**c, "review": False in flags})
    return out


def public():
    state = read(FILE)
    return dict(feeds=state["feeds"], matches=candidates(state))


def update():
    state = read(FILE) if FILE.exists() else dict(calls={}, feeds={})
    for port in ("KHH", "TXG"):
        for kind in (5, 6):
            key = f"{port}-{kind}"
            feed = state["feeds"].setdefault(key, {})
            try:
                body = subprocess.check_output(
                    [
                        "curl",
                        "-fsSL",
                        "--max-time",
                        "20",
                        "--retry",
                        "1",
                        f"{URL}?port={port}&type={kind}",
                    ],
                    timeout=45,
                )
                events = parse(body, port, kind)
                now = datetime.now(UTC).replace(microsecond=0)
                merge(state["calls"], events, now)
                feed.update(checked=now.isoformat(), failed=False, lng=len(events))
            except (
                ValueError,
                KeyError,
                ET.ParseError,
                OSError,
                subprocess.SubprocessError,
            ) as exc:
                feed["failed"] = True
                print("::warning::Taiwan feed unavailable", key, type(exc).__name__)
    FILE.write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    update()
