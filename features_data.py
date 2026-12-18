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
import re
import shutil
import struct
import sys
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
CACHE = os.path.expanduser("~/workspace/qw-cache")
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


# ---------------------------------------------------------------- weather history
# Source substitution (report prominently): the spec names ACIS for
# station records, but every ACIS request shape from this network
# failed ("bad args" / disconnects). Substitute: NOAA GHCN-Daily bulk
# files via NCEI — the same underlying station archive ACIS serves.
# Normals are the station's own 1991-2020 averages, labelled as such.
# Storm history: NOAA/NCEI Storm Events bulk CSVs, as specced.

GHCN = "https://www.ncei.noaa.gov/pub/data/ghcn/daily"
GHCN_ACCESS = ("https://www.ncei.noaa.gov/data/global-historical-"
               "climatology-network-daily/access")
SWDI = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles"
NOTABLE_STORMS = {
    "Tornado", "Hurricane", "Tropical Storm", "Flash Flood", "Flood",
    "Blizzard", "Winter Storm", "Ice Storm", "Heavy Snow",
    "Extreme Cold/Wind Chill", "Excessive Heat", "Heat", "High Wind",
    "Wildfire", "Storm Surge/Tide", "Coastal Flood", "Debris Flow",
    "Tsunami", "Avalanche",
}


def _hav_km(a_lat, a_lon, b_lat, b_lon):
    p = math.pi / 180.0
    h = (math.sin((b_lat - a_lat) * p / 2) ** 2
         + math.cos(a_lat * p) * math.cos(b_lat * p)
         * math.sin((b_lon - a_lon) * p / 2) ** 2)
    return 12742 * math.asin(math.sqrt(h))


def _fetch_text_cached(url, cache_name, timeout=300):
    path = os.path.join(CACHE, cache_name)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        req = urllib.request.Request(url, headers=UA)
        tmp = path + ".part"
        with urllib.request.urlopen(req, timeout=timeout) as resp, \
                open(tmp, "wb") as fh:
            shutil.copyfileobj(resp, fh, 1 << 20)
        os.replace(tmp, path)
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _damage_value(s):
    if not s:
        return 0.0
    s = s.strip()
    mult = {"K": 1e3, "M": 1e6, "B": 1e9}.get(s[-1:].upper(), 1.0)
    try:
        return float(s.rstrip("KMBkmb")) * mult
    except ValueError:
        return 0.0


def _station_day_stats(csv_text):
    """One station CSV -> {MMDD: [recHighF, yr, recLowF, yr,
    recPrecipIn, yr, normHighF|None, normLowF|None]}."""
    days = {}
    normals = {}  # MMDD -> [sum_tmax_c, n_tmax, sum_tmin_c, n_tmin]
    rdr = csv.reader(io.StringIO(csv_text))
    header = next(rdr, None)
    if not header:
        return days
    idx = {name: i for i, name in enumerate(header)}
    for col in ("DATE", "TMAX", "TMIN", "PRCP"):
        if col not in idx:
            return days
    di, xi, ni, pi = (idx["DATE"], idx["TMAX"], idx["TMIN"],
                      idx["PRCP"])
    for row in rdr:
        if len(row) <= max(di, xi, ni, pi):
            continue
        date = row[di]
        if len(date) != 10:
            continue
        year = int(date[:4])
        mmdd = date[5:7] + date[8:10]

        def num(v):
            v = (v or "").strip()
            try:
                return float(v)
            except ValueError:
                return None
        # GHCN access CSVs carry TMAX/TMIN in tenths of a degree C
        # and PRCP in tenths of a millimetre (the raw .dly units).
        tmax, tmin, prcp = num(row[xi]), num(row[ni]), num(row[pi])
        if tmax is not None:
            tmax /= 10.0
        if tmin is not None:
            tmin /= 10.0
        d = days.setdefault(mmdd, [None] * 6)
        if tmax is not None:
            f = tmax * 9 / 5 + 32
            if d[0] is None or f > d[0]:
                d[0], d[1] = round(f), year
        if tmin is not None:
            f = tmin * 9 / 5 + 32
            if d[2] is None or f < d[2]:
                d[2], d[3] = round(f), year
        if prcp is not None:
            inch = prcp / 254.0
            if d[4] is None or inch > d[4]:
                d[4], d[5] = round(inch, 2), year
        if 1991 <= year <= 2020:
            nz = normals.setdefault(mmdd, [0.0, 0, 0.0, 0])
            if tmax is not None:
                nz[0] += tmax
                nz[1] += 1
            if tmin is not None:
                nz[2] += tmin
                nz[3] += 1
    for mmdd, d in days.items():
        nz = normals.get(mmdd)
        nh = nl = None
        if nz:
            if nz[1] >= 10:
                nh = round(nz[0] / nz[1] * 9 / 5 + 32)
            if nz[3] >= 10:
                nl = round(nz[2] / nz[3] * 9 / 5 + 32)
        d.extend([nh, nl])
    return {k: v for k, v in days.items()
            if v[0] is not None or v[2] is not None}


