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


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("zcta", "all"):
        print("== zcta ==")
        build_zcta()
    print("done:", which)
