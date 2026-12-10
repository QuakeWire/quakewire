"""One-time history backfill: pull ~13 months of USGS earthquakes into
data/store.json so the search page and watch panel cover a full year.

Uses the collector's own queries (world M4.5+, Americas M2.5+) and its
normaliser, in 30-day windows to stay well under the API's result cap.
Records older than the recent window are stored with page=False: they
are search data (results link to the USGS record), not new site pages.

Idempotent: events already in the store are left untouched, so a second
run is a near no-op. In CI it runs only when data/backfill.pending
exists, and it removes that flag when done (the workflow commits the
removal). Safe to run locally as well.
"""
import os
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FLAG = os.path.join(HERE, "data", "backfill.pending")
WINDOWS = 13  # 13 x 30 days ≈ 390 days of history


def queries(start_iso, end_iso):
    base = collect.USGS_BASE
    return [
        ("world M4.5+", f"{base}?format=geojson&starttime={start_iso}"
                        f"&endtime={end_iso}&minmagnitude=4.5"
                        f"&orderby=time&limit=20000"),
        ("Americas M2.5+", f"{base}?format=geojson&starttime={start_iso}"
                           f"&endtime={end_iso}&minmagnitude=2.5"
                           f"&minlatitude=15&maxlatitude=72"
                           f"&minlongitude=-180&maxlongitude=-55"
                           f"&orderby=time&limit=20000"),
    ]


def main():
    store = collect.load_store()
    now = datetime.now(timezone.utc)
    recent_cutoff = (now - timedelta(days=31)).timestamp() * 1000
    added = 0
    for k in range(WINDOWS, 0, -1):
        start = (now - timedelta(days=30 * k)).strftime("%Y-%m-%d")
        end = (now - timedelta(days=30 * (k - 1))).strftime("%Y-%m-%d")
        for label, url in queries(start, end):
            data = collect.fetch_json(url, accept="application/geo+json")
            feats = data.get("features", [])
            new_here = 0
            for f in feats:
                q = collect.normalise_quake(f)
                if not q["id"] or q["time_ms"] is None:
                    continue
                if q["id"] in store["quakes"]:
                    continue
                if q["time_ms"] < recent_cutoff:
                    q["page"] = False  # history: search-only, no page
                store["quakes"][q["id"]] = q
                new_here += 1
                added += 1
            print(f"  {start}..{end} {label}: {len(feats)} features, "
                  f"{new_here} new")
            time.sleep(0.4)
    collect.save_store(store)
    page_q = sum(1 for q in store["quakes"].values() if q["page"])
    print(f"Backfill done: +{added} records. Store: "
          f"{len(store['quakes'])} quakes ({page_q} with pages).")
    if os.path.exists(FLAG):
        os.remove(FLAG)
        print("Removed data/backfill.pending (one-time job complete).")


if __name__ == "__main__":
    main()