def build_weather():
    zcta = json.load(open(os.path.join(DATA, "zcta.json"),
                          encoding="utf-8"))["z"]
    zip3_pts = {}
    for z, (lat, lon, _geoid, _county, _st) in zcta.items():
        zip3_pts.setdefault(z[:3], []).append((lat, lon))
    zip3_cent = {p: (sum(x for x, _ in v) / len(v),
                     sum(y for _, y in v) / len(v))
                 for p, v in zip3_pts.items()}
    print(f"  {len(zip3_cent)} ZIP3 areas")

    stations_txt = _fetch_text_cached(f"{GHCN}/ghcnd-stations.txt",
                                      "ghcnd-stations.txt")
    stations = {}
    for line in stations_txt.splitlines():
        if len(line) < 71:
            continue
        sid = line[0:11]
        if not sid.startswith(("US", "AQ", "CQ", "GQ", "VQ", "RQ")):
            continue
        try:
            stations[sid] = {"id": sid, "lat": float(line[12:20]),
                             "lon": float(line[21:30]),
                             "name": line[41:71].strip(),
                             "state": line[38:40].strip()}
        except ValueError:
            continue
    inv_txt = _fetch_text_cached(f"{GHCN}/ghcnd-inventory.txt",
                                 "ghcnd-inventory.txt")
    span = {}  # sid -> element -> [first, last]
    for line in inv_txt.splitlines():
        parts = line.split()
        if len(parts) < 6:
            continue
        sid, el = parts[0], parts[3]
        try:
            first, last = int(parts[4]), int(parts[5])
        except ValueError:
            continue
        cur = span.setdefault(sid, {}).get(el)
        if cur is None:
            span[sid][el] = [first, last]
        else:
            cur[0] = min(cur[0], first)
            cur[1] = max(cur[1], last)

    def qualifies(sid):
        sp = span.get(sid, {})
        for el in ("TMAX", "TMIN", "PRCP"):
            r = sp.get(el)
            if not r or r[1] < 2024 or r[1] - r[0] < 29:
                return False
        return True

    # candidate stations per ZIP3: nearest qualifying within 80 km
    qual = [s for s in stations.values() if qualifies(s["id"])]
    print(f"  {len(qual)} qualifying long-record stations")
    chosen = {}   # zip3 -> station dict
    need = {}     # sid -> station dict
    for p3, (clat, clon) in sorted(zip3_cent.items()):
        best = None
        for s in qual:
            d = _hav_km(clat, clon, s["lat"], s["lon"])
            if d <= 80 and (best is None or d < best[0]):
                best = (d, s)
        if best:
            chosen[p3] = best[1]
            need[best[1]["id"]] = best[1]
    print(f"  {len(chosen)} ZIP3s covered by {len(need)} stations")

    station_days = {}

    def grab(item):
        sid, s = item
        try:
            txt = _fetch_text_cached(f"{GHCN_ACCESS}/{sid}.csv",
                                     f"ghcn-{sid}.csv", timeout=600)
        except Exception as exc:  # noqa: BLE001 - skip and report count
            print(f"  !! {sid} download failed: {exc}", flush=True)
            return sid, None
        return sid, _station_day_stats(txt)

    from concurrent.futures import ThreadPoolExecutor
    done_n = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        for sid, days in pool.map(grab, sorted(need.items())):
            done_n += 1
            if days:
                station_days[sid] = days
            if done_n % 50 == 0:
                print(f"  stations processed {done_n}/{len(need)}",
                      flush=True)

    out = {}
    for p3, s in chosen.items():
        days = station_days.get(s["id"])
        if not days:
            continue
        out[p3] = s["id"]
    stations_out = {}
    for sid, s in need.items():
        days = station_days.get(sid)
        if not days:
            continue
        trimmed = {}
        for md, vals in days.items():
            v = list(vals)
            while v and v[-1] is None:
                v.pop()
            trimmed[md] = v
        stations_out[sid] = {"station": {"id": s["id"], "name": s["name"],
                                         "state": s["state"],
                                         "lat": s["lat"], "lon": s["lon"]},
                             "days": trimmed}
    print(f"  weather records for {len(out)} ZIP3s / "
          f"{len(stations_out)} stations")

    storms = _storm_events()
    asset = {"meta": {
        "source": ("Daily records and 1991-2020 normals computed from "
                   "the named station's own NOAA GHCN-Daily record "
                   "(fetched from NCEI). Storm history: NOAA/NCEI "
                   "Storm Events database, notable event types, "
                   "1990-2024, one most-severe event per county per "
                   "calendar day."),
        "fetched": today_iso()},
        "zip3": out, "stations": stations_out, "storms": storms}
    path = os.path.join(DATA, "wxhistory.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(asset, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"  wrote {path}: {os.path.getsize(path)/1e6:.1f} MB")


def _storm_events():
    listing = _fetch_text_cached(SWDI + "/", "swdi-listing.html")
    files = {}
    for m in re.finditer(
            r"StormEvents_details-ftp_v1\.0_d(\d{4})_c\d+\.csv\.gz",
            listing):
        files.setdefault(int(m.group(1)), m.group(0))
    per_county = {}  # geoid -> MMDD -> (rank, record)
    for year in range(1990, 2025):
        fn = files.get(year)
        if not fn:
            print(f"  storms: no details file for {year}")
            continue
        raw = _fetch_text_cached(f"{SWDI}/{fn}", fn, timeout=600)
        # cached file is gz bytes read as text — re-read as bytes
        path = os.path.join(CACHE, fn)
        with open(path, "rb") as fh:
            blob = fh.read()
        try:
            text = gzip.decompress(blob).decode("utf-8", "replace")
        except Exception:  # noqa: BLE001 - truncated cache: refetch once
            os.remove(path)
            _fetch_text_cached(f"{SWDI}/{fn}", fn, timeout=600)
            with open(path, "rb") as fh:
                blob = fh.read()
            text = gzip.decompress(blob).decode("utf-8", "replace")
        rdr = csv.DictReader(io.StringIO(text))
        kept = 0
        for row in rdr:
            etype = (row.get("EVENT_TYPE") or "").strip()
            if etype not in NOTABLE_STORMS:
                continue
            if (row.get("CZ_TYPE") or "").strip() != "C":
                continue
            if etype == "Thunderstorm Wind":
                try:
                    if float(row.get("MAGNITUDE") or 0) < 75:
                        continue
                except ValueError:
                    continue
            if etype == "Hail":
                try:
                    if float(row.get("MAGNITUDE") or 0) < 2.0:
                        continue
                except ValueError:
                    continue
            try:
                geoid = (f"{int(row['STATE_FIPS']):02d}"
                         f"{int(row['CZ_FIPS']):03d}")
                month = int(row["BEGIN_YEARMONTH"]) % 100
                day = int(row["BEGIN_DAY"])
            except (KeyError, TypeError, ValueError):
                continue
            mmdd = f"{month:02d}{day:02d}"
            deaths = int(row.get("DEATHS_DIRECT") or 0) \
                + int(row.get("DEATHS_INDIRECT") or 0)
            injuries = int(row.get("INJURIES_DIRECT") or 0) \
                + int(row.get("INJURIES_INDIRECT") or 0)
            dmg = _damage_value(row.get("DAMAGE_PROPERTY"))
            mag = (row.get("MAGNITUDE") or "").strip()
            detail = etype
            if mag:
                if etype == "Tornado":
                    # EF scale from Feb 2007; F scale before that
                    scale = "EF" if year >= 2007 else "F"
                    detail += f" ({scale}{mag})"
                elif "Wind" in etype:
                    detail += f" ({mag} mph)"
                elif etype == "Hail":
                    detail += f" ({mag} in)"
                else:
                    detail += f" ({mag})"
            if deaths or injuries:
                detail += f" — {deaths} killed, {injuries} injured"
            elif dmg:
                detail += f" — ${dmg:,.0f} in property damage"
            rank = (deaths, injuries, dmg)
            slot = per_county.setdefault(geoid, {})
            cur = slot.get(mmdd)
            if cur is None or rank > cur[0]:
                slot[mmdd] = (rank, [year, detail])
            kept += 1
        print(f"  storms {year}: kept {kept}")
    return {g: {d: rec for d, (_r, rec) in days.items()}
            for g, days in per_county.items()}


# ---------------------------------------------------------------- shake score
# Inputs (spec formula, published on every county page):
#   hazard  50% — USGS ASCE 7-22 design-maps PGAM (2018 NSHM), risk
#           category II, site class D for every county so counties are
#           comparable; min-max normalised nationally.
#   history 30% — count of M4+ earthquakes within 100 km of the county
#           centroid since 1970 (USGS FDSN); log-scaled before
#           normalising so a few extremely active counties do not
#           flatten the rest (disclosed in the methodology).
#   faults  20% — distance to the nearest mapped Quaternary fault
#           (USGS Qfaults database); inverted so closer scores higher,
#           capped at 500 km.
# A county missing an input is scored on the remaining inputs with the
# weights renormalised, and the page flags "based on N of 3 inputs".

TIGERWEB_COUNTIES = ("https://tigerweb.geo.census.gov/arcgis/rest/"
                     "services/TIGERweb/State_County/MapServer/55/query"
                     "?where=1%3D1&outFields=GEOID,BASENAME,NAME,STATE,"
                     "CENTLAT,CENTLON,INTPTLAT,INTPTLON"
                     "&returnGeometry=false"
                     "&resultRecordCount=4000&f=pjson")
DESIGNMAPS = ("https://earthquake.usgs.gov/ws/designmaps/asce7-22.json"
              "?latitude={lat}&longitude={lon}&riskCategory=II"
              "&siteClass=D")
QFAULTS_ZIP = ("https://earthquake.usgs.gov/static/lfs/nshm/qfaults/"
               "Qfaults_GIS.zip")
STATE_ABBR_BY_FIPS = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA",
    "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL",
    "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN",
    "19": "IA", "20": "KS", "21": "KY", "22": "LA", "23": "ME",
    "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS",
    "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
    "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND",
    "39": "OH", "40": "OK", "41": "OR", "42": "PA", "44": "RI",
    "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT",
    "50": "VT", "51": "VA", "53": "WA", "54": "WV", "55": "WI",
    "56": "WY", "60": "AS", "66": "GU", "69": "MP", "72": "PR",
    "78": "VI",
}


