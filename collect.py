"""Collector: pulls the USGS earthquake and NWS alert feeds into data/store.json.

Phase 1 sources (both free, no API key):
  * USGS FDSN event API  — M4.5+ worldwide and M2.5+ across the Americas
    bounding box (US events are classified in geo.py).
  * api.weather.gov      — all currently active NWS alerts.

Design rules (from the spec):
  * Never invent a number. Fields a feed did not publish stay null and the
    templates omit them.
  * Degrade gracefully: a failed feed keeps the previously stored data and
    records the error in the store metadata instead of aborting the run.
  * NWS alerts are transient: the store's alert set is replaced with the
    currently active set on every successful NWS pull, so expired warnings
    never linger on the site.

Usage: python3 collect.py [--seed-days N] [--lookback-days N]
  First run (empty store) seeds --seed-days of history (default 30).
  Later runs re-pull --lookback-days (default 3) to pick up USGS revisions.
"""
import argparse
import json
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STORE_PATH = os.path.join(HERE, "data", "store.json")
USER_AGENT = "EarthEventsToday/0.1 (automated public-data site; USGS/NWS feeds)"
PRUNE_DAYS = 400  # keep ~13 months so place pages can show 365-day counts

USGS_BASE = "https://earthquake.usgs.gov/fdsnws/event/1/query"
NWS_ALERTS = "https://api.weather.gov/alerts/active"


def fetch_json(url, accept="application/json"):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_store():
    if os.path.exists(STORE_PATH):
        with open(STORE_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    return {"meta": {}, "quakes": {}, "alerts": {}}


def save_store(store):
    os.makedirs(os.path.dirname(STORE_PATH), exist_ok=True)
    tmp = STORE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(store, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, STORE_PATH)


def normalise_quake(feature):
    p = feature.get("properties", {})
    coords = (feature.get("geometry") or {}).get("coordinates") or [None, None, None]
    place = p.get("place")
    state = geo.state_from_place(place)
    if (state is None and not geo.names_foreign_place(place)
            and coords[0] is not None and coords[1] is not None):
        state = geo.state_from_coords(coords[1], coords[0])
    is_us = state is not None
    region = None if is_us else geo.region_from_place(place)
    mag = p.get("mag")
    page = bool(mag is not None and (mag >= 4.5 or (is_us and mag >= 2.5)))
    return {
        "id": feature.get("id"),
        "mag": mag,
        "magType": p.get("magType"),
        "place": place,
        "time_ms": p.get("time"),
        "updated_ms": p.get("updated"),
        "url": p.get("url"),
        "status": p.get("status"),
        "tsunami": p.get("tsunami"),
        "felt": p.get("felt"),
        "sig": p.get("sig"),
        "alert": p.get("alert"),
        "lon": coords[0],
        "lat": coords[1],
        "depth_km": coords[2] if len(coords) > 2 else None,
        "us": is_us,
        "state": state,
        "region": region,
        "page": page,
    }


def collect_usgs(store, start_iso):
    queries = [
        ("world M4.5+", f"{USGS_BASE}?format=geojson&starttime={start_iso}"
                        f"&minmagnitude=4.5&orderby=time&limit=20000"),
        ("Americas M2.5+", f"{USGS_BASE}?format=geojson&starttime={start_iso}"
                           f"&minmagnitude=2.5&minlatitude=15&maxlatitude=72"
                           f"&minlongitude=-180&maxlongitude=-55&orderby=time&limit=20000"),
    ]
    total_new = total_seen = 0
    for label, url in queries:
        data = fetch_json(url, accept="application/geo+json")
        feats = data.get("features", [])
        total_seen += len(feats)
        for f in feats:
            q = normalise_quake(f)
            if not q["id"] or q["time_ms"] is None:
                continue
            if q["id"] not in store["quakes"]:
                total_new += 1
            store["quakes"][q["id"]] = q  # latest revision wins
        print(f"  USGS {label}: {len(feats)} features")
    return total_seen, total_new


def normalise_alert(feature):
    p = feature.get("properties", {})
    params = p.get("parameters") or {}
    keep_params = {}
    for key in ("maxWindGust", "maxHailSize", "tornadoDetection",
                "waterspoutDetection", "flashFloodDetection"):
        if params.get(key):
            keep_params[key] = params[key]
    event = p.get("event") or ""
    severity = p.get("severity")
    page = bool(event.endswith("Warning") and severity in ("Severe", "Extreme"))
    return {
        "id": p.get("id") or feature.get("id"),
        "api_url": feature.get("id"),
        "event": event,
        "severity": severity,
        "certainty": p.get("certainty"),
        "urgency": p.get("urgency"),
        "headline": p.get("headline"),
        "areaDesc": p.get("areaDesc"),
        "description": p.get("description"),
        "instruction": p.get("instruction"),
        "senderName": p.get("senderName"),
        "sent": p.get("sent"),
        "effective": p.get("effective"),
        "expires": p.get("expires"),
        "ends": p.get("ends"),
        "params": keep_params,
        "page": page,
    }


def collect_nws(store):
    url = NWS_ALERTS
    alerts = {}
    pages = 0
    while url and pages < 10:  # follow pagination, capped for safety
        data = fetch_json(url, accept="application/geo+json")
        for f in data.get("features", []):
            a = normalise_alert(f)
            if a["id"]:
                alerts[a["id"]] = a
        url = (data.get("pagination") or {}).get("next")
        pages += 1
    store["alerts"] = alerts  # active set replaces the old one wholesale
    return len(alerts)


def prune(store, now):
    cutoff = (now - timedelta(days=PRUNE_DAYS)).timestamp() * 1000
    before = len(store["quakes"])
    store["quakes"] = {k: q for k, q in store["quakes"].items()
                       if (q.get("time_ms") or 0) >= cutoff}
    return before - len(store["quakes"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed-days", type=int, default=30)
    ap.add_argument("--lookback-days", type=int, default=3)
    args = ap.parse_args()

    store = load_store()
    now = datetime.now(timezone.utc)
    seeded = not store["quakes"]
    days = args.seed_days if seeded else args.lookback_days
    start_iso = (now - timedelta(days=days)).strftime("%Y-%m-%d")
    print(f"Collecting (seed={seeded}, window start {start_iso}) ...")

    meta = store.setdefault("meta", {})
    meta.setdefault("feeds", {})

    try:
        seen, new = collect_usgs(store, start_iso)
        meta["feeds"]["usgs"] = {"ok": True, "at": now.isoformat(),
                                 "features_seen": seen, "new_events": new}
    except Exception as exc:  # keep old data, record the failure
        meta["feeds"]["usgs"] = {"ok": False, "at": now.isoformat(), "error": str(exc)}
        print(f"  USGS FAILED: {exc}")

    try:
        n_alerts = collect_nws(store)
        meta["feeds"]["nws"] = {"ok": True, "at": now.isoformat(), "active_alerts": n_alerts}
        print(f"  NWS: {n_alerts} active alerts")
    except Exception as exc:
        meta["feeds"]["nws"] = {"ok": False, "at": now.isoformat(), "error": str(exc)}
        print(f"  NWS FAILED: {exc}")

    dropped = prune(store, now)
    meta["last_collect"] = now.isoformat()
    save_store(store)
    page_q = sum(1 for q in store["quakes"].values() if q["page"])
    page_a = sum(1 for a in store["alerts"].values() if a["page"])
    print(f"Store: {len(store['quakes'])} quakes ({page_q} with pages), "
          f"{len(store['alerts'])} active alerts ({page_a} major), pruned {dropped}.")


if __name__ == "__main__":
    main()
