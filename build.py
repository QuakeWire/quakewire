"""Static site builder: renders data/store.json into dist/.

Page types (Phase 1):
  * Homepage dashboard          /
  * Earthquake event pages      /earthquakes/<usgs-id>/
  * Daily earthquake pages      /earthquakes/<YYYY-MM-DD>/ and /earthquakes/today/
  * Weather alert pages         /alerts/<slug>/  (major active warnings only)
  * Alerts index                /alerts/
  * State place pages           /states/<slug>/
  * Region place pages          /regions/<slug>/
  * Places index                /places/
  * About & sources             /about/
  * sitemap.xml, robots.txt, 404.html

Every figure on every page comes from the stored feed data. Fields a feed
did not publish are omitted, never estimated. Internal links are relative
so the site works from any domain (and straight off disk for inspection).
"""
import json
import os
import shutil
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402
import templates as T  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STORE_PATH = os.path.join(HERE, "data", "store.json")
CONFIG_PATH = os.path.join(HERE, "config.json")
DIST = os.path.join(HERE, "dist")

NOW = datetime.now(timezone.utc)
STAMP = NOW.strftime("%Y-%m-%d %H:%M")
TODAY = NOW.date()

counts = defaultdict(int)
sitemap = []  # (path, lastmod_iso, changefreq)


# ---------- formatting helpers ----------

def dt(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)


def fmt_dt(ms):
    return dt(ms).strftime("%b %-d, %Y, %-I:%M %p UTC") if ms else "—"


def fmt_day(d):
    return d.strftime("%A, %B %-d, %Y")


def ago(ms):
    secs = max(0, int(NOW.timestamp() - ms / 1000))
    if secs < 3600:
        return f"{max(1, secs // 60)} min ago"
    if secs < 86400:
        return f"{secs // 3600} h ago"
    return f"{secs // 86400} d ago"


def mag_str(q):
    return f"{q['mag']:.1f}" if q.get("mag") is not None else "?"


def mag_chip(q):
    m = q.get("mag") or 0
    cls = "mag m6" if m >= 6 else "mag m5" if m >= 5 else "mag m4" if m >= 4 else "mag"
    label = f"M{mag_str(q)}"
    return f'<span class="{cls}">{label}</span>'


def km(x):
    return f"{x:,.0f} km" if x is not None else "—"


# ---------- output helpers ----------