def _county_list():
    raw = _fetch_text_cached(TIGERWEB_COUNTIES, "tigerweb-counties.json",
                             timeout=300)
    data = json.loads(raw)
    out = {}
    for f in data.get("features", []):
        a = f.get("attributes") or {}
        geoid = a.get("GEOID")
        try:
            # The Census internal point (always on the county's land)
            # rather than the geographic centroid — Honolulu County's
            # centroid sits in the Pacific because the county includes
            # the Northwestern Hawaiian Islands chain.
            lat = float(a.get("INTPTLAT") or a["CENTLAT"])
            lon = float(a.get("INTPTLON") or a["CENTLON"])
        except (KeyError, TypeError, ValueError):
            continue
        if not geoid:
            continue
        out[geoid] = {"name": a.get("NAME") or a.get("BASENAME") or geoid,
                      "state": STATE_ABBR_BY_FIPS.get(a.get("STATE"), ""),
                      "lat": lat, "lon": lon}
    return out


def _pgam(geoid, lat, lon):
    cache_name = f"designmaps-{geoid}.json"
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh).get("pgam")
        except Exception:  # noqa: BLE001
            pass
    url = DESIGNMAPS.format(lat=lat, lon=lon)
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            pgam = (data.get("response") or {}).get("data", {}).get("pgam")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"pgam": pgam}, fh)
            return pgam
        except Exception:  # noqa: BLE001
            if attempt == 0:
                time.sleep(2)
    return None


