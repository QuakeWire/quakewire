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


def emit(rel_dir, title, desc, body, kind, lastmod=None, freq="daily"):
    """Write one page; rel_dir like 'earthquakes/abc/' ('' for home)."""
    depth = rel_dir.count("/")
    root = "../" * depth
    write(os.path.join(rel_dir, "index.html"),
          T.page(title, desc, root, body, STAMP))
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


# ---------- page builders ----------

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

    body = f"""
<h1>Earth events today — {fmt_day(TODAY)}</h1>
{stats}
<div class="card"><h2>Latest significant earthquakes</h2>
<p class="small">Earthquakes of magnitude 4.5+ worldwide and 2.5+ in the
United States, newest first, as published by the USGS.</p>
{quake_rows(latest, root)}
<p><a href="{root}earthquakes/today/index.html">All of today's earthquakes →</a></p></div>
"""
    if top_today:
        body += (f'<div class="card"><h2>Biggest earthquakes today</h2>'
                 f'{quake_rows(top_today, root)}</div>')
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
    body += T.notice_box()
    emit("", "Earthquakes Today — live earthquakes, storms and alerts | QuakeWire",
         "Live earthquakes (USGS) and major US weather warnings (National Weather "
         "Service), updated automatically from the official feeds.", body, "home",
         freq="hourly")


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

    body = f"""
<h1>{mag_chip(q)} Earthquake — {T.esc(q['place'] or 'Unknown location')}</h1>
{T.notice_box()}
<div class="card"><table>{rows}</table>
<p class="small">Source: <a href="{T.esc(q['url'] or 'https://earthquake.usgs.gov')}">USGS event page</a>.
Data © U.S. Geological Survey, reproduced as published.</p></div>
<div class="card">{ctx or '<p>No other earthquakes within 500 km appear in our collected records.</p>'}{place_link}</div>
"""
    emit(f'earthquakes/{q["id"]}/',
         f'M{mag_str(q)} earthquake — {q["place"] or "Unknown location"}',
         f'A magnitude {mag_str(q)} earthquake at {q["place"] or "an unreported location"} '
         f'on {fmt_dt(q["time_ms"])}. Facts, depth and nearby earthquakes from the USGS feed.',
         body, "quake_page",
         lastmod=dt(q["updated_ms"]).date().isoformat() if q["updated_ms"] else None,
         freq="weekly")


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
<h1><span class="sev {T.esc(a['severity'])}">{T.esc(a['event'])}</span> — {T.esc(a['areaDesc'] or '')}</h1>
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
        lis.append(
            f'<li><span class="sev {T.esc(a["severity"])}">{T.esc(a["event"])}</span> — '
            f'<a href="../alerts/{a["slug"]}/index.html">{T.esc(a["areaDesc"] or "—")}</a><br>'
            f'<span class="small">Expires {T.esc((a["expires"] or "")[:16].replace("T", " "))} · '
            f'{T.esc(a["senderName"] or "")}</span></li>')
    body = f"""
<h1>Major US weather warnings in effect</h1>
<p>The National Weather Service currently lists <strong>{len(alerts)}</strong>
active alerts of all kinds. <strong>{len(major)}</strong> are major warnings
(severity Severe or Extreme) and have their own pages below. This list is
rebuilt from the live feed on every update; expired warnings are removed.</p>
{T.notice_box()}
<div class="card"><ul class="events">{''.join(lis) if lis else '<li>No major warnings are in effect right now.</li>'}</ul></div>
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
    body = f"""
<h1>Earthquakes in {T.esc(name)}</h1>
<p class="small">Earthquakes recorded by the USGS in our collected records
(M4.5+ worldwide, M2.5+ in the United States), newest first.</p>
{counts_block(events)}
"""
    if largest:
        lp = T.esc(largest["place"] or name)
        if largest["page"]:
            lp = f'<a href="{root}earthquakes/{largest["id"]}/index.html">{lp}</a>'
        body += (f'<div class="card"><h2>Largest in our records</h2>'
                 f'<p>{mag_chip(largest)} <strong>{lp}</strong> — '
                 f'{fmt_dt(largest["time_ms"])}</p></div>')
    body += (f'<div class="card"><h2>Recent earthquakes</h2>'
             f'{quake_rows(page_ev, root, limit=25)}</div>')
    emit(f"{kind}/{slug}/", f"Earthquakes in {name} — recent activity and largest recorded",
         f"Recent earthquakes in {name} from USGS data: counts for the last 24 hours, "
         f"7 and 30 days, the largest in our records, and the latest events.",
         body, f"{kind}_page")


def build_places_index(states, regions):
    def lst(pairs, kind):
        lis = [f'<li><a href="../{kind}/{geo.slugify(n)}/index.html">{T.esc(n)}</a> '
               f'<span class="small">— {c} in our records</span></li>' for n, c in pairs]
        return '<ul class="events">' + "\n".join(lis) + "</ul>"
    body = f"""
<h1>Places</h1>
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
        title = (f"Earthquakes today — {fmt_day(day)}" if is_today
                 else f"Earthquakes on {fmt_day(day)}")
        body = f"""
<h1>{T.esc(title)}</h1>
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


def build_about():
    body = """
<h1>About QuakeWire</h1>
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
the United States. Weather: major National Weather Service warnings
(severity Severe or Extreme) currently in effect; expired warnings are
removed on the next update. Place-page counts cover the period stored in
our records and are labelled as such.</p>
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
    build_about()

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
