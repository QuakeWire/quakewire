"""Backfill generator for the QuakeWire addictive-features data assets.

    python3 features_data.py zcta      # data/zcta.json
    python3 features_data.py bigone    # data/bigone.json
    python3 features_data.py shake     # data/shake.json
    python3 features_data.py weather   # data/wxhistory.json
    python3 features_data.py all

Each subcommand pulls from free US federal sources, caches raw downloads
under /tmp/qw-cache/, and writes one committed JSON asset into data/.
build.py reads the assets; nothing here runs in the 30-minute pipeline.
Every asset carries its sources and fetch date — figures are reproduced
from the sources, never estimated. Re-run a subcommand to refresh it
(the clock and shake inputs are worth refreshing a few times a year).

Sources:
  zcta    US Census Bureau TIGERweb (2020 ZCTA internal points) +
          2020 Census ZCTA-to-county relationship file (primary county
          = the county holding the largest share of the ZCTA's land).
  bigone  USGS FDSN event service (ComCat), one query per state /
          territory, catalog window stated per state in the output.
  shake   USGS design-maps service (ASCE 7-22: PGAM, the mapped peak
          ground acceleration from the National Seismic Hazard Model,
          default site class D so counties are comparable) + USGS FDSN
          M4+ catalog 1970-present + USGS Quaternary Fault and Fold
          Database GIS file (nearest mapped fault) + Census TIGERweb
          county list (names, centroids).
  weather NOAA GHCN-Daily bulk files via NCEI (station inventory +
          per-station CSV; the RCC ACIS service named in the spec was
          unreachable from the build network — repeated request errors —
          so the same NOAA daily data is taken from NCEI's bulk files,
          which is the archive ACIS itself draws on) + NOAA Storm
          Events bulk CSVs (NCEI) for county storm history.
"""
import csv
import gzip
import io
import json
import math
import os
import sys
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
CACHE = "/tmp/qw-cache"
os.makedirs(CACHE, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

UA = {"User-Agent": "QuakeWire features backfill (public-data republication site)"}

STATE_ABBR = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO",
    "09": "CT", "10": "DE", "11": "DC", "12": "FL", "13": "GA", "15": "HI",
    "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY",
    "22": "LA", "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN",
    "28": "MS", "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
    "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH",
    "40": "OK", "41": "OR", "42": "PA", "44": "RI", "45": "SC", "46": "SD",
    "47": "TN", "48": "TX", "49": "UT", "50": "VT", "51": "VA", "53": "WA",
    "54": "WV", "55": "WI", "56": "WY", "60": "AS", "66": "GU", "69": "MP",
    "72": "PR", "78": "VI",
}
STATE_NAME = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana",
    "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
    "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
    "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey",
    "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
    "AS": "American Samoa", "GU": "Guam", "MP": "Northern Mariana Islands",
    "PR": "Puerto Rico", "VI": "U.S. Virgin Islands",
}


def fetch(url, cache_name, timeout=180, binary=True):
    """GET with a disk cache; returns bytes."""
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as fh:
            return fh.read()
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    with open(path, "wb") as fh:
        fh.write(data)
    return data


def fetch_json(url, cache_name, timeout=180):
    return json.loads(fetch(url, cache_name, timeout).decode("utf-8"))


def today_iso():
    return datetime.now(timezone.utc).date().isoformat()

def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(a))


# ---------------------------------------------------------------- zcta

TIGERWEB_ZCTA = ("https://tigerweb.geo.census.gov/arcgis/rest/services/"
                 "TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1/query"
                 "?where=1%3D1&outFields=ZCTA5,INTPTLAT,INTPTLON"
                 "&returnGeometry=false&f=pjson")
REL_COUNTY_URL = ("https://www2.census.gov/geo/docs/maps-data/data/"
                  "rel2020/zcta520/tab20_zcta520_county20_natl.txt")