def _m4_events():
    """M4+ events since 1970 across US regions (FDSN, 5-year windows)."""
    events = []
    for label, (a, b, c, d) in _BIGONE_REGIONS:
        for y0 in range(1970, 2026, 5):
            data = _fdsn({"format": "geojson",
                          "starttime": f"{y0}-01-01",
                          "endtime": f"{y0 + 5}-01-01",
                          "minmagnitude": 4, "orderby": "time-asc",
                          "limit": 20000, "minlatitude": a,
                          "maxlatitude": b, "minlongitude": c,
                          "maxlongitude": d},
                         f"shake-m4-{label}-{y0}.json")
            for f in data.get("features", []):
                p = f.get("properties") or {}
                coords = (f.get("geometry") or {}).get(
                    "coordinates") or []
                if len(coords) < 2 or p.get("mag") is None \
                        or p.get("time") is None:
                    continue
                events.append((coords[1], coords[0], p["mag"],
                               p.get("place"), p["time"]))
            time.sleep(0.2)
    print(f"  M4+ events since 1970: {len(events)}")
    return events


def _history_for_counties(counties, events):
    """Per county: count + top-3 largest M4+ within 100 km, via a
    1-degree grid index over the events."""
    grid = {}
    for ev in events:
        key = (math.floor(ev[0]), math.floor(ev[1]))
        grid.setdefault(key, []).append(ev)
    out = {}
    for geoid, c in counties.items():
        lat, lon = c["lat"], c["lon"]
        found = []
        cells = set()
        # 100 km is ~0.9 deg of latitude; scan a generous cell window
        for dla in (-2, -1, 0, 1, 2):
            for dlo in (-3, -2, -1, 0, 1, 2, 3):
                cells.add((math.floor(lat) + dla, math.floor(lon) + dlo))
        for cell in cells:
            for ev in grid.get(cell, ()):  # (lat, lon, mag, place, ms)
                if _hav_km(lat, lon, ev[0], ev[1]) <= 100.0:
                    found.append(ev)
        found.sort(key=lambda e: -e[2])
        top = [{"mag": e[2],
                "year": datetime.fromtimestamp(
                    e[4] / 1000, timezone.utc).year,
                "place": e[3]} for e in found[:3]]
        out[geoid] = {"count": len(found), "top": top}
    return out


