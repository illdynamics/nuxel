"""Summarize one complete beyond2lte window. Never estimate from powered runs."""

import json
import sys
from statistics import mean


def discharge(samples):
    if any(
        p["battery"]["status"] != "Discharging"
        or p["power"] != {"ac/online": "0", "usb/online": "0", "wireless/online": "0"}
        or p["owner"] != "BATTERYAGEDDON-R1"
        for p in samples
    ):
        return None
    amps = [-int(p["battery"]["current_now"]) for p in samples]
    volts = [int(p["battery"]["voltage_now"]) / 1000 for p in samples]
    if (
        min(amps) < 0
        or max(amps) > 10000
        or mean(amps) <= 0
        or not 2500 <= min(volts) <= max(volts) <= 4700
    ):
        return None
    watts = [i * v / 1000 for i, v in zip(amps, volts)]
    return dict(mean_mA=mean(amps), mean_mW=mean(watts), instantaneous_mW=watts)


def controlled(scenario, a, b, points):
    if scenario not in ("on", "off") or any(s.get("calls") != 0 for s in (a, b)):
        return None
    panel = points[0]["panel"]
    if any(p["panel"] != panel for p in points) or panel["brightness"] is None:
        return None
    if (int(panel["brightness"]) > 0) != (scenario == "on"):
        return None
    for s in (a, b):
        gauge = s["gauge"]
        ma, ua = gauge["current_now"], gauge["batt_current_ua_now"]
        if (
            ma is None
            or ua is None
            or int(ma) >= 0
            or abs(int(ma) - int(ua) / 1000) > max(10, abs(int(ma)) * 0.2)
        ):
            return None
    return discharge(points)


def rows(data):
    return {r[0]: r[1:] for r in map(str.split, data.splitlines()) if r}


def sources(data):
    result = {}
    for line in data.splitlines()[1:]:
        name, *counts = line.rsplit(None, 9)
        key = name
        while key in result:
            key += "#"
        result[key] = counts
    return result


def irq(data):
    n = len(data.splitlines()[0].split())
    return {
        r[0] + " " + r[-1]: sum(map(int, r[1 : n + 1]))
        for r in map(str.split, data.splitlines()[1:])
        if len(r) > n + 1
    }


def summarize(lines):
    first, *middle, last = map(json.loads, lines)
    if "end" not in last:
        raise ValueError("missing final snapshot")
    a, b = first["start"], last["end"]
    points = [p["sample"] for p in middle]
    dt = b["t"] - a["t"]
    interval = first["interval"]
    if (
        dt <= 0
        or len(points) != first["duration"] // interval + 1
        or any(
            abs(y["boot"] - x["boot"] - interval) > interval * 0.1
            for x, y in zip(points, points[1:])
        )
    ):
        raise ValueError("incomplete window, timing gap or suspend")
    x, y = [rows(s["proc"]["stat"]) for s in (a, b)]
    ticks = [int(j) - int(i) for i, j in zip(x["cpu"][:8], y["cpu"][:8])]
    if min(ticks) < 0 or sum(ticks) <= 0:
        raise ValueError("CPU counter discontinuity")

    def rates(left, right, factor=1):
        values = {
            k: round((right[k] - left[k]) * factor / dt, 3)
            for k in left.keys() & right.keys()
            if right[k] > left[k]
        }
        return dict(sorted(values.items(), key=lambda item: -item[1])[:12])

    def delta(k):
        return int(b["devices"][k]) - int(a["devices"][k])

    idle = [k for k in a["devices"] if "/state1/time" in k]
    deep = sum(map(delta, idle)) / (8 * dt * 10000) if len(idle) == 8 else None
    freq = {}
    for key in a["devices"]:
        if key.endswith("/stats/time_in_state"):
            start, end = [rows(s["devices"][key]) for s in (a, b)]
            diffs = {k: int(end[k][0]) - int(start[k][0]) for k in start}
            total = sum(diffs.values())
            if total and min(diffs.values()) >= 0:
                freq[key.split("/")[-3]] = {
                    k: round(100 * v / total, 2) for k, v in diffs.items() if v
                }
    wakes = [sources(s["debug"]["wakeup_sources"] or "") for s in (a, b)]
    events = [
        {k: int(v[1]) for k, v in w.items() if k != "name" and len(v) >= 5}
        for w in wakes
    ]
    return dict(
        seconds=dt,
        cpu_busy_pct=100 * (1 - sum(ticks[3:5]) / sum(ticks)),
        state1_pct=deep,
        frequency_pct=freq,
        intr_s=(int(y["intr"][0]) - int(x["intr"][0])) / dt,
        ctxt_s=(int(y["ctxt"][0]) - int(x["ctxt"][0])) / dt,
        irq_s=rates(*(irq(s["proc"]["interrupts"]) for s in (a, b))),
        processes_one_core_pct=rates(a["processes"], b["processes"], 100 / a["hz"]),
        wake_source_events_s=rates(*events),
        active_at_end=[
            k for k, v in wakes[1].items() if k != "name" and len(v) >= 5 and int(v[4])
        ],
        discharge=controlled(first["scenario"], a, b, points),
    )


if __name__ == "__main__":
    for filename in sys.argv[1:]:
        with open(filename) as f:
            print(json.dumps(summarize(f), indent=2))