def write(rel, content):
    path = os.path.join(DIST, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


def emit(rel_dir, title, desc, body, kind, lastmod=None, freq="daily",
         head_extra=""):
    """Write one page; rel_dir like 'earthquakes/abc/' ('' for home)."""
    depth = rel_dir.count("/")
    root = "../" * depth
    write(os.path.join(rel_dir, "index.html"),
          T.page(title, desc, root, body, STAMP, head_extra=head_extra))
    sitemap.append((rel_dir, lastmod or TODAY.isoformat(), freq))
    counts[kind] += 1


def quake_rows(quakes, root, limit=None):
    items = []
    for q in quakes[:limit]:
        place = T.esc(q["place"] or "Unknown location")
        if q["page"]:
            place = f'<a href="{root}earthquakes/{q["id"]}/index.html">{place}</a>'
        items.append(
            f'<li>{mag_chip(q)} <strong>{place}</strong><br>'
            f'<span class="small">{fmt_dt(q["time_ms"])} ({ago(q["time_ms"])})'
            f' · depth {km(q["depth_km"])}</span></li>')
    return '<ul class="events">' + "\n".join(items) + "</ul>"


def counts_block(events, windows=(1, 7, 30)):
    now_ms = NOW.timestamp() * 1000
    out = []
    for days in windows:
        n = sum(1 for e in events if now_ms - e["time_ms"] <= days * 86400_000)
        label = "Last 24 hours" if days == 1 else f"Last {days} days"
        out.append(f'<div class="stat"><div class="n">{n}</div><div class="l">{label}</div></div>')
    out.append(f'<div class="stat"><div class="n">{len(events)}</div>'
               f'<div class="l">All in our records</div></div>')
    return '<div class="stats">' + "".join(out) + "</div>"


# ---------- maps and charts (gadgets) ----------
# Maps use the vendored Leaflet library (assets/) with OpenStreetMap
# tiles; charts are inline SVG drawn here at build time. Every figure
# comes from the stored feed data, like everything else on the site.

_map_seq = [0]


def leaflet_head(root):
    return (f'<link rel="stylesheet" href="{root}assets/leaflet.css">\n'
            f'<script src="{root}assets/leaflet.js"></script>')


def _mag_color(m):
    """Magnitude palette (Morgan's design, Dec 2026): green, amber,
    orange, red for M6-M7, purple for M8, black for M9+."""
    if m is None:
        return "#5a6a7f"
    if m >= 9:
        return "#000000"
    if m >= 8:
        return "#7b1fa2"
    if m >= 6:
        return "#d50000"
    if m >= 5:
        return "#ff6d00"
    if m >= 4:
        return "#ffab00"
    return "#00c853"


def vscale():
    """Vertical magnitude axis for the left of every map: M9 at the top
    down to M2 at the bottom, icons at the map circles' true sizes.
    M9 is a black star; M8 is purple; M7 red. No flashing."""
    items = []
    for m in range(9, 1, -1):
        if m == 9:
            icon = ('<svg width="40" height="40" viewBox="0 0 40 40">'
                    '<polygon points="20,1 24.5,13.9 38.1,14.1 27.2,22.4 '
                    '31.2,35.4 20,27.6 8.8,35.4 12.8,22.4 1.9,14.1 '
                    '15.5,13.9" fill="#000000"/></svg>')
        else:
            r = m * 2
            c = _mag_color(m)
            icon = (f'<svg width="{2 * r + 2}" height="{2 * r + 2}" '
                    f'viewBox="0 0 {2 * r + 2} {2 * r + 2}">'
                    f'<circle cx="{r + 1}" cy="{r + 1}" r="{r}" fill="{c}" '
                    f'fill-opacity="0.46" stroke="{c}" '
                    f'stroke-width="1.5"/></svg>')
        items.append(f'<span class="vsitem">{icon}M{m}</span>')
    return '<div class="vscale">' + "".join(items) + '</div>'


def map_card(title, points, center=None, zoom=None, tall=False):
    """points: [{lat, lon, mag, place, href|None, when}]. An interactive
    Leaflet map; without JavaScript it degrades to an OpenStreetMap link."""
    _map_seq[0] += 1
    mid = f"map{_map_seq[0]}"
    data = [[p["lat"], p["lon"], p["mag"], p["place"], p.get("href"),
             p.get("when", "")] for p in points]
    payload = json.dumps(data).replace("</", "<\\/")
    if center is not None and zoom is not None:
        view = f"map.setView([{center[0]:.3f}, {center[1]:.3f}], {zoom});"
    elif len(points) == 1:
        view = (f"map.setView([{points[0]['lat']:.3f}, "
                f"{points[0]['lon']:.3f}], 5);")
    elif points:
        lats = [p["lat"] for p in points]
        lons = [p["lon"] for p in points]
        view = (f"map.fitBounds([[{min(lats):.3f}, {min(lons):.3f}], "
                f"[{max(lats):.3f}, {max(lons):.3f}]], "
                "{padding: [24, 24], maxZoom: 6});")
    else:
        view = "map.setView([20, 0], 2);"
    js = """
(function() {
  var el = document.getElementById("__MID__");
  if (!window.L || !el) { return; }
  el.innerHTML = "";
  var map = L.map(el, {scrollWheelZoom: false});
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    {maxZoom: 12, attribution: "&copy; OpenStreetMap contributors"}).addTo(map);
  __VIEW__
  map.on("focus", function() { map.scrollWheelZoom.enable(); });
  map.on("blur", function() { map.scrollWheelZoom.disable(); });
  function esc(s) { var d = document.createElement("div");
    d.textContent = s || ""; return d.innerHTML; }
  function col(m) { return m >= 9 ? "#000000" : m >= 8 ? "#7b1fa2"
    : m >= 6 ? "#d50000" : m >= 5 ? "#ff6d00"
    : m >= 4 ? "#ffab00" : "#00c853"; }
  var pts = __PAYLOAD__;
  pts.forEach(function(p) {
    var c = L.circleMarker([p[0], p[1]],
      {radius: Math.max(4, Math.min(20, (p[2] || 2) * 2)),
       color: col(p[2]), weight: 1.5, fillColor: col(p[2]), fillOpacity: 0.46});
    var h = "<strong>M" + (p[2] == null ? "?" : p[2].toFixed(1)) + "</strong> "
      + esc(p[3]) + (p[5] ? "<br>" + esc(p[5]) : "");
    if (p[4]) { h += '<br><a href="' + p[4] + '">Details \\u2192</a>'; }
    c.bindPopup(h);
    c.addTo(map);
  });
  window.addEventListener("load", function() {
    setTimeout(function() { map.invalidateSize(); }, 60);
  });
})();
"""
    js = (js.replace("__MID__", mid).replace("__VIEW__", view)
          .replace("__PAYLOAD__", payload))
    cls = "map tall" if tall else "map"
    return f"""
<div class="card"><h2>{T.esc(title)}</h2>
<div class="mapwrap">{vscale()}
<div id="{mid}" class="{cls}"><p class="small" style="padding:10px">The interactive map needs JavaScript — you can also <a href="https://www.openstreetmap.org/#map=3/20/0">browse the map on OpenStreetMap</a>.</p></div></div>
<p class="small">Circles are sized and coloured by magnitude. Map © OpenStreetMap contributors; earthquake data: USGS.</p>
<script>{js}</script></div>
"""


def bar_chart_svg(series, aria):
    """Vertical bars for [(short_label, full_label, value)]."""
    W, H, top_pad, bot_pad, side = 720, 190, 20, 22, 6
    maxv = max((v for _, _, v in series), default=0) or 1
    n = max(1, len(series))
    bw = (W - 2 * side) / n
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="{T.esc(aria)}">']
    peak_i = max(range(len(series)), key=lambda i: series[i][2]) if series else -1
    for i, (short, full, v) in enumerate(series):
        bh = (H - top_pad - bot_pad) * (v / maxv)
        x = side + i * bw
        y = H - bot_pad - bh
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(1.0, bw - 2):.1f}" '
            f'height="{bh:.1f}" fill="#0b5394"><title>{T.esc(full)}: {v}</title></rect>')
        if i == peak_i:
            parts.append(
                f'<text x="{x + bw / 2:.0f}" y="{y - 5:.0f}" font-size="12" '
                f'font-weight="700" text-anchor="middle" fill="#1a2332">{v}</text>')
    parts.append(f'<line x1="{side}" y1="{H - bot_pad}" x2="{W - side}" '
                 f'y2="{H - bot_pad}" stroke="#d8dee7"/>')
    for i in (0, len(series) // 2, len(series) - 1):
        if 0 <= i < len(series):
            parts.append(
                f'<text x="{side + i * bw + bw / 2:.0f}" y="{H - 6}" font-size="11" '
                f'text-anchor="middle" fill="#5a6a7f">{T.esc(series[i][0])}</text>')
    parts.append("</svg>")
    return "".join(parts)


def hbar_chart_svg(rows, aria):
    """Horizontal bars for [(label, value, color)]."""
    W, rowh, label_w, val_w = 720, 30, 118, 64
    H = rowh * len(rows) + 8
    maxv = max((v for _, v, _ in rows), default=0) or 1
    parts = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="{T.esc(aria)}">']
    for i, (lab, v, color) in enumerate(rows):
        y = 4 + i * rowh
        wdt = (W - label_w - val_w) * (v / maxv)
        parts.append(
            f'<text x="{label_w - 8}" y="{y + rowh / 2 + 4:.0f}" font-size="12" '
            f'text-anchor="end" fill="#1a2332">{T.esc(lab)}</text>'
            f'<rect x="{label_w}" y="{y + 4}" width="{max(1.0, wdt):.1f}" '
            f'height="{rowh - 10}" fill="{color}"><title>{T.esc(lab)}: {v}</title></rect>'
            f'<text x="{label_w + wdt + 7:.0f}" y="{y + rowh / 2 + 4:.0f}" '
            f'font-size="12" font-weight="700" fill="#1a2332">{v:,}</text>')
    parts.append("</svg>")
    return "".join(parts)


def daily_series(events, days=30):
    """[(short_label, full_label, count)] for the last `days` UTC days,
    oldest first, today last (partial)."""
    by_day = defaultdict(int)
    for q in events:
        by_day[dt(q["time_ms"]).date()] += 1
    out = []
    for back in range(days - 1, -1, -1):
        d = TODAY - timedelta(days=back)
        out.append((d.strftime("%b %-d"), fmt_day(d), by_day.get(d, 0)))
    return out


# ---------- page builders ----------

def watch_card():
    """The 'Watch my area' panel (homepage). While the page stays open it
    polls the NWS directly and checks our 30-day quake file; settings are
    kept in the visitor's own browser. It is a watch aid, not a warning
    system, and the copy says so."""
    return """
<div class="card watchcard" id="watchcard">
<h2>Watch my area</h2>
<p class="small">While this page stays open, it checks the National Weather
Service and our earthquake records every few minutes. If a severe storm
warning covers your location, or a significant earthquake lands inside your
chosen distance, the panel below turns red and pulses, a pop-up shows the
danger, and — if you tick the chime — it sounds. <strong>Watch only works
while this page is open.</strong> It is not a warning system: for official
warnings use weather.gov or a weather radio.</p>
<div class="searchrow">
<input type="text" id="wq" placeholder="Town, city or ZIP to watch">
<button id="wgo">Set location</button>
<button id="wloc" class="ghost">Use my location</button>
</div>
<div class="searchrow">
<label class="wlab">Earthquakes within <select id="wqr"><option>10</option><option>25</option><option>50</option><option>100</option></select> miles</label>
<label class="wlab">Storm warnings <select id="wsr"><option>10</option><option>25</option><option>50</option><option>100</option></select> miles</label>
<label class="wlab"><input type="checkbox" id="wsound"> Chime on alert</label>
</div>
<div class="searchrow">
<button id="wstart">Start watching</button>
<button id="wsim" class="ghost">Test alert (simulation)</button>
</div>
<p class="small" id="wstatus">Not watching yet — set a location to begin.</p>
<div class="watchalert" id="walert" style="display:none">
<div class="wa-title" id="walert-title"></div>
<p id="walert-body"></p>
<p class="small"><a id="walert-link" href="https://www.weather.gov" target="_blank" rel="noopener">See the official warning</a> · <button id="wstop" class="ghostbtn">Stop this alert</button></p>
</div>
<div class="watchpop" id="wpop" style="display:none">
<div class="wp-head" id="wpop-title"></div>
<p id="wpop-body"></p>
<p class="small">Official source: <a id="wpop-link" href="https://www.weather.gov" target="_blank" rel="noopener">National Weather Service</a></p>
<button id="wpop-close">Close</button>
</div>
</div>
<script>
(function() {
  var $ = function(id) { return document.getElementById(id); };
  var KEY = "quakewire-watch";
  var place = null, watching = false, alertTimer = null, popTimer = null,
      checkTimer = null, AC = null, dataPromise = null;
  var status = $("wstatus");
  function esc(s) { var d = document.createElement("div");
    d.textContent = s || ""; return d.innerHTML; }
  function havMi(a, b, c, d) { var R = 3959, x = (c - a) * Math.PI / 180,
    y = (d - b) * Math.PI / 180;
    var h = Math.sin(x / 2) * Math.sin(x / 2) + Math.cos(a * Math.PI / 180)
      * Math.cos(c * Math.PI / 180) * Math.sin(y / 2) * Math.sin(y / 2);
    return 2 * R * Math.asin(Math.sqrt(h)); }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify({
      place: place, qr: $("wqr").value, sr: $("wsr").value,
      sound: $("wsound").checked, on: watching })); } catch (e) {}
  }
  function chime() {
    if (!$("wsound").checked) { return; }
    try {
      AC = AC || new (window.AudioContext || window.webkitAudioContext)();
      if (AC.state === "suspended") { AC.resume(); }
      var t = AC.currentTime;
      [880, 659].forEach(function(f, i) {
        var o = AC.createOscillator(), g = AC.createGain();
        o.type = "sine"; o.frequency.value = f;
        g.gain.setValueAtTime(0.0001, t + i * 0.35);
        g.gain.exponentialRampToValueAtTime(0.15, t + i * 0.35 + 0.03);
        g.gain.exponentialRampToValueAtTime(0.0001, t + i * 0.35 + 0.3);
        o.connect(g); g.connect(AC.destination);
        o.start(t + i * 0.35); o.stop(t + i * 0.35 + 0.32);
      });
    } catch (e) {}
  }
  document.addEventListener("pointerdown", function() {
    if (AC && AC.state === "suspended") { AC.resume(); }
  });
  function stopAlert() {
    if (alertTimer) { clearInterval(alertTimer); alertTimer = null; }
    if (popTimer) { clearTimeout(popTimer); popTimer = null; }
    $("walert").style.display = "none";
    $("wpop").style.display = "none";
  }
  function showPop(title, body, link) {
    $("wpop-title").textContent = title;
    $("wpop-body").innerHTML = body;
    if (link) { $("wpop-link").href = link; }
    $("wpop").style.display = "";
    popTimer = setTimeout(function() {
      $("wpop").style.display = "none"; }, 9000);
  }
  function trigger(title, body, link) {
    stopAlert();
    $("walert-title").textContent = title;
    $("walert-body").innerHTML = body;
    if (link) { $("walert-link").href = link; }
    $("walert").style.display = "";
    chime();
    setTimeout(function() { showPop(title, body, link); }, 1200);
    alertTimer = setInterval(function() {
      chime(); showPop(title, body, link); }, 35000);
    status.textContent = "Alert active — the pop-up returns every 35 seconds "
      + "while the danger lasts. Stop it with the button on the red panel.";
  }
  function setPlace(lat, lon, label) {
    place = {lat: lat, lon: lon, label: label};
    status.textContent = "Location set: " + label
      + ". Press \\u201cStart watching\\u201d when ready.";
    save();
  }
  function geocodeAny(q) {
    var answered = false;
    function viaOpenMeteo() {
      return fetch("https://geocoding-api.open-meteo.com/v1/search?count=1"
        + "&language=en&format=json&name=" + encodeURIComponent(q))
        .then(function(r) { return r.json(); })
        .then(function(j) {
          answered = true;
          if (j && j.results && j.results.length) {
            var g = j.results[0];
            var label = (g.name || q) + (g.admin1 ? ", " + g.admin1 : "")
              + (g.country_code && g.country_code !== "US" && g.country
                 ? ", " + g.country : "");
            return {lat: g.latitude, lon: g.longitude, label: label};
          }
          return null;
        });
    }
    function viaNominatim() {
      return fetch("https://nominatim.openstreetmap.org/search?format=jsonv2"
        + "&limit=1&q=" + encodeURIComponent(q))
        .then(function(r) { return r.json(); })
        .then(function(j) {
          answered = true;
          if (!j || !j.length) { return null; }
          return {lat: parseFloat(j[0].lat), lon: parseFloat(j[0].lon),
                  label: j[0].display_name.split(",").slice(0, 2).join(",")};
        });
    }
    return viaOpenMeteo()
      .then(function(res) { return res || viaNominatim(); })
      .catch(function() {
        return viaNominatim().catch(function() { return null; });
      })
      .then(function(res) { return {res: res, answered: answered}; });
  }
  function geocode(q) {
    status.textContent = "Looking up " + q + "\\u2026";
    geocodeAny(q).then(function(out) {
      if (out.res) {
        setPlace(out.res.lat, out.res.lon, out.res.label);
      } else if (out.answered) {
        status.textContent = "That place was not found \\u2014 try a nearby "
          + "town or a ZIP code.";
      } else {
        status.textContent = "The place lookup did not answer \\u2014 please "
          + "try again.";
      }
    });
  }
  function getData() {
    if (!dataPromise) {
      dataPromise = fetch("data/quakes-30.json")
        .then(function(r) { return r.json(); })
        .catch(function() { return []; });
    }
    return dataPromise;
  }
  function checkReal() {
    if (!place || !watching) { return; }
    var qr = parseInt($("wqr").value, 10);
    getData().then(function(rows) {
      var near = null, nd = 1e9, nearAny = null, ndAny = 1e9;
      var dayAgo = Date.now() - 24 * 3600 * 1000;
      rows.forEach(function(q) {
        var d = havMi(place.lat, place.lon, q[1], q[2]);
        if (d <= qr) {
          if (d < ndAny) { ndAny = d; nearAny = q; }
          if (q[5] >= dayAgo && d < nd) { nd = d; near = q; }
        }
      });
      fetch("https://api.weather.gov/alerts/active?point="
        + place.lat + "," + place.lon)
        .then(function(r) { return r.json(); })
        .then(function(j) {
          var feats = (j.features || []).filter(function(f) {
            return ["Extreme", "Severe"].indexOf(f.properties.severity) !== -1;
          });
          if (feats.length) {
            var f = feats[0].properties;
            trigger((f.event || "Severe weather").toUpperCase() + " — YOUR AREA",
              esc(f.headline || f.event || "") + "<br><span class='small'>Issued by "
              + esc(f.senderName || "the National Weather Service")
              + ". This is a live warning covering your location.</span>",
              "https://www.weather.gov");
            return;
          }
          if (near) {
            var link = near[6] ? ("earthquakes/" + near[0] + "/index.html")
              : near[7];
            trigger("EARTHQUAKE NEAR YOU — M"
              + (near[3] == null ? "?" : near[3].toFixed(1)),
              esc(near[4]) + " — about " + Math.round(nd) + " miles from "
              + esc(place.label) + ", inside your " + qr
              + "-mile earthquake radius, in the last 24 hours.", link);
            return;
          }
          var note = nearAny ? (" The most recent quake inside your radius was M"
            + (nearAny[3] == null ? "?" : nearAny[3].toFixed(1)) + ", about "
            + Math.round(ndAny) + " miles away.") : "";
          status.textContent = "Watching " + place.label + " — no severe "
            + "warnings covering your location and no significant earthquakes "
            + "inside your radius in the last 24 hours." + note
            + " Checks repeat every few minutes while this page is open.";
        })
        .catch(function() {
          status.textContent = "Watching " + place.label + " — the weather "
            + "service check did not answer just now; it will retry on the "
            + "next cycle.";
        });
    });
  }
  function startWatch() {
    if (!place) { status.textContent = "Set a location first, then start "
      + "watching."; return; }
    watching = true;
    $("wstart").textContent = "Stop watching";
    status.textContent = "Watching " + place.label + " — checking the Weather "
      + "Service and our earthquake records now.";
    checkReal();
    checkTimer = setInterval(checkReal, 5 * 60 * 1000);
    save();
  }
  function stopWatch() {
    watching = false;
    $("wstart").textContent = "Start watching";
    if (checkTimer) { clearInterval(checkTimer); checkTimer = null; }
    stopAlert();
    status.textContent = "Watch stopped. Your settings are kept in this "
      + "browser for next time.";
    save();
  }
  $("wgo").addEventListener("click", function() {
    var q = $("wq").value.trim();
    if (q) { geocode(q); } else { status.textContent = "Type a town, city "
      + "or ZIP first."; }
  });
  $("wloc").addEventListener("click", function() {
    if (!navigator.geolocation) { status.textContent = "This browser does "
      + "not share its location."; return; }
    navigator.geolocation.getCurrentPosition(function(p) {
      setPlace(p.coords.latitude, p.coords.longitude, "your location");
    }, function() { status.textContent = "Location was not shared — type a "
      + "place instead."; });
  });
  $("wstart").addEventListener("click", function() {
    if (watching) { stopWatch(); } else { startWatch(); }
  });
  ["wqr", "wsr", "wsound"].forEach(function(id) {
    $(id).addEventListener("change", save);
  });
  $("wsim").addEventListener("click", function() {
    var sr = parseInt($("wsr").value, 10), qr2 = parseInt($("wqr").value, 10);
    var stormD = 12, quakeD = 18, notes = [];
    if (stormD <= sr) {
      trigger("TORNADO WARNING — SIMULATED",
        "SIMULATED ALERT — not a real warning. A tornado warning centred "
        + "about " + stormD + " miles from your watched location, inside your "
        + sr + "-mile storm radius. In a real alert this panel carries the "
        + "official warning text and expiry.", "https://www.weather.gov");
      return;
    }
    notes.push("the simulated tornado warning (" + stormD + " mi) is outside "
      + "your " + sr + "-mile storm radius, so it did not trigger");
    if (quakeD <= qr2) {
      trigger("EARTHQUAKE NEAR YOU — M5.6 (SIMULATED)",
        "SIMULATED ALERT — not a real earthquake. A magnitude 5.6 quake about "
        + quakeD + " miles from your watched location, inside your " + qr2
        + "-mile earthquake radius. Note: " + notes.join("; ") + ".",
        "https://www.weather.gov");
      return;
    }
    stopAlert();
    status.textContent = "Test ran: " + notes.join("; ") + "; and the simulated "
      + "M5.6 quake (" + quakeD + " mi) is outside your " + qr2
      + "-mile earthquake radius. Nothing triggered — widen a radius and test "
      + "again.";
  });
  $("wstop").addEventListener("click", function() {
    stopAlert();
    status.textContent = "Alert stopped. Watching continues while this page "
      + "stays open.";
  });
  $("wpop-close").addEventListener("click", function() {
    $("wpop").style.display = "none";
  });
  try {
    var saved = JSON.parse(localStorage.getItem(KEY) || "null");
    if (saved) {
      if (saved.qr) { $("wqr").value = saved.qr; }
      if (saved.sr) { $("wsr").value = saved.sr; }
      $("wsound").checked = !!saved.sound;
      if (saved.place) {
        place = saved.place;
        status.textContent = "Location restored: " + place.label + ".";
        if (saved.on) { startWatch(); }
      }
    }
  } catch (e) {}
})();
</script>
"""

ALERT_SEARCH_JS = """<script>
(function() {
  var input = document.getElementById("sq");
  var items = Array.prototype.slice.call(
    document.querySelectorAll("#alist li[data-text]"));
  var count = document.getElementById("scount");
  var empty = document.getElementById("sempty");
  if (!input || !items.length) { return; }
  input.addEventListener("input", function() {
    var q = input.value.trim().toLowerCase(), shown = 0;
    items.forEach(function(li) {
      var hit = !q || li.getAttribute("data-text").indexOf(q) !== -1;
      li.style.display = hit ? "" : "none";
      if (hit) { shown++; }
    });
    count.textContent = q ? ("Showing " + shown + " of " + items.length
      + " major warnings.") : ("Showing all " + items.length
      + " major warnings.");
    empty.style.display = shown ? "none" : "";
  });
})();
</script>"""

def build_home(quakes, alerts, major_alerts):
    root = ""
    page_q = [q for q in quakes if q["page"]]
    today_q = [q for q in page_q if dt(q["time_ms"]).date() == TODAY]
    biggest = max(today_q, key=lambda q: q["mag"], default=None)
    latest = page_q[:20]
    top_today = sorted(today_q, key=lambda q: -q["mag"])[:5]

    stats = (
        '<div class="stats">'
        f'<div class="stat"><div class="n">{len(today_q)}</div>'
        f'<div class="l">Significant earthquakes today (UTC)</div></div>'
        f'<div class="stat"><div class="n">{"M" + mag_str(biggest) if biggest else "—"}</div>'
        f'<div class="l">Largest today</div></div>'
        f'<div class="stat"><div class="n">{len(major_alerts)}</div>'
        f'<div class="l">Major US weather warnings active</div></div>'
        f'<div class="stat"><div class="n">{len(alerts)}</div>'
        f'<div class="l">All active NWS alerts</div></div>'
        "</div>")

    # Map: the last 7 days of significant quakes, largest first.
    now_ms = NOW.timestamp() * 1000
    last7 = sorted((q for q in page_q
                    if q["lat"] is not None
                    and now_ms - q["time_ms"] <= 7 * 86400_000),
                   key=lambda q: -(q["mag"] or 0))[:400]
    home_map = map_card(
        "Earthquakes on the map — last 7 days",
        [{"lat": q["lat"], "lon": q["lon"], "mag": q["mag"],
          "place": q["place"] or "Unknown location",
          "href": f"earthquakes/{q['id']}/index.html",
          "when": fmt_dt(q["time_ms"])} for q in last7],
        center=(22, 8), zoom=2, tall=True)

    # Charts: significant quakes per day, and the M4.5+ magnitude split.
    series = daily_series(page_q, 30)
    total30 = sum(v for _, _, v in series)
    peak = max(series, key=lambda s: s[2])
    day_chart = (
        '<div class="card"><h2>Significant earthquakes per day — last 30 days</h2>'
        + bar_chart_svg(series,
                        f"Bar chart of significant earthquakes per day for the "
                        f"last 30 days. Busiest day {peak[1]} with {peak[2]}.")
        + f'<p class="small">{total30:,} significant earthquakes in the last '
          f'30 days (M4.5+ worldwide, M2.5+ in the US). Busiest day: '
          f'{T.esc(peak[1])} with {peak[2]}. Counts are by UTC day; today '
          f'is partial.</p></div>')
    bands = [("4.5 – 4.9", 4.5, 5.0), ("5.0 – 5.9", 5.0, 6.0),
             ("6.0 – 6.9", 6.0, 7.0), ("7.0 – 7.9", 7.0, 8.0),
             ("8.0 – 8.9", 8.0, 9.0), ("9.0 +", 9.0, 99.0)]
    band_rows = []
    for lab, lo, hi in bands:
        n = sum(1 for q in quakes
                if q["mag"] is not None and lo <= q["mag"] < hi
                and now_ms - q["time_ms"] <= 30 * 86400_000)
        band_rows.append((lab, n, _mag_color(lo)))
    mag_chart = (
        '<div class="card"><h2>Worldwide earthquakes by magnitude — last 30 days</h2>'
        + hbar_chart_svg(band_rows,
                         "Bar chart of worldwide earthquakes of magnitude 4.5 "
                         "and above in the last 30 days, grouped by magnitude.")
        + '<p class="small">All earthquakes of magnitude 4.5 and above '
          'recorded worldwide in the last 30 days, as published by the USGS.</p></div>')

    body = f"""
<h1 class="ptitle">Alerts Today</h1>
<p class="pdate">{fmt_day(TODAY)}</p>
{stats}
{watch_card()}
{home_map}
<div class="card"><h2>Earthquakes near you</h2>
<p class="small">Search a year of significant earthquakes around any place —
nearest first, with distances. We hold M4.5+ worldwide and M2.5+ in the US.</p>
<form class="searchrow" action="search/index.html" method="get">
<input type="text" name="q" placeholder="City, town or ZIP — e.g. Tulsa, OK">
<button>Search</button>
</form>
<p class="small">More options — distance, time range, a results map — on the
<a href="search/index.html">search page</a>.</p></div>
<div class="card"><h2>Latest significant earthquakes</h2>
<p class="small">Earthquakes of magnitude 4.5+ worldwide and 2.5+ in the
United States, newest first, as published by the USGS.</p>
{quake_rows(latest, root)}
<p><a href="{root}earthquakes/today/index.html">All of today's earthquakes →</a></p></div>
"""
    if top_today:
        body += (f'<div class="card"><h2>Biggest earthquakes today</h2>'
                 f'{quake_rows(top_today, root)}</div>')
    body += day_chart + mag_chart
    if major_alerts:
        lis = []
        for a in major_alerts[:10]:
            lis.append(
                f'<li><span class="sev {T.esc(a["severity"])}">{T.esc(a["event"])}</span> — '
                f'{T.esc(a["areaDesc"] or "")}<br><span class="small">'
                f'Expires {T.esc((a["expires"] or "")[:16].replace("T", " "))} · '
                f'{T.esc(a["senderName"] or "")}</span> '
                f'<a href="{root}alerts/{a["slug"]}/index.html">Details →</a></li>')
        body += ('<div class="card"><h2>Major weather warnings in effect</h2>'
                 '<ul class="events">' + "\n".join(lis) + "</ul>"
                 f'<p><a href="{root}alerts/index.html">All major warnings →</a></p></div>')
    body += ('<div class="card"><h2>From the archive — largest earthquakes '
             'in history</h2><div class="feat">'
             '<img src="assets/history/valdivia-1.jpg" alt="Collapsed '
             'buildings in Valdivia, Chile, after the 1960 earthquake">'
             '<p class="small">The magnitude 9.5 Valdivia earthquake of 1960 '
             'is still the largest ever recorded. See the full list — the '
             'biggest earthquakes since 1900, with archive photographs of '
             'the famous ones.</p></div>'
             '<p><a href="history/index.html">Largest earthquakes in '
             'history →</a></p></div>')
    body += T.notice_box()
    emit("", "Earthquakes Today — live earthquakes, storms and alerts | QuakeWire",
         "Live earthquakes (USGS) and major US weather warnings (National Weather "
         "Service), updated automatically from the official feeds.", body, "home",
         freq="hourly", head_extra=leaflet_head(root))


def build_quake_page(q, quakes, root):
    facts = [("Magnitude", f'{mag_str(q)} ({T.esc(q["magType"] or "reported")})'),
             ("Location (as reported by USGS)", T.esc(q["place"] or "—")),
             ("Time", fmt_dt(q["time_ms"])),
             ("Depth", km(q["depth_km"]))]
    if q["lat"] is not None:
        facts.append(("Coordinates", f'{q["lat"]:.3f}, {q["lon"]:.3f} '
                      f'(<a href="https://www.openstreetmap.org/?mlat={q["lat"]}&mlon={q["lon"]}#map=8/{q["lat"]}/{q["lon"]}">view on OpenStreetMap</a>)'))
    if q["status"]:
        facts.append(("USGS review status", T.esc(q["status"])))
    if q["tsunami"] is not None:
        facts.append(("Tsunami flag in USGS feed", "Yes" if q["tsunami"] == 1 else "No"))
    if q["felt"] is not None:
        facts.append(("Felt reports received by USGS", f'{q["felt"]:,}'))
    if q["sig"] is not None:
        facts.append(("USGS significance score", str(q["sig"])))
    if q["alert"]:
        facts.append(("USGS PAGER alert level", T.esc(q["alert"])))
    facts.append(("Data last updated by USGS", fmt_dt(q["updated_ms"])))
    rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in facts)

    # Context layer: nearby events from the collected data only.
    nearby, within150 = [], []
    if q["lat"] is not None:
        for o in quakes:
            if o["id"] == q["id"] or o["lat"] is None:
                continue
            if abs(o["lat"] - q["lat"]) > 5:
                continue
            dlon = abs(o["lon"] - q["lon"])
            if dlon > 180:
                dlon = 360 - dlon
            if dlon > 7:
                continue
            d = geo.haversine_km(q["lat"], q["lon"], o["lat"], o["lon"])
            if d <= 500:
                nearby.append((d, o))
            if d <= 150:
                within150.append(o)
        nearby.sort(key=lambda x: x[0])
    ctx = ""
    if within150:
        big = max(within150, key=lambda o: o["mag"] or 0)
        when = dt(big["time_ms"]).date().isoformat()
        ctx += (f'<p>The largest earthquake within 150 km of this one in our '
                f'collected records is <strong>M{mag_str(big)}</strong> near '
                f'{T.esc(big["place"] or "the same area")} on {when}.</p>')
    if nearby:
        lis = []
        for d, o in nearby[:8]:
            place = T.esc(o["place"] or "Unknown location")
            if o["page"]:
                place = f'<a href="{root}earthquakes/{o["id"]}/index.html">{place}</a>'
            lis.append(f'<li>{mag_chip(o)} <strong>{place}</strong><br>'
                       f'<span class="small">{d:,.0f} km away · {fmt_dt(o["time_ms"])}</span></li>')
        ctx += ('<h2>Other earthquakes near this one</h2>'
                '<ul class="events">' + "\n".join(lis) + "</ul>")

    place_link = ""
    if q["state"]:
        place_link = (f'<p>More: <a href="{root}states/{geo.slugify(q["state"])}/index.html">'
                      f'earthquakes in {T.esc(q["state"])}</a></p>')
    elif q["region"]:
        place_link = (f'<p>More: <a href="{root}regions/{geo.slugify(q["region"])}/index.html">'
                      f'earthquakes in {T.esc(q["region"])}</a></p>')

    quake_map = ""
    if q["lat"] is not None:
        pts = [{"lat": q["lat"], "lon": q["lon"], "mag": q["mag"],
                "place": q["place"] or "Unknown location", "href": None,
                "when": fmt_dt(q["time_ms"])}]
        for _, o in nearby[:8]:
            pts.append({"lat": o["lat"], "lon": o["lon"], "mag": o["mag"],
                        "place": o["place"] or "Unknown location",
                        "href": (f"{root}earthquakes/{o['id']}/index.html"
                                 if o["page"] else None),
                        "when": fmt_dt(o["time_ms"])})
        quake_map = map_card("Where it happened", pts,
                             center=(q["lat"], q["lon"]), zoom=6)

    body = f"""
<h1>{mag_chip(q)} Earthquake — {T.esc(q['place'] or 'Unknown location')}</h1>
{T.notice_box()}
<div class="card"><table>{rows}</table>
<p class="small">Source: <a href="{T.esc(q['url'] or 'https://earthquake.usgs.gov')}">USGS event page</a>.
Data © U.S. Geological Survey, reproduced as published.</p></div>
{quake_map}
<div class="card">{ctx or '<p>No other earthquakes within 500 km appear in our collected records.</p>'}{place_link}</div>
"""
    emit(f'earthquakes/{q["id"]}/',
         f'M{mag_str(q)} earthquake — {q["place"] or "Unknown location"}',
         f'A magnitude {mag_str(q)} earthquake at {q["place"] or "an unreported location"} '
         f'on {fmt_dt(q["time_ms"])}. Facts, depth and nearby earthquakes from the USGS feed.',
         body, "quake_page",
         lastmod=dt(q["updated_ms"]).date().isoformat() if q["updated_ms"] else None,
         freq="weekly",
         head_extra=leaflet_head(root) if quake_map else "")