def _read_dbf_names(dbf_bytes):
    """fault_name values from a DBF III/IV file, in record order."""
    nrec = int.from_bytes(dbf_bytes[4:8], "little")
    hlen = int.from_bytes(dbf_bytes[8:10], "little")
    rlen = int.from_bytes(dbf_bytes[10:12], "little")
    fields = []
    pos = 32
    while pos + 32 <= hlen and dbf_bytes[pos] != 0x0D:
        name = dbf_bytes[pos:pos + 11].split(b"\x00")[0].decode(
            "ascii", "replace")
        flen = dbf_bytes[pos + 16]
        fields.append((name, flen))
        pos += 32
    idx = None
    off = 1
    for name, flen in fields:
        if name.lower() == "fault_name":
            idx = (off, flen)
            break
        off += flen
    names = []
    if idx is None:
        return names
    off0, flen = idx
    for i in range(nrec):
        rec = dbf_bytes[hlen + i * rlen: hlen + (i + 1) * rlen]
        if len(rec) < off0 + flen:
            names.append("")
            continue
        names.append(rec[off0:off0 + flen].decode("utf-8", "replace")
                     .strip())
    return names


def _read_shp_polylines(shp_bytes):
    """Per-record polyline parts: returns a list aligned with the DBF
    records, each element a list of parts (each part a list of
    (lon, lat) points). Non-polyline records give an empty list so
    record indices stay aligned with the DBF."""
    records = []
    pos = 100
    total = len(shp_bytes)
    while pos + 8 <= total:
        _recno, words = struct.unpack(">2i", shp_bytes[pos:pos + 8])
        rec_len = words * 2
        rec = shp_bytes[pos + 8: pos + 8 + rec_len]
        parts = []
        if len(rec) >= 44:
            stype = struct.unpack("<i", rec[0:4])[0]
            if stype == 3:  # PolyLine
                nparts, npts = struct.unpack("<2i", rec[36:44])
                starts = struct.unpack(f"<{nparts}i",
                                       rec[44:44 + 4 * nparts])
                pts_off = 44 + 4 * nparts
                pts = struct.unpack(
                    f"<{2 * npts}d", rec[pts_off:pts_off + 16 * npts])
                coords = [(pts[2 * i], pts[2 * i + 1])
                          for i in range(npts)]
                for j, s in enumerate(starts):
                    e = starts[j + 1] if j + 1 < len(starts) else npts
                    if e - s >= 2:
                        parts.append(coords[s:e])
        records.append(parts)
        pos += 8 + rec_len
    return records