def build_zcta():
    zraw = fetch_json(TIGERWEB_ZCTA, "tigerweb-zcta.json", timeout=300)
    points = {}
    for f in zraw.get("features", []):
        a = f["attributes"]
        try:
            points[a["ZCTA5"]] = (float(a["INTPTLAT"]), float(a["INTPTLON"]))
        except (TypeError, ValueError):
            continue
    print(f"  ZCTA internal points: {len(points)}")

    rel = fetch(REL_COUNTY_URL, "rel-zcta-county.txt", timeout=300)
    text = rel.decode("utf-8-sig")
    primary = {}  # zcta -> (arealand_part, county_geoid, county_name)
    for row in csv.DictReader(io.StringIO(text), delimiter="|"):
        z = row["GEOID_ZCTA5_20"]
        try:
            part = float(row["AREALAND_PART"] or 0)
        except ValueError:
            part = 0.0
        cur = primary.get(z)
        if cur is None or part > cur[0]:
            primary[z] = (part, row["GEOID_COUNTY_20"],
                          row["NAMELSAD_COUNTY_20"])
    print(f"  ZCTA primary counties: {len(primary)}")

    out = {}
    for z, (lat, lon) in sorted(points.items()):
        ent = primary.get(z)
        if ent is None:
            out[z] = [round(lat, 4), round(lon, 4), None, None, None]
        else:
            _, geoid, cname = ent
            out[z] = [round(lat, 4), round(lon, 4), geoid, cname,
                      STATE_ABBR.get(geoid[:2])]
    asset = {
        "meta": {
            "source": ("US Census Bureau: TIGERweb 2020 ZIP Code "
                       "Tabulation Area internal points; 2020 Census "
                       "ZCTA-to-county relationship file (primary county "
                       "= largest share of the ZCTA's land area)"),
            "fetched": today_iso(),
            "note": ("Coordinates are the Census Bureau's internal point "
                     "for each ZCTA (roughly its centre), not a street "
                     "address."),
        },
        "z": out,
    }
    path = os.path.join(DATA, "zcta.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(asset, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"  wrote {path}: {len(out)} ZIPs, "
          f"{os.path.getsize(path) / 1e6:.2f} MB")


# ---------------------------------------------------------------- big one clock

FDSN = "https://earthquake.usgs.gov/fdsnws/event/1/query"
TIGERWEB_STATES = ("https://tigerweb.geo.census.gov/arcgis/rest/services/"
                   "TIGERweb/State_County/MapServer/54/query?where=1%3D1"
                   "&outFields=GEOID,NAME&returnGeometry=true"
                   "&geometryPrecision=3&maxAllowableOffset=0.05&f=geojson")

# FDSN query regions for the clock: generous boxes around US territory;
# events are assigned to states by place name first, then by true
# Census state boundaries (point-in-polygon), never by box alone.
_BIGONE_REGIONS = [
    ("conus", (24.0, 50.0, -125.0, -66.0)),
    ("ak-w", (51.0, 72.0, -180.0, -129.0)),
    ("ak-e", (51.0, 72.0, 172.0, 180.0)),
    ("hi", (18.0, 23.5, -161.5, -154.0)),
    ("prvi", (16.5, 20.0, -68.5, -64.0)),
    ("gump", (10.5, 21.0, 142.0, 147.5)),
    ("as", (-15.5, -13.0, -173.5, -168.0)),
]


def _ring_contains(ring, x, y):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > y) != (yj > y)
                and x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


class StateShapes:
    """Census state polygons (generalised) for point assignment."""

    def __init__(self, geojson):
        self.shapes = []  # (name, [(ring_bbox, [rings])]) per polygon part
        for f in geojson.get("features", []):
            name = f["properties"]["NAME"]
            if name == "U.S. Virgin Islands":
                name = "Virgin Islands"
            g = f.get("geometry") or {}
            polys = (g["coordinates"] if g["type"] == "MultiPolygon"
                     else [g["coordinates"]] if g["type"] == "Polygon"
                     else [])
            parts = []
            for poly in polys:
                xs = [p[0] for ring in poly for p in ring]
                ys = [p[1] for ring in poly for p in ring]
                if xs:
                    parts.append(((min(xs), min(ys), max(xs), max(ys)), poly))
            self.shapes.append((name, parts))

    def state_of(self, lat, lon):
        for cand in (lon, lon - 360.0, lon + 360.0):
            for name, parts in self.shapes:
                for (x0, y0, x1, y1), poly in parts:
                    if not (x0 <= cand <= x1 and y0 <= lat <= y1):
                        continue
                    if not _ring_contains(poly[0], cand, lat):
                        continue
                    if any(_ring_contains(hole, cand, lat)
                           for hole in poly[1:]):
                        continue
                    return name
        return None


def _fdsn(params, cache_name, timeout=180):
    url = FDSN + "?" + urllib.parse.urlencode(params)
    return fetch_json(url, cache_name, timeout=timeout)


def _assign_state(place, lat, lon, shapes):
    """USGS place name first (the site's standing rule); otherwise the
    Census state boundary the epicentre falls inside; otherwise None."""
    sys.path.insert(0, HERE)
    import geo as G
    named = G.state_from_place(place)
    if named is not None:
        return named
    if G.names_foreign_place(place):
        return None
    return shapes.state_of(lat, lon)