def build_alert_page(a, root):
    facts = [("Warning type", T.esc(a["event"])),
             ("Severity (NWS)", T.esc(a["severity"] or "—")),
             ("Certainty", T.esc(a["certainty"] or "—")),
             ("Urgency", T.esc(a["urgency"] or "—")),
             ("Issued by", T.esc(a["senderName"] or "National Weather Service")),
             ("Effective", T.esc((a["effective"] or "—").replace("T", " ")[:19])),
             ("Expires", T.esc((a["expires"] or a["ends"] or "—").replace("T", " ")[:19])),
             ("Areas affected", T.esc(a["areaDesc"] or "—"))]
    for k, vals in (a["params"] or {}).items():
        facts.append((T.esc(k), T.esc(", ".join(str(v) for v in vals))))
    rows = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in facts)

    def paras(text):
        if not text:
            return ""
        ps = [p.replace("\n", " ").strip() for p in text.split("\n\n")]
        return "".join(f"<p>{T.esc(p)}</p>" for p in ps if p)

    body = f"""
<h1 class="stormh">{T.BOLT}<span><span class="sev {T.esc(a['severity'])}">{T.esc(a['event'])}</span> — {T.esc(a['areaDesc'] or '')}</span></h1>
{T.notice_box()}
<p><strong>{T.esc(a['headline'] or '')}</strong></p>
<div class="card"><table>{rows}</table></div>
<div class="card"><h2>What the National Weather Service says</h2>
{paras(a['description'])}
{f"<h2>Instructions</h2>{paras(a['instruction'])}" if a['instruction'] else ""}
<p class="small">Source: <a href="{T.esc(a['api_url'] or 'https://www.weather.gov')}">National Weather Service alert record</a>.
Text © National Weather Service (NOAA), reproduced as published.</p></div>
"""
    emit(f'alerts/{a["slug"]}/', f'{a["event"]} — {a["areaDesc"] or "United States"}',
         f'{a["event"]} in effect for {a["areaDesc"] or "parts of the United States"}. '
         f'Official National Weather Service text, areas and expiry.',
         body, "alert_page", freq="hourly")


