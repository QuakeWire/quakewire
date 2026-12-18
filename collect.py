"""Collector: pulls the USGS earthquake and NWS alert feeds into data/store.json.

Phase 1 sources (both free, no API key):
  * USGS FDSN event API  — M4.5+ worldwide and M2.5+ across the Americas
    bounding box (US events are classified in geo.py).
  * api.weather.gov      — all currently active NWS alerts.

Event detail enrichment: for significant events (see DETAIL_* below) the
collector also fetches the USGS event DETAIL GeoJSON — the URL each
summary feature carries in its `detail` property — and caches the
ShakeMap / PAGER (losspager) / DYFI figures it published in
store["details"], keyed by event id. Cached details are refetched only
when the summary's `updated` timestamp moves, and a per-run fetch cap
keeps the 30-minute rebuild cycle's request volume modest.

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
import csv
import io
import json
import os
import re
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


def fetch_json(url, accept="application/json", timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_text(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def load_store():
    if os.path.exists(STORE_PATH):
        with open(STORE_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    return {"meta": {}, "quakes": {}, "alerts": {}, "details": {}}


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
        "detail": p.get("detail"),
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


# ---------- USGS event detail enrichment (ShakeMap / PAGER / DYFI) ----------
#
# Bound (chosen to keep request volume modest on the 30-minute cycle):
# a detail fetch happens only for events that (a) get their own page —
# detail data is rendered only there — AND (b) clear at least one
# significance bar: USGS significance score >= 250 (the top ~40% of page
# events; the page-event median is ~160), OR >= 25 felt reports (catches
# small but widely felt US quakes whose sig stays low), OR magnitude
# >= 5.0. At most DETAIL_FETCH_LIMIT fetches run per collect pass,
# highest-significance first, so the one-off backlog after deployment
# drains over a few cycles while steady state — new or USGS-revised
# events only, gated by the `updated` timestamp — is a handful per run.
# Each fetch is 1 request for the detail GeoJSON plus, when a DYFI
# product exists, 1 for its cdi_zip.txt by-place file.
DETAIL_SIG_MIN = 250
DETAIL_FELT_MIN = 25
DETAIL_MAG_MIN = 5.0
DETAIL_FETCH_LIMIT = 60
DETAIL_PLACES_TOP = 15   # DYFI by-place rows kept per event (spec cap)  # by-place rows kept per event (most reports first)
DETAIL_TIMEOUT = 30  # seconds per detail request (summary pulls use 120)


def _as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def detail_wanted(q):
    """True when an event qualifies for detail enrichment (bound above)."""
    if not q.get("page"):
        return False
    return ((q.get("sig") or 0) >= DETAIL_SIG_MIN
            or (q.get("felt") or 0) >= DETAIL_FELT_MIN
            or (q.get("mag") or 0) >= DETAIL_MAG_MIN)


def detail_url(q):
    """The USGS detail GeoJSON URL: the summary feed's own `detail`
    property when stored; older store entries predate that field, so
    fall back to the canonical FDSN event query for the event id (the
    exact form the feed itself returns)."""
    if q.get("detail"):
        return q["detail"]
    return ("https://earthquake.usgs.gov/fdsnws/event/1/query"
            f"?eventid={q['id']}&format=geojson")


def _preferred(products, ptype):
    """The preferred entry of a detail product list (highest
    preferredWeight; USGS also lists the preferred one first)."""
    entries = (products or {}).get(ptype) or []
    if not entries:
        return None
    return max(entries, key=lambda e: e.get("preferredWeight") or 0)


def parse_cdi_zip(text):
    """Parse a DYFI cdi_zip.txt by-place file.

    Returns (places, total_rows): places is the top DETAIL_PLACES_TOP
    rows by report count, each {place, zip, cdi, nresp, dist_km} built
    only from columns the file itself carries (ZIP/Location, CDI,
    No. of responses, Hypocentral distance, City, State). Rows are kept
    exactly as published, including any USGS flags them."""
    rows = []
    body = "\n".join(ln for ln in text.splitlines()
                     if ln.strip() and not ln.lstrip().startswith("#"))
    for row in csv.reader(io.StringIO(body)):
        if len(row) < 4:
            continue
        nresp = _as_int(row[2])
        if nresp is None:
            continue
        loc = (row[0] or "").strip()
        city = (row[8] or "").strip() if len(row) > 8 else ""
        state = (row[9] or "").strip() if len(row) > 9 else ""
        if city:
            place = f"{city}, {state}" if state else city
        elif "::" in loc:  # international rows: "Name::Region::Country"
            place = loc.split("::")[0].strip() or loc
        else:
            place = loc
        rows.append({
            "place": place,
            "zip": loc if re.fullmatch(r"\d{5}(-\d{4})?", loc) else None,
            "cdi": _as_float(row[1]),
            "nresp": nresp,
            "dist_km": _as_float(row[3]),
        })
    rows.sort(key=lambda r: (-r["nresp"], -(r["cdi"] or 0)))
    return rows[:DETAIL_PLACES_TOP], len(rows)


def extract_detail(detail, prior):
    """Pull ONLY the published figures out of one detail GeoJSON.

    ShakeMap maximum MMI from the shakemap product's `maxmmi` (the
    detail's top-level `mmi` is the same figure and is the fallback);
    PAGER level from the losspager product's `alertlevel`; DYFI totals
    from the dyfi product (`num-responses`, `maxmmi` = highest reported
    CDI; top-level `cdi` is the fallback). The DYFI by-place table comes
    from the dyfi product's cdi_zip.txt contents file — the one content
    that carries place names with report counts (dyfi_zip.geojson keys
    US rows by ZIP alone). Any fetch/parse failure keeps the prior
    cached by-place data; products an event does not have stay null."""
    props = detail.get("properties") or {}
    products = props.get("products") or {}
    rec = {"shakemap_mmi": None, "pager_alert": None,
           "dyfi_responses": None, "dyfi_max_cdi": None,
           "dyfi_places": None, "dyfi_places_total": None}

    sm = _preferred(products, "shakemap")
    if sm is not None:
        rec["shakemap_mmi"] = _as_float(
            (sm.get("properties") or {}).get("maxmmi"))
    if rec["shakemap_mmi"] is None:
        rec["shakemap_mmi"] = _as_float(props.get("mmi"))

    pager = _preferred(products, "losspager")
    if pager is not None:
        rec["pager_alert"] = (pager.get("properties") or {}).get("alertlevel")

    dyfi = _preferred(products, "dyfi")
    if dyfi is not None:
        dprops = dyfi.get("properties") or {}
        rec["dyfi_responses"] = _as_int(
            dprops.get("num-responses") or dprops.get("numResp"))
        rec["dyfi_max_cdi"] = _as_float(dprops.get("maxmmi"))
        cdi_url = ((dyfi.get("contents") or {}).get("cdi_zip.txt")
                   or {}).get("url")
        if cdi_url:
            try:
                places, total = parse_cdi_zip(
                    fetch_text(cdi_url, timeout=DETAIL_TIMEOUT))
                rec["dyfi_places"] = places
                rec["dyfi_places_total"] = total
            except Exception:  # keep whatever we already had for it
                if prior:
                    rec["dyfi_places"] = prior.get("dyfi_places")
                    rec["dyfi_places_total"] = prior.get("dyfi_places_total")
    if rec["dyfi_responses"] is None:
        rec["dyfi_responses"] = _as_int(props.get("felt"))
    if rec["dyfi_max_cdi"] is None:
        rec["dyfi_max_cdi"] = _as_float(props.get("cdi"))
    return rec


def collect_details(store, now):
    """Fetch + cache detail data for qualifying events whose USGS
    `updated` timestamp has moved since the cached fetch. Failures keep
    the prior cached record and never abort the run; three failures in
    a row end the pass early (the feed is likely unreachable)."""
    details = store.setdefault("details", {})
    cands = []
    for q in store["quakes"].values():
        if not detail_wanted(q):
            continue
        cached = details.get(q["id"])
        if cached is not None and cached.get("updated_ms") == q.get("updated_ms"):
            continue  # unchanged since the cached fetch
        cands.append(q)
    cands.sort(key=lambda q: (-(q.get("sig") or 0), -(q.get("time_ms") or 0)))
    backlog = max(0, len(cands) - DETAIL_FETCH_LIMIT)
    fetched = failed = 0
    streak = 0
    for q in cands[:DETAIL_FETCH_LIMIT]:
        prior = details.get(q["id"])
        try:
            detail = fetch_json(detail_url(q), accept="application/geo+json",
                                timeout=DETAIL_TIMEOUT)
            rec = extract_detail(detail, prior)
        except Exception as exc:
            failed += 1
            streak += 1
            print(f"  detail {q['id']}: FAILED ({exc}); keeping prior data")
            if streak >= 3:
                print("  detail pass stopped after 3 consecutive failures")
                break
            continue
        streak = 0
        rec["updated_ms"] = q.get("updated_ms")
        rec["fetched_at"] = now.isoformat()
        details[q["id"]] = rec
        fetched += 1
    print(f"  USGS details: {fetched} fetched, {failed} failed, "
          f"{backlog} over this run's cap left for later runs, "
          f"{len(details)} cached in total")
    return {"fetched": fetched, "failed": failed, "backlog": backlog,
            "candidates": len(cands), "cached": len(details)}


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
    if "details" in store:  # cached details die with their events
        store["details"] = {k: v for k, v in store["details"].items()
                            if k in store["quakes"]}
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
        dstats = collect_details(store, now)
        meta["feeds"]["usgs_detail"] = {"ok": True, "at": now.isoformat(), **dstats}
    except Exception as exc:  # enrichment is additive; never fail the run
        meta["feeds"]["usgs_detail"] = {"ok": False, "at": now.isoformat(),
                                        "error": str(exc)}
        print(f"  USGS details FAILED: {exc}")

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
          f"{len(store.get('details', {}))} with cached details, "
          f"{len(store['alerts'])} active alerts ({page_a} major), pruned {dropped}.")


if __name__ == "__main__":
    main()