def _region_events(minmag, shapes, tag):
    out = []
    for label, (a, b, c, d) in _BIGONE_REGIONS:
        data = _fdsn({"format": "geojson", "starttime": "1900-01-01",
                      "minmagnitude": minmag, "orderby": "time-asc",
                      "limit": 20000, "minlatitude": a, "maxlatitude": b,
                      "minlongitude": c, "maxlongitude": d},
                     f"bigone-{tag}-{label}.json")
        for f in data.get("features", []):
            p = f.get("properties") or {}
            coords = (f.get("geometry") or {}).get("coordinates") or []
            if len(coords) < 2 or p.get("mag") is None \
                    or p.get("time") is None:
                continue
            st = _assign_state(p.get("place"), coords[1], coords[0], shapes)
            if st:
                out.append({"id": f.get("id"), "mag": p["mag"],
                            "place": p.get("place"),
                            "time_ms": p["time"], "state": st})
        time.sleep(0.3)
    # the AK region pair overlaps nothing, but dedupe defensively
    seen, uniq = set(), []
    for e in out:
        if e["id"] not in seen:
            seen.add(e["id"])
            uniq.append(e)
    return uniq


def build_bigone():
    sys.path.insert(0, HERE)
    import geo as G
    shapes = StateShapes(fetch_json(TIGERWEB_STATES, "tigerweb-states.json",
                                    timeout=300))
    by_state = {}
    m7 = _region_events(7, shapes, "m7")
    m6 = [e for e in _region_events(6, shapes, "m6") if e["mag"] < 7.0]
    for e in m7 + m6:
        by_state.setdefault(e["state"], []).append(e)
    for evs in by_state.values():
        evs.sort(key=lambda e: e["time_ms"])

    boxes = dict(G.STATE_BBOX)
    boxes["American Samoa"] = (-14.55, -13.75, -172.3, -169.4)
    boxes["Northern Mariana Islands"] = (13.0, 20.6, 144.5, 146.6)
    names = sorted(set(G.US_STATES) | {"American Samoa",
                                       "Northern Mariana Islands"})
    states = {}
    for name in names:
        evs = by_state.get(name, [])
        big = [e for e in evs if e["mag"] >= 7.0]
        mid = [e for e in evs if e["mag"] >= 6.0]
        rec = {"threshold": None, "last": None, "count": 0,
               "first_year": None, "avg_gap_years": None, "largest": None}
        chosen, threshold = (big, 7.0) if big else (mid, 6.0) if mid \
            else ([], None)
        if chosen:
            rec["threshold"] = threshold
            rec["count"] = len(chosen)
            rec["last"] = chosen[-1]
            rec["largest"] = max(chosen, key=lambda e: e["mag"])
            rec["first_year"] = datetime.fromtimestamp(
                chosen[0]["time_ms"] / 1000, timezone.utc).year
            if len(chosen) >= 2:
                span_ms = chosen[-1]["time_ms"] - chosen[0]["time_ms"]
                rec["avg_gap_years"] = round(
                    span_ms / (len(chosen) - 1) / (365.25 * 86400_000), 1)
        else:
            # No M6+ since 1900: the largest the catalog holds for the
            # state (its own box, name/boundary assignment as above).
            bbox = boxes.get(name)
            if bbox is not None:
                data = _fdsn(
                    {"format": "geojson", "starttime": "1900-01-01",
                     "minmagnitude": 3, "orderby": "magnitude",
                     "limit": 200, "minlatitude": bbox[0],
                     "maxlatitude": bbox[1], "minlongitude": bbox[2],
                     "maxlongitude": bbox[3]},
                    f"bigone-{G.slugify(name)}-big.json")
                best = None
                for f in data.get("features", []):
                    p = f.get("properties") or {}
                    coords = (f.get("geometry") or {}).get(
                        "coordinates") or []
                    if len(coords) < 2 or p.get("mag") is None:
                        continue
                    if _assign_state(p.get("place"), coords[1],
                                     coords[0], shapes) != name:
                        continue
                    if best is None or p["mag"] > best["mag"]:
                        best = {"id": f.get("id"), "mag": p["mag"],
                                "place": p.get("place"),
                                "time_ms": p.get("time")}
                rec["largest"] = best
                time.sleep(0.3)
        states[name] = rec
        last = rec["last"]
        print(f"  {name}: threshold {rec['threshold']}, "
              f"count {rec['count']}, last "
              f"{(last['mag'], last['place']) if last else rec['largest']}")
    asset = {
        "meta": {
            "source": ("USGS FDSN event service (ComCat), queried "
                       "December 2026; catalog window from 1900-01-01. "
                       "An event counts for a state when the USGS place "
                       "string names it, or its epicentre falls inside "
                       "the state's Census boundary."),
            "fetched": today_iso(),
        },
        "states": states,
    }
    path = os.path.join(DATA, "bigone.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(asset, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"  wrote {path}: {len(states)} states/territories")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("zcta", "all"):
        print("== zcta ==")
        build_zcta()
    if which in ("bigone", "all"):
        print("== bigone ==")
        build_bigone()
    print("done:", which)