def _seg_dist_km(plat, plon, a, b):
    """Point-to-segment distance in km, equirectangular approximation
    around the point's latitude."""
    kx = 111.32 * math.cos(math.radians(plat))
    ky = 110.57
    ax, ay = (a[0] - plon) * kx, (a[1] - plat) * ky
    bx, by = (b[0] - plon) * kx, (b[1] - plat) * ky
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.hypot(ax, ay)
    t = max(0.0, min(1.0, -(ax * dx + ay * dy) / L2))
    return math.hypot(ax + t * dx, ay + t * dy)


def _faults_for_counties(counties):
    import zipfile
    zpath = os.path.join(CACHE, "Qfaults_GIS.zip")
    if not os.path.exists(zpath) or os.path.getsize(zpath) == 0:
        req = urllib.request.Request(QFAULTS_ZIP, headers=UA)
        tmp = zpath + ".part"
        with urllib.request.urlopen(req, timeout=600) as resp, \
                open(tmp, "wb") as fh:
            shutil.copyfileobj(resp, fh, 1 << 20)
        os.replace(tmp, zpath)
    with zipfile.ZipFile(zpath) as zf:
        shp_name = next(n for n in zf.namelist()
                        if n.endswith("Qfaults_US_Database.shp"))
        dbf_name = shp_name[:-4] + ".dbf"
        shp_bytes = zf.read(shp_name)
        dbf_bytes = zf.read(dbf_name)
    names = _read_dbf_names(dbf_bytes)
    records = _read_shp_polylines(shp_bytes)
    print(f"  Qfaults: {len(records)} shape records, {len(names)} names")
    # grid index over segments, 1-degree cells
    grid = {}
    for rec_i, parts in enumerate(records):
        fname = names[rec_i] if rec_i < len(names) else ""
        for part in parts:
            for j in range(len(part) - 1):
                a, b = part[j], part[j + 1]
                key = (math.floor((a[1] + b[1]) / 2),
                       math.floor((a[0] + b[0]) / 2))
                grid.setdefault(key, []).append((a, b, fname))
    out = {}
    for geoid, c in counties.items():
        lat, lon = c["lat"], c["lon"]
        best = (None, "")
        for dla in (-3, -2, -1, 0, 1, 2, 3):
            for dlo in (-4, -3, -2, -1, 0, 1, 2, 3, 4):
                for a, b, fname in grid.get(
                        (math.floor(lat) + dla, math.floor(lon) + dlo),
                        ()):
                    d = _seg_dist_km(lat, lon, a, b)
                    if best[0] is None or d < best[0]:
                        best = (d, fname)
        if best[0] is None:
            # Nothing within ~300 km: rescan much wider before
            # declaring the input missing for this county.
            for dla in range(-9, 10):
                for dlo in range(-12, 13):
                    for a, b, fname in grid.get(
                            (math.floor(lat) + dla,
                             math.floor(lon) + dlo), ()):
                        d = _seg_dist_km(lat, lon, a, b)
                        if best[0] is None or d < best[0]:
                            best = (d, fname)
        out[geoid] = {"fault_km": (round(best[0], 1)
                                   if best[0] is not None else None),
                      "fault_name": best[1]}
    return out