def build_alerts_index(alerts, major):
    lis = []
    for a in major:
        search_text = T.esc(((a["event"] or "") + " " + (a["areaDesc"] or "")
                             + " " + (a["senderName"] or "")).lower())
        lis.append(
            f'<li data-text="{search_text}"><span class="sev {T.esc(a["severity"])}">{T.esc(a["event"])}</span> — '
            f'<a href="../alerts/{a["slug"]}/index.html">{T.esc(a["areaDesc"] or "—")}</a><br>'
            f'<span class="small">Expires {T.esc((a["expires"] or "")[:16].replace("T", " "))} · '
            f'{T.esc(a["senderName"] or "")}</span></li>')
    body = f"""
<h1 class="stormh c">{T.BOLT}<span>Major US Weather <span class="dim">Warnings</span></span></h1>
<p>The National Weather Service currently lists <strong>{len(alerts)}</strong>
active alerts of all kinds. <strong>{len(major)}</strong> are major warnings
(severity Severe or Extreme) and have their own pages below. This list is
rebuilt from the live feed on every update; expired warnings are removed.</p>
{T.notice_box()}
<div class="card"><h2>Find a warning</h2>
<div class="searchrow">
<input type="text" id="sq" placeholder="Filter by type or place - e.g. Tornado, Texas">
</div>
<p class="small" id="scount">Showing all {len(major)} major warnings.</p>
<ul class="events" id="alist">{''.join(lis) if lis else '<li>No major warnings are in effect right now.</li>'}</ul>
<p class="small" id="sempty" style="display:none">No major warning matches that search right now.</p>
</div>
{ALERT_SEARCH_JS}
"""
    emit("alerts/", "Major weather warnings in effect — National Weather Service",
         "Every major (Severe/Extreme) National Weather Service warning currently "
         "in effect in the United States, with official text and expiry times.",
         body, "alerts_index", freq="hourly")


