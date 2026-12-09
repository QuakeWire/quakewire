"""Geographic helpers: US state detection, region labels, distances, slugs.

Everything here works only from data the feeds themselves publish
(USGS place strings and coordinates). Nothing is invented: when a place
string names a state we use it; otherwise we fall back to a coarse
bounding-box lookup on the feed's own coordinates, and if that fails the
event simply has no state.
"""
import math
import re
import unicodedata

US_STATES = {
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia",
    "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan",
    "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada",
    "New Hampshire", "New Jersey", "New Mexico", "New York",
    "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
    "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota",
    "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
    "West Virginia", "Wisconsin", "Wyoming",
    # US territories that appear in USGS place strings
    "Puerto Rico", "U.S. Virgin Islands", "Virgin Islands", "Guam",
    "Northern Mariana Islands", "American Samoa",
}

# Coarse bounding boxes (min_lat, max_lat, min_lon, max_lon) — fallback only.
STATE_BBOX = {
    "Alabama": (30.2, 35.0, -88.5, -84.9), "Alaska": (51.2, 71.9, -180.0, -129.9),
    "Arizona": (31.3, 37.0, -114.8, -109.0), "Arkansas": (33.0, 36.5, -94.6, -89.6),
    "California": (32.5, 42.0, -124.4, -114.1), "Colorado": (36.9, 41.0, -109.1, -102.0),
    "Connecticut": (40.9, 42.1, -73.8, -71.8), "Delaware": (38.4, 39.9, -75.8, -75.0),
    "District of Columbia": (38.8, 39.0, -77.1, -76.9), "Florida": (24.4, 31.1, -87.6, -79.9),
    "Georgia": (30.4, 35.0, -85.6, -80.8), "Hawaii": (18.9, 22.3, -160.3, -154.8),
    "Idaho": (41.9, 49.0, -117.3, -111.0), "Illinois": (36.9, 42.5, -91.5, -87.5),
    "Indiana": (37.7, 41.8, -88.1, -84.8), "Iowa": (40.4, 43.5, -96.5, -91.2),
    "Kansas": (36.9, 40.0, -102.1, -94.6), "Kentucky": (36.5, 39.1, -89.6, -81.9),
    "Louisiana": (28.9, 33.1, -94.1, -88.8), "Maine": (43.0, 47.5, -71.1, -66.9),
    "Maryland": (37.9, 39.7, -79.5, -75.0), "Massachusetts": (41.2, 42.9, -73.5, -69.9),
    "Michigan": (41.7, 48.3, -90.4, -82.1), "Minnesota": (43.5, 49.4, -97.2, -89.5),
    "Mississippi": (30.1, 35.0, -91.7, -88.1), "Missouri": (35.9, 40.6, -95.8, -89.1),
    "Montana": (44.3, 49.0, -116.1, -104.0), "Nebraska": (40.0, 43.0, -104.1, -95.3),
    "Nevada": (35.0, 42.0, -120.0, -114.0), "New Hampshire": (42.7, 45.3, -72.6, -70.7),
    "New Jersey": (38.9, 41.4, -75.6, -73.9), "New Mexico": (31.3, 37.0, -109.1, -103.0),
    "New York": (40.5, 45.0, -79.8, -71.9), "North Carolina": (33.8, 36.6, -84.3, -75.4),
    "North Dakota": (45.9, 49.0, -104.1, -96.6), "Ohio": (38.4, 41.9, -84.8, -80.5),
    "Oklahoma": (33.6, 37.0, -103.0, -94.4), "Oregon": (41.9, 46.3, -124.6, -116.5),
    "Pennsylvania": (39.7, 42.3, -80.5, -74.7), "Rhode Island": (41.3, 42.0, -71.9, -71.1),
    "South Carolina": (32.0, 35.2, -83.4, -78.5), "South Dakota": (42.5, 45.9, -104.1, -96.4),
    "Tennessee": (34.9, 36.7, -90.3, -81.6), "Texas": (25.8, 36.5, -106.6, -93.5),
    "Utah": (37.0, 42.0, -114.1, -109.0), "Vermont": (42.7, 45.0, -73.4, -71.5),
    "Virginia": (36.5, 39.5, -83.7, -75.2), "Washington": (45.9, 49.0, -124.7, -116.9),
    "West Virginia": (37.2, 40.6, -82.6, -77.7), "Wisconsin": (42.5, 47.1, -92.9, -86.8),
    "Wyoming": (41.0, 45.0, -111.1, -104.0), "Puerto Rico": (17.9, 18.5, -67.3, -65.6),
    "U.S. Virgin Islands": (17.6, 18.4, -65.1, -64.6), "Guam": (13.2, 13.7, 144.6, 145.0),
}

# Longest names first so "West Virginia" wins over "Virginia".
_STATES_BY_LEN = sorted(US_STATES, key=len, reverse=True)

# Place strings that explicitly name a non-US place. When one of these
# appears (and no US state is named), the bounding-box fallback must NOT
# claim the event as American — border rectangles overlap Canada/Mexico.
FOREIGN_MARKERS = (
    "Canada", "British Columbia", "Yukon", "Alberta", "Saskatchewan",
    "Manitoba", "Ontario", "Quebec", "Newfoundland", "Baja California",
    "Guatemala", "Belize", "Honduras", "El Salvador", "Nicaragua",
    "Costa Rica", "Panama", "Cuba", "Jamaica", "Haiti", "Russia",
    "Siberia", "Kamchatka",
)


def names_foreign_place(place):
    if not place:
        return False
    if any(m in place for m in FOREIGN_MARKERS):
        return True
    # "Mexico" counts as foreign unless it is "New Mexico".
    return bool(re.search(r"(?<!New )Mexico", place))


def slugify(text):
    """URL-safe slug from arbitrary feed text."""
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "unknown"


def state_from_place(place):
    """Return a US state/territory name if the USGS place string names one."""
    if not place:
        return None
    for name in _STATES_BY_LEN:
        if name in place:
            return "U.S. Virgin Islands" if name == "Virgin Islands" else name
    return None


def state_from_coords(lat, lon):
    """Fallback: smallest state bounding box containing the point."""
    best, best_area = None, None
    for name, (a, b, c, d) in STATE_BBOX.items():
        if a <= lat <= b and c <= lon <= d:
            area = (b - a) * (d - c)
            if best_area is None or area < best_area:
                best, best_area = name, area
    return best


def region_from_place(place):
    """Best-effort country/region label from a non-US USGS place string.

    Uses only the feed's own words: the segment after the last comma, or
    the text after the 'NNkm DIR of' prefix when there is no comma.
    """
    if not place:
        return None
    if "," in place:
        tail = place.rsplit(",", 1)[1].strip()
        if tail:
            return tail
    m = re.sub(r"^\d+(?:\.\d+)?\s*km\s+[A-Z]+\s+of\s+", "", place).strip()
    return m or place.strip()


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))