def _norm(values, invert=False, cap=None):
    pts = [v for v in values.values() if v is not None]
    if cap is not None:
        pts = [min(v, cap) for v in pts]
    lo, hi = min(pts), max(pts)
    out = {}
    for k, v in values.items():
        if v is None:
            out[k] = None
            continue
        if cap is not None:
            v = min(v, cap)
        s = 0.0 if hi == lo else (v - lo) / (hi - lo) * 100.0
        out[k] = round(100.0 - s if invert else s, 1)
    return out


def build_shake():
    counties = _county_list()
    print(f"  counties: {len(counties)}", flush=True)
    from concurrent.futures import ThreadPoolExecutor

    def grab_pgam(item):
        geoid, c = item
        return geoid, _pgam(geoid, c["lat"], c["lon"])

    pgams = {}
    done_n = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        for geoid, val in pool.map(grab_pgam, sorted(counties.items())):
            pgams[geoid] = val
            done_n += 1
            if done_n % 250 == 0:
                print(f"  design-maps {done_n}/{len(counties)}",
                      flush=True)
    have = sum(1 for v in pgams.values() if v is not None)
    print(f"  PGAM values: {have}/{len(counties)}")
    events = _m4_events()
    hist = _history_for_counties(counties, events)
    faults = _faults_for_counties(counties)

    haz = _norm(pgams)
    his = _norm({g: (math.log1p(hist[g]["count"])
                     if hist[g]["count"] else 0.0) for g in counties})
    flt = _norm({g: faults[g]["fault_km"] for g in counties},
                invert=True, cap=500.0)
    out = {}
    for geoid, c in counties.items():
        parts_in = [(0.50, haz[geoid]), (0.30, his[geoid]),
                    (0.20, flt[geoid])]
        avail = [(w, v) for w, v in parts_in if v is not None]
        wsum = sum(w for w, _ in avail)
        score = (round(sum(w * v for w, v in avail) / wsum, 1)
                 if avail and wsum else None)
        band = None
        if score is not None:
            band = ("Low" if score < 25 else "Moderate" if score < 50
                    else "High" if score < 75 else "Very High")
        out[geoid] = {
            "name": c["name"], "state": c["state"], "lat": c["lat"],
            "lon": c["lon"], "score": score, "band": band,
            "inputs_used": len(avail),
            "pgam": pgams[geoid],
            "hist_count": hist[geoid]["count"], "top": hist[geoid]["top"],
            "fault_km": faults[geoid]["fault_km"],
            "fault_name": faults[geoid]["fault_name"],
            "in_haz": haz[geoid], "in_his": his[geoid],
            "in_flt": flt[geoid]}
    asset = {"meta": {
        "source": ("Hazard: USGS ASCE 7-22 design values service "
                   "(PGAM, 2018 National Seismic Hazard Model), risk "
                   "category II, site class D. History: USGS FDSN "
                   "catalog, magnitude 4+ within 100 km of the county "
                   "internal point, 1970 onward. Faults: USGS "
                   "Quaternary Fault and Fold Database (Qfaults GIS "
                   "compilation) — its mapped surface traces are "
                   "concentrated in the western US, so where no trace "
                   "is mapped within range of a county the fault "
                   "input is excluded for that county and the page "
                   "says so. Counties: US Census Bureau TIGERweb "
                   "(name and internal point)."),
        "fetched": today_iso(),
        "formula": ("Shake Score = 50% hazard + 30% history + 20% "
                    "fault proximity, each input normalised 0-100 "
                    "across US counties (history log-scaled, fault "
                    "distance capped at 500 km and inverted). Missing "
                    "inputs are dropped and the remaining weights "
                    "renormalised.")},
        "counties": out}
    path = os.path.join(DATA, "counties.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(asset, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"  wrote {path}: {len(out)} counties, "
          f"{os.path.getsize(path)/1e6:.1f} MB")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("zcta", "all"):
        print("== zcta ==")
        build_zcta()
    if which in ("bigone", "all"):
        print("== bigone ==")
        build_bigone()
    if which in ("weather", "all"):
        print("== weather ==")
        build_weather()
    if which in ("shake", "all"):
        print("== shake ==")
        build_shake()
    print("done:", which)