def build_place(kind, name, events, all_quakes):
    """kind: 'states' or 'regions'. events: this place's stored quakes."""
    root = "../../"
    slug = geo.slugify(name)
    ev_sorted = sorted(events, key=lambda q: -q["time_ms"])
    page_ev = [q for q in ev_sorted if q["page"]]
    largest = max(events, key=lambda q: q["mag"] or 0, default=None)
    map_pts = [{"lat": q["lat"], "lon": q["lon"], "mag": q["mag"],
                "place": q["place"] or "Unknown location",
                "href": f"{root}earthquakes/{q['id']}/index.html",
                "when": fmt_dt(q["time_ms"])}
               for q in page_ev[:60] if q["lat"] is not None]
    place_map = (map_card(f"Recent earthquakes in {name} — map", map_pts)
                 if len(map_pts) >= 2 else "")
    series = daily_series(events, 30)
    total30 = sum(v for _, _, v in series)
    place_chart = ""
    if total30 >= 10:
        peak = max(series, key=lambda s: s[2])
        place_chart = (
            f'<div class="card"><h2>Earthquakes per day in {T.esc(name)} — last 30 days</h2>'
            + bar_chart_svg(series,
                            f"Bar chart of earthquakes per day in {name} for "
                            f"the last 30 days. Busiest day {peak[1]} with {peak[2]}.")
            + f'<p class="small">{total30:,} earthquakes in our records for '
              f'{T.esc(name)} in the last 30 days. Busiest day: '
              f'{T.esc(peak[1])} with {peak[2]}. Counts are by UTC day; '
              f'today is partial.</p></div>')
    body = f"""
<h1>Earthquakes in {T.esc(name)}</h1>
<p class="small">Earthquakes recorded by the USGS in our collected records
(M4.5+ worldwide, M2.5+ in the United States), newest first.</p>
{counts_block(events)}
{place_map}
"""
    if largest:
        lp = T.esc(largest["place"] or name)
        if largest["page"]:
            lp = f'<a href="{root}earthquakes/{largest["id"]}/index.html">{lp}</a>'
        body += (f'<div class="card"><h2>Largest in our records</h2>'
                 f'<p>{mag_chip(largest)} <strong>{lp}</strong> — '
                 f'{fmt_dt(largest["time_ms"])}</p></div>')
    body += place_chart
    body += (f'<div class="card"><h2>Recent earthquakes</h2>'
             f'{quake_rows(page_ev, root, limit=25)}</div>')
    emit(f"{kind}/{slug}/", f"Earthquakes in {name} — recent activity and largest recorded",
         f"Recent earthquakes in {name} from USGS data: counts for the last 24 hours, "
         f"7 and 30 days, the largest in our records, and the latest events.",
         body, f"{kind}_page",
         head_extra=leaflet_head(root) if place_map else "")


def build_places_index(states, regions):
    def lst(pairs, kind):
        lis = [f'<li><a href="../{kind}/{geo.slugify(n)}/index.html">{T.esc(n)}</a> '
               f'<span class="small">— {c} in our records</span></li>' for n, c in pairs]
        return '<ul class="events">' + "\n".join(lis) + "</ul>"
    body = f"""
<h1 class="ptitle">Places</h1>
<div class="card"><h2>US states &amp; territories</h2>{lst(states, 'states')}</div>
<div class="card"><h2>Countries &amp; regions</h2>{lst(regions, 'regions')}</div>
"""
    emit("places/", "Earthquakes by place — states, countries and regions",
         "Earthquake activity by US state and by country or region, from USGS data.",
         body, "places_index")


def build_daily(quakes):
    by_day = defaultdict(list)
    for q in quakes:
        if q["page"]:
            by_day[dt(q["time_ms"]).date()].append(q)
    for day in sorted(by_day):
        ev = sorted(by_day[day], key=lambda q: -q["time_ms"])
        biggest = max(ev, key=lambda q: q["mag"])
        is_today = day == TODAY
        title = (f"Earthquakes Today — {fmt_day(day)}" if is_today
                 else f"Earthquakes on {fmt_day(day)}")
        if is_today:
            h1_html = ('<h1 class="ptitle">Earthquakes Today</h1>\n'
                       f'<p class="pdate">{fmt_day(day)}</p>')
        else:
            h1_html = f'<h1>{T.esc(title)}</h1>'
        body = f"""
{h1_html}
<p><strong>{len(ev)}</strong> significant earthquakes were recorded by the
USGS on this date (UTC). The largest was <strong>M{mag_str(biggest)}</strong>
near {T.esc(biggest['place'] or 'an unreported location')}.</p>
<div class="card">{quake_rows(ev, '../../')}</div>
"""
        emit(f"earthquakes/{day.isoformat()}/", title,
             f"All significant earthquakes recorded by the USGS on {fmt_day(day)}: "
             f"{len(ev)} events, largest M{mag_str(biggest)}.",
             body, "daily_page", lastmod=day.isoformat(), freq="monthly")
        if is_today:
            emit("earthquakes/today/", title,
                 f"Earthquakes today, {fmt_day(day)}: {len(ev)} significant events "
                 f"recorded by the USGS so far, largest M{mag_str(biggest)}.",
                 body, "daily_page", freq="hourly")
    # archive index
    lis = [f'<li><a href="../earthquakes/{d.isoformat()}/index.html">{fmt_day(d)}</a> '
           f'<span class="small">— {len(by_day[d])} significant earthquakes</span></li>'
           for d in sorted(by_day, reverse=True)]
    emit("earthquakes/", "Earthquake archive by day",
         "Daily archives of significant earthquakes recorded by the USGS.",
         "<h1>Earthquakes by day</h1><div class=\"card\"><ul class=\"events\">"
         + "\n".join(lis) + "</ul></div>", "daily_index")


def build_search_and_data(quakes, state_names, region_names):
    """The /search/ page plus the JSON datasets behind it and the homepage
    watch panel. Datasets hold the significant set — M4.5+ worldwide,
    M2.5+ in the US — selected by the rule itself rather than the page
    flag, because backfilled history is search-only (page=False) and
    links out to the USGS record instead of a local page."""
    root = "../"
    now_ms = NOW.timestamp() * 1000
    sig = [q for q in quakes
           if q["lat"] is not None and q["mag"] is not None
           and (q["mag"] >= 4.5 or (q["us"] and q["mag"] >= 2.5))]

    def rows(days):
        return [[q["id"], q["lat"], q["lon"], q["mag"], q["place"],
                 q["time_ms"], 1 if q["page"] else 0, q["url"]]
                for q in sig if now_ms - q["time_ms"] <= days * 86400_000]

    write("data/quakes-30.json", json.dumps(rows(30), ensure_ascii=False,
                                            separators=(",", ":")))
    write("data/quakes-365.json", json.dumps(rows(365), ensure_ascii=False,
                                             separators=(",", ":")))

    links = []
    for name in state_names:
        links.append(f'<a href="{root}states/{geo.slugify(name)}/index.html">'
                     f'{T.esc(name)}</a>')
    for name in region_names:
        links.append(f'<a href="{root}regions/{geo.slugify(name)}/index.html">'
                     f'{T.esc(name)}</a>')
    places_html = " · ".join(links)

    body = """
<h1 class="ptitle">Earthquake Search</h1>
<p>Find the significant earthquakes in our records around any place —
nearest first, with distances. Our records hold about a year of
earthquakes: magnitude 4.5 and above worldwide, and 2.5 and above in the
United States. Recent events link to their page here; older history
links to the original USGS record. This is a search of our collected
records, not of all earthquake history.</p>
<div class="card">
<div class="searchrow">
<input type="text" id="sq" placeholder="City, town or ZIP — e.g. Tulsa, OK">
<button id="sgo">Search</button>
<button id="sloc" class="ghost">Use my location</button>
</div>
<div class="searchrow">
<label class="wlab">Within <select id="sradius"><option>25</option><option>50</option><option selected>100</option><option>250</option></select> miles</label>
<label class="wlab">Last <select id="sdays"><option>30</option><option>90</option><option>180</option><option selected>365</option></select> days</label>
</div>
<p class="small" id="sstatus">Type a place to begin.</p>
<div id="smapwrap"><div class="mapwrap">__VSCALE__<div id="smap" class="map tall"></div></div>
<p class="small">Circles are sized and coloured by magnitude. Map © OpenStreetMap contributors; earthquake data: USGS.</p></div>
<div id="sresults"></div>
</div>
<div class="card"><h2>Browse by place</h2>
<p class="small">__PLACES__</p></div>
<script>
(function() {
  var $ = function(id) { return document.getElementById(id); };
  var status = $("sstatus"), cache = {}, map = null, layer = null;
  function esc(s) { var d = document.createElement("div");
    d.textContent = s || ""; return d.innerHTML; }
  function havMi(a, b, c, d) { var R = 3959, x = (c - a) * Math.PI / 180,
    y = (d - b) * Math.PI / 180;
    var h = Math.sin(x / 2) * Math.sin(x / 2) + Math.cos(a * Math.PI / 180)
      * Math.cos(c * Math.PI / 180) * Math.sin(y / 2) * Math.sin(y / 2);
    return 2 * R * Math.asin(Math.sqrt(h)); }
  function col(m) { return m >= 9 ? "#000000" : m >= 8 ? "#7b1fa2"
    : m >= 6 ? "#d50000" : m >= 5 ? "#ff6d00"
    : m >= 4 ? "#ffab00" : "#00c853"; }
  function fmtT(ms) { return new Date(ms).toISOString().replace("T", " ")
    .slice(0, 16) + " UTC"; }
  function load(days) {
    var key = days <= 30 ? "30" : "365";
    if (!cache[key]) {
      cache[key] = fetch("../data/quakes-" + key + ".json")
        .then(function(r) { return r.json(); })
        .catch(function() { return []; });
    }
    return cache[key];
  }
  function initMap() {
    if (!window.L || map) { return; }
    map = L.map("smap", {scrollWheelZoom: false}).setView([30, 10], 2);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
      {maxZoom: 12, attribution: "&copy; OpenStreetMap contributors"})
      .addTo(map);
    map.on("focus", function() { map.scrollWheelZoom.enable(); });
    map.on("blur", function() { map.scrollWheelZoom.disable(); });
    layer = L.layerGroup().addTo(map);
    window.addEventListener("resize", function() {
      if (map) { map.invalidateSize(); }
    });
  }
  function drawMap(lat, lon, radius, label, hits) {
    initMap();
    if (!map) { return; }
    map.invalidateSize();
    layer.clearLayers();
    var circle = L.circle([lat, lon], {radius: radius * 1609.34,
      color: "#1758a6", weight: 1, fillOpacity: 0.04}).addTo(layer);
    L.circleMarker([lat, lon], {radius: 5, color: "#1758a6",
      fillColor: "#1758a6", fillOpacity: 0.9}).addTo(layer)
      .bindPopup(esc(label));
    hits.slice(0, 100).forEach(function(h) {
      var q = h[1];
      L.circleMarker([q[1], q[2]],
        {radius: Math.max(4, Math.min(20, (q[3] || 2) * 2)),
         color: col(q[3]), weight: 1.5, fillColor: col(q[3]),
         fillOpacity: 0.46}).addTo(layer)
        .bindPopup("<strong>M" + (q[3] == null ? "?" : q[3].toFixed(1))
          + "</strong> " + esc(q[4]) + "<br>" + fmtT(q[5]));
    });
    map.fitBounds(circle.getBounds(), {padding: [16, 16]});
    setTimeout(function() { map.invalidateSize(); }, 350);
  }
  function run(lat, lon, label) {
    var radius = parseInt($("sradius").value, 10);
    var days = parseInt($("sdays").value, 10);
    status.textContent = "Searching\\u2026";
    load(days).then(function(rows) {
      var cutoff = Date.now() - days * 86400 * 1000;
      var hits = [];
      rows.forEach(function(q) {
        if (q[5] < cutoff) { return; }
        var d = havMi(lat, lon, q[1], q[2]);
        if (d <= radius) { hits.push([d, q]); }
      });
      hits.sort(function(a, b) { return a[0] - b[0]; });
      status.textContent = hits.length
        ? (hits.length + " significant earthquake" + (hits.length === 1 ? "" : "s")
           + " within " + radius + " miles of " + label + " in the last "
           + days + " days.")
        : ("No significant earthquakes in our records within " + radius
           + " miles of " + label + " in the last " + days + " days.");
      var html = "";
      if (hits.length) {
        html = '<ul class="events">';
        hits.slice(0, 15).forEach(function(h) {
          var q = h[1];
          var link = q[6] ? ('<a href="../earthquakes/' + q[0]
              + '/index.html">Details \\u2192</a>')
            : ('<a href="' + esc(q[7] || "https://earthquake.usgs.gov")
               + '">USGS record \\u2192</a>');
          html += "<li><strong>M" + (q[3] == null ? "?" : q[3].toFixed(1))
            + "</strong> " + esc(q[4]) + "<br><span class=\\"small\\">about "
            + Math.round(h[0]) + " miles away · " + fmtT(q[5]) + "</span> "
            + link + "</li>";
        });
        html += "</ul>";
        if (hits.length > 15) {
          html += '<p class="small">Showing the 15 nearest of '
            + hits.length + ".</p>";
        }
      }
      $("sresults").innerHTML = html;
      if (window.L) {
        drawMap(lat, lon, radius, label, hits);
      }
    });
  }
  function geocodeAny(q) {
    var answered = false;
    function viaOpenMeteo() {
      return fetch("https://geocoding-api.open-meteo.com/v1/search?count=1"
        + "&language=en&format=json&name=" + encodeURIComponent(q))
        .then(function(r) { return r.json(); })
        .then(function(j) {
          answered = true;
          if (j && j.results && j.results.length) {
            var g = j.results[0];
            var label = (g.name || q) + (g.admin1 ? ", " + g.admin1 : "")
              + (g.country_code && g.country_code !== "US" && g.country
                 ? ", " + g.country : "");
            return {lat: g.latitude, lon: g.longitude, label: label};
          }
          return null;
        });
    }
    function viaNominatim() {
      return fetch("https://nominatim.openstreetmap.org/search?format=jsonv2"
        + "&limit=1&q=" + encodeURIComponent(q))
        .then(function(r) { return r.json(); })
        .then(function(j) {
          answered = true;
          if (!j || !j.length) { return null; }
          return {lat: parseFloat(j[0].lat), lon: parseFloat(j[0].lon),
                  label: j[0].display_name.split(",").slice(0, 2).join(",")};
        });
    }
    return viaOpenMeteo()
      .then(function(res) { return res || viaNominatim(); })
      .catch(function() {
        return viaNominatim().catch(function() { return null; });
      })
      .then(function(res) { return {res: res, answered: answered}; });
  }
  function geocode(q) {
    status.textContent = "Looking up " + q + "\\u2026";
    geocodeAny(q).then(function(out) {
      if (out.res) {
        run(out.res.lat, out.res.lon, out.res.label);
      } else if (out.answered) {
        status.textContent = "That place was not found \\u2014 try a nearby "
          + "town or a ZIP code.";
      } else {
        status.textContent = "The place lookup did not answer \\u2014 please "
          + "try again.";
      }
    });
  }
  $("sgo").addEventListener("click", function() {
    var q = $("sq").value.trim();
    if (q) { geocode(q); } else { status.textContent = "Type a place first."; }
  });
  $("sq").addEventListener("keydown", function(e) {
    if (e.key === "Enter") { $("sgo").click(); }
  });
  $("sloc").addEventListener("click", function() {
    if (!navigator.geolocation) { status.textContent = "This browser does "
      + "not share its location."; return; }
    navigator.geolocation.getCurrentPosition(function(p) {
      run(p.coords.latitude, p.coords.longitude, "your location");
    }, function() { status.textContent = "Location was not shared — type a "
      + "place instead."; });
  });
  ["sradius", "sdays"].forEach(function(id) {
    $(id).addEventListener("change", function() {
      var q = $("sq").value.trim();
      if (q) { geocode(q); }
    });
  });
  var params = new URLSearchParams(location.search);
  if (params.get("q")) {
    $("sq").value = params.get("q");
    geocode(params.get("q"));
  }
  initMap();
})();
</script>
"""
    body = body.replace("__VSCALE__", vscale()).replace("__PLACES__", places_html)
    emit("search/", "Earthquake search — find earthquakes near any place | QuakeWire",
         "Search a year of significant earthquakes (USGS) around any city, town "
         "or ZIP code: nearest first, with distances and a map.",
         body, "search", freq="daily", head_extra=leaflet_head(root))


def _hist_fig(p, root):
    return (f'<figure class="histfig"><img src="{root}assets/history/'
            f'{p["file"]}" alt="{T.esc(p["alt"])}" loading="lazy">'
            f'<figcaption>{T.esc(p["caption"])} <span class="small">'
            f'{T.esc(p["credit"])}</span></figcaption></figure>')


def build_history():
    """The /history/ section: a hub listing the largest earthquakes since
    1900 (the USGS top 20, plus the 2025 Kamchatka M8.8) and one page per
    earthquake, with public-domain archive photographs where they exist.
    All content comes from history_data.py — USGS/NOAA figures only."""
    import history_data as HD
    root = "../../"
    for h in HD.QUAKES:
        pts = [{"lat": h["lat"], "lon": h["lon"], "mag": h["mag"],
                "place": h["place_label"], "href": None,
                "when": h["date_label"]}]
        rows = "\n".join(
            f'<tr><th scope="row">{T.esc(k)}</th><td>{T.esc(v)}</td></tr>'
            for k, v in h["facts"])
        paras = "\n".join(f"<p>{p}</p>" for p in h["paras"])
        photos = "\n".join(_hist_fig(p, root) for p in h["photos"])
        body = f"""
<h1 class="ptitle">M{h["mag"]:.1f} — {T.esc(h["place_label"])}</h1>
<p class="pdate">{T.esc(h["date_label"])} · {T.esc(h["aka"])}</p>
{map_card("Epicenter", pts)}
<div class="card"><table>{rows}</table></div>
{paras}
{photos}
<p class="small">Sources: {T.esc(h["sources"])}</p>
<p><a href="../index.html">← Largest earthquakes in history</a></p>
{T.notice_box()}
"""
        emit(f'history/{h["slug"]}/',
             f'M{h["mag"]:.1f} {h["event_name"]} ({h["date_iso"][:4]}) | '
             f'QuakeWire',
             h["desc"], body, "history_page", lastmod=h["date_iso"],
             freq="yearly", head_extra=leaflet_head(root))
    # --- hub ---
    rows = []
    for h in HD.QUAKES:
        if h.get("rank") is None and h["slug"] != "kamchatka-russia-2025":
            continue
        rank = h["rank"] if h.get("rank") else "—"
        rows.append(
            f'<tr><td>{rank}</td><td>{mag_chip(h)}</td>'
            f'<td><a href="{h["slug"]}/index.html">'
            f'{T.esc(h["place_label"])}</a></td>'
            f'<td>{T.esc(h["date_label"])}</td></tr>')
    feats = []
    for h in HD.QUAKES:
        if not h.get("featured"):
            continue
        img = (f'<img src="../assets/history/{h["photos"][0]["file"]}" '
               f'alt="{T.esc(h["photos"][0]["alt"])}">') if h["photos"] else ""
        feats.append(
            f'<div class="card"><div class="feat">{img}<div>'
            f'<h3><a href="{h["slug"]}/index.html">M{h["mag"]:.1f} — '
            f'{T.esc(h["place_label"])} ({h["date_iso"][:4]})</a></h3>'
            f'<p class="small">{T.esc(h["feat_text"])}</p></div></div></div>')
    rows_html = "\n".join(rows)
    feats_html = "\n".join(feats)
    hub = f"""
<h1 class="ptitle">Largest Earthquakes in History</h1>
<p class="pdate">The biggest earthquakes ever measured — and the famous ones, told with the photographs taken at the time</p>
<div class="card">
<p>Every earthquake in this list comes from the US Geological Survey's
catalog of the largest earthquakes since 1900. The featured stories use
photographs from US government archives — all public domain, each one
credited where it appears.</p>
<table>
<tr><th>#</th><th>Mag</th><th>Earthquake</th><th>Date</th></tr>
{rows_html}
</table>
<p class="small">The July 29, 2025 Kamchatka earthquake, also magnitude 8.8,
ties for sixth place in the USGS catalog; it is shown as “—” above and has
its own page. Source: USGS, “20 Largest Earthquakes in the World Since
1900,” and the USGS earthquake catalog (ComCat).</p>
</div>
<h2>Featured stories</h2>
{feats_html}
"""
    emit("history/", "Largest Earthquakes in History | QuakeWire",
         "The largest earthquakes ever recorded — the USGS top 20 since "
         "1900, with archive photographs and the stories of the famous "
         "ones: Valdivia 1960, Alaska 1964, Sumatra 2004, Tohoku 2011 and "
         "San Francisco 1906.",
         hub, "history_hub", freq="monthly")


def build_about():
    body = """
<h1 class="ptitle">About QuakeWire</h1>
<div class="card">
<p>QuakeWire is an automated information site. It republishes
public data from United States government agencies — principally the
<strong>U.S. Geological Survey</strong> (earthquakes) and the
<strong>National Weather Service</strong> (weather alerts) — as web pages
that are generated automatically, minutes after the agencies publish.</p>
<h2>How it works</h2>
<p>A collector reads the agencies' public data feeds on a schedule, stores
each event exactly as published, and rebuilds the affected pages. No figure
on this site is estimated or invented: if a feed did not publish a number,
the page omits it. Earthquake pages show the facts the USGS published,
plus context computed only from other collected USGS events (for example,
the largest earthquake within 150 km in our records).</p>
<h2>Coverage</h2>
<p>Earthquakes: magnitude 4.5 and above worldwide, and 2.5 and above in
the United States. Our records hold about a year of significant
earthquakes; the most recent month has a page for every event, and the
<a href="../search/index.html">search page</a> covers the full year
(older results link to the USGS record). The homepage's
&ldquo;Watch my area&rdquo; panel checks the same records, plus live
National Weather Service warnings, while the page is open. Weather:
major National Weather Service warnings (severity Severe or Extreme)
currently in effect; expired warnings are removed on the next update.
Place-page counts cover the period stored in our records and are
labelled as such.</p>
<h2>Not a warning system</h2>
<p>This site is a republication service, not an alerting service, and it
is not affiliated with USGS or NOAA. For official, life-safety
information use <a href="https://earthquake.usgs.gov">USGS</a> and
<a href="https://www.weather.gov">weather.gov</a> directly. In an
emergency, call 911.</p>
</div>
"""
    emit("about/", "About QuakeWire — data sources and method",
         "How QuakeWire works: automated republication of USGS earthquake "
         "data and National Weather Service alerts, with sources and coverage notes.",
         body, "about", freq="monthly")


# ---------- main ----------

def main():
    with open(CONFIG_PATH, encoding="utf-8") as fh:
        cfg = json.load(fh)
    base_url = cfg.get("base_url", "https://earth-events-today.pages.dev").rstrip("/")
    with open(STORE_PATH, encoding="utf-8") as fh:
        store = json.load(fh)

    quakes = sorted(store["quakes"].values(), key=lambda q: -q["time_ms"])
    alerts = list(store["alerts"].values())
    # Stable, collision-free slugs for alert pages.
    seen = {}
    for a in alerts:
        base = geo.slugify(f'{a["event"]}-{a["areaDesc"] or ""}')[:70]
        slug = base
        n = 2
        while slug in seen and seen[slug] != a["id"]:
            slug = f"{base}-{n}"
            n += 1
        seen[slug] = a["id"]
        a["slug"] = slug
    major_alerts = sorted((a for a in alerts if a["page"]),
                          key=lambda a: a.get("expires") or "")

    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    assets_src = os.path.join(HERE, "assets")
    if os.path.isdir(assets_src):
        shutil.copytree(assets_src, os.path.join(DIST, "assets"))

    build_home(quakes, alerts, major_alerts)
    for q in quakes:
        if q["page"]:
            build_quake_page(q, quakes, "../../")

    for a in major_alerts:
        build_alert_page(a, "../../")
    build_alerts_index(alerts, major_alerts)

    by_state = defaultdict(list)
    by_region = defaultdict(list)
    for q in quakes:
        if q["state"]:
            by_state[q["state"]].append(q)
        elif q["region"]:
            by_region[q["region"]].append(q)
    for name, ev in sorted(by_state.items()):
        build_place("states", name, ev, quakes)
    region_list = []
    for name, ev in sorted(by_region.items()):
        if len(ev) >= 3 or max((q["mag"] or 0) for q in ev) >= 6.0:
            build_place("regions", name, ev, quakes)
            region_list.append((name, len(ev)))
    build_places_index(
        sorted(((n, len(e)) for n, e in by_state.items()), key=lambda x: -x[1]),
        sorted(region_list, key=lambda x: -x[1]))

    build_daily(quakes)
    build_history()
    build_about()
    build_search_and_data(quakes, sorted(by_state.keys()),
                          [n for n, _ in region_list])

    # 404 page
    write("404.html", T.page("Page not found", "Page not found", "",
                             "<h1>Page not found</h1><p>This page does not exist. "
                             "Weather alert pages are removed when the warning "
                             "expires.</p>", STAMP))
    counts["not_found"] = 1

    # sitemap.xml + robots.txt
    items = []
    for path, lastmod, freq in sitemap:
        loc = f"{base_url}/{path}" if path else f"{base_url}/"
        items.append(f"<url><loc>{loc}</loc><lastmod>{lastmod}</lastmod>"
                     f"<changefreq>{freq}</changefreq></url>")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "\n".join(items) + "\n</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {base_url}/sitemap.xml\n")

    total = sum(counts.values()) + 2  # + sitemap + robots
    print("Build complete:", dict(counts), "| total files in sitemap:", len(sitemap),
          "| pages+files:", total)


if __name__ == "__main__":
    main()
