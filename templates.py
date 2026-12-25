"""Shared HTML chrome: page shell, header, footer, and the standing
safety notice. Pages are self-contained static HTML; JavaScript is
limited to the vendored Leaflet maps (kept in the site's own assets/,
with OpenStreetMap tiles) and the PWA service-worker registration in
the page shell. Charts are inline SVG drawn at build time — no
JavaScript involved.
"""
import html

# Google Analytics 4 measurement ID. build.py sets this from the
# "ga_id" value in config.json at startup; empty means no tracking
# snippet is emitted on any page.
GA_ID = ""


def ga_snippet():
    if not GA_ID:
        return ""
    return f"""
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>window.dataLayer = window.dataLayer || []; function gtag(){{dataLayer.push(arguments);}} gtag('js', new Date()); gtag('config', '{GA_ID}');</script>"""


def ga_note():
    if not GA_ID:
        return ""
    return ('<p class="small">This site uses Google Analytics, which '
            'sets cookies, to measure traffic in aggregate.</p>\n')


NOTICE = ("Not a warning system. This site republishes data from official "
          "sources for information only. For official alerts, check the "
          "USGS and the National Weather Service. In an emergency, call 911.")

CSS = """
:root{--ink:#1a2332;--mut:#3d4c61;--line:#d8dee7;--bg:#f7f9fb;--card:#fff;
--red:#b3261e;--org:#c2570a;--amb:#9a6b00;--grn:#1e7a34;--acc:#0b5394}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;
color:var(--ink);background:var(--bg);line-height:1.5}
a{overflow-wrap:break-word}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
header.site{background:#10243e;color:#fff;padding:14px 16px}
header.site .wrap,main,footer.site .wrap{max-width:960px;margin:0 auto}
header.site a{color:#fff}
.brand{font-size:22px;font-weight:700;text-align:center}
.tag{color:#bcd2ea;font-size:13px;text-align:center;overflow-wrap:normal;
word-break:normal;hyphens:none;white-space:nowrap}
nav.main{margin-top:8px;font-size:14px;text-align:center}
nav.main a{margin:0 8px;color:#dcebfb}
main{padding:16px}
footer.site{border-top:1px solid var(--line);margin-top:32px;padding:16px;
font-size:13px;color:var(--mut);background:#fff}
h1{font-size:24px;margin:8px 0 12px}h2{font-size:18px;margin:24px 0 8px}
.ptitle{text-align:center}
.pdate{text-align:center;font-size:16px;color:var(--mut);margin:-4px 0 10px}
.stormh.c{justify-content:center}
.histfig{margin:14px 0}
.histfig img{width:100%;height:auto;border-radius:8px;display:block}
.histfig figcaption{font-size:13px;color:var(--mut);margin-top:6px;line-height:1.45}
.feat{display:flex;gap:12px;align-items:flex-start}
.feat img{width:150px;height:110px;object-fit:cover;border-radius:8px;flex:none}
.feat p{margin:0}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;
padding:14px 16px;margin:12px 0}
.notice{background:#fff4e0;border:1px solid #e0b34e;border-radius:8px;
padding:10px 14px;font-size:14px;margin:12px 0}
table{border-collapse:collapse;width:100%;background:#fff}
th,td{border:1px solid var(--line);padding:6px 9px;text-align:left;font-size:14px;vertical-align:top}
th{background:#eef2f7;width:34%}
table.list th{width:auto}
.mag{display:inline-block;min-width:38px;text-align:center;font-weight:700;
border-radius:4px;padding:1px 6px;background:#e8f3ea;color:var(--grn)}
.mag.m4{background:#fdf3d7;color:var(--amb)}.mag.m5{background:#fdeeda;color:var(--org)}
.mag.m6{background:#fbe3e1;color:var(--red)}
.sev{font-weight:700}.sev.Extreme{color:var(--red)}.sev.Severe{color:var(--org)}
.stats{display:flex;flex-wrap:wrap;gap:12px}
.stat{background:#fff;border:1px solid var(--line);border-radius:8px;
padding:10px 16px;min-width:150px}
.stat .n{font-size:27px;font-weight:700}.stat .l{font-size:15px;color:var(--mut)}
.stat .p{font-size:15.5px;margin-top:2px}
.stat.hot{border:2px solid var(--red)}
.quake-pulse{transform-box:fill-box;transform-origin:center;
animation:qpulse 1.8s ease-out infinite}
@keyframes qpulse{0%{transform:scale(.55);opacity:.9}
100%{transform:scale(1.2);opacity:0}}
.small{font-size:14px;color:var(--mut)}
ul.events{list-style:none;padding:0;margin:0}
ul.events li{padding:7px 0;border-bottom:1px solid var(--line)}
ul.events li:last-child{border-bottom:none}
.map{height:360px;border:1px solid var(--line);border-radius:8px;background:#e8eef4}
.map.tall{height:420px}
svg.chart{width:100%;height:auto;display:block}
svg.chart text{font-family:inherit}
.mapwrap{display:flex;gap:10px;align-items:stretch}
.mapwrap .map{flex:1;min-width:0}
.vscale{display:flex;flex-direction:column;justify-content:space-between;align-items:center;padding:2px 0}
.vsitem{display:flex;flex-direction:column;align-items:center;gap:1px;font-size:11px;font-weight:700;color:var(--ink)}
.vsitem svg{display:block;max-width:100%;height:auto}
.msflash{animation:msflash 1.1s infinite}
@keyframes msflash{0%,100%{opacity:1;filter:drop-shadow(0 0 3px #d50000)}50%{opacity:.3;filter:none}}
.bolt{display:inline-block;width:30px;height:30px;vertical-align:-5px;margin-right:9px;animation:boltflash 2.8s infinite}
.wxicon{animation:none}
@keyframes boltflash{0%,52%,100%{opacity:.35;filter:none}56%{opacity:1;filter:drop-shadow(0 0 6px #ffc400)}62%{opacity:.45;filter:none}68%{opacity:1;filter:drop-shadow(0 0 9px #ffc400)}76%{opacity:.6;filter:none}}
.stormh{display:flex;align-items:flex-start;gap:9px}
.stormh .bolt{flex:none;margin:3px 0 0 0}
.searchrow{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0;align-items:center}
.searchrow input[type="text"]{flex:1 1 200px;padding:9px 11px;font-size:15px;border:1px solid var(--line);border-radius:6px}
.searchrow select{padding:9px;font-size:15px;border:1px solid var(--line);border-radius:6px;background:#fff}
.searchrow button{padding:9px 16px;font-size:15px;font-weight:600;border:1px solid var(--acc);background:var(--acc);color:#fff;border-radius:6px;cursor:pointer}
.searchrow button.ghost{background:#fff;color:var(--acc)}
.watchcard{position:relative}
.wlab{display:inline-flex;align-items:center;gap:6px;font-size:14px}
.wlab select{padding:8px;font-size:14px;border:1px solid var(--line);border-radius:6px;background:#fff}
.watchalert{border:3px solid #d50000;border-radius:8px;padding:12px 14px;margin-top:12px;background:#fff5f5;animation:wpulse 1.6s ease-in-out infinite}
@keyframes wpulse{from{box-shadow:0 0 0 0 rgba(213,0,0,.45)}to{box-shadow:0 0 0 14px rgba(213,0,0,0)}}
.wa-title{font-weight:800;color:#d50000;font-size:17px;letter-spacing:.02em}
.watchpop{position:absolute;inset:12px;background:#fff;border:3px solid #d50000;border-radius:10px;padding:16px;box-shadow:0 10px 40px rgba(0,0,0,.35);z-index:5}
.wp-head{background:#d50000;color:#fff;font-weight:800;padding:8px 12px;border-radius:6px;font-size:16px;margin-bottom:10px}
.watchpop button,.ghostbtn{padding:8px 14px;font-size:14px;font-weight:600;border:1px solid var(--acc);background:var(--acc);color:#fff;border-radius:6px;cursor:pointer}
.ghostbtn{background:#fff;color:var(--acc);border-color:var(--line)}
@media (prefers-reduced-motion: reduce){.bolt,.msflash,.watchalert{animation:none;opacity:1}}
"""

BOLT = ('<svg class="bolt" viewBox="0 0 100 100" aria-hidden="true">'
        '<defs><linearGradient id="boltg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#fff3b0"/><stop offset="0.55" stop-color="#ffc400"/>'
        '<stop offset="1" stop-color="#ff8f00"/></linearGradient></defs>'
        '<path d="M58 2 22 54h18L30 98 78 44H58L70 2z" fill="url(#boltg)" '
        'stroke="#d97706" stroke-width="2"/></svg>')

import math as _math


def _snowflake_svg():
    arms = []
    for k in range(6):
        a = _math.radians(60 * k - 90)
        dx, dy = _math.cos(a), _math.sin(a)
        x2, y2 = 50 + 40 * dx, 50 + 40 * dy
        arms.append(f'<line x1="50" y1="50" x2="{x2:.1f}" y2="{y2:.1f}"/>')
        for frac, blen in ((0.55, 15), (0.8, 11)):
            bx, by = 50 + 40 * frac * dx, 50 + 40 * frac * dy
            for s in (-1, 1):
                ba = a + s * _math.radians(38)
                ex = bx + blen * _math.cos(ba)
                ey = by + blen * _math.sin(ba)
                arms.append(f'<line x1="{bx:.1f}" y1="{by:.1f}" '
                            f'x2="{ex:.1f}" y2="{ey:.1f}"/>')
    return ('<svg class="bolt wxicon" viewBox="0 0 100 100" '
            'aria-hidden="true"><g stroke="#039be5" stroke-width="5.5" '
            'stroke-linecap="round">' + "".join(arms) + '</g>'
            '<circle cx="50" cy="50" r="5" fill="#039be5"/></svg>')


SNOWFLAKE = _snowflake_svg()

ICE = ('<svg class="bolt wxicon" viewBox="0 0 100 100" aria-hidden="true">'
       '<defs><linearGradient id="iceg" x1="0" y1="0" x2="0" y2="1">'
       '<stop offset="0" stop-color="#b3e5fc"/>'
       '<stop offset="1" stop-color="#29b6f6"/></linearGradient></defs>'
       '<rect x="6" y="8" width="88" height="12" rx="5" fill="url(#iceg)" '
       'stroke="#0288d1" stroke-width="2"/>'
       '<polygon points="16,20 30,20 23,58" fill="url(#iceg)" '
       'stroke="#0288d1" stroke-width="2"/>'
       '<polygon points="40,20 56,20 48,84" fill="url(#iceg)" '
       'stroke="#0288d1" stroke-width="2"/>'
       '<polygon points="66,20 80,20 73,50" fill="url(#iceg)" '
       'stroke="#0288d1" stroke-width="2"/></svg>')

FUNNEL = ('<svg class="bolt wxicon" viewBox="0 0 100 100" aria-hidden="true">'
          '<defs><linearGradient id="fung" x1="0" y1="0" x2="0" y2="1">'
          '<stop offset="0" stop-color="#b0bec5"/>'
          '<stop offset="1" stop-color="#546e7a"/></linearGradient></defs>'
          '<path d="M8 14h84c-6 14-16 24-26 33-4 4-7 8-8 13l-2 16c0 6-10 6-11 0'
          'l-2-14c-1-6-4-10-9-15C24 38 14 28 8 14z" fill="url(#fung)" '
          'stroke="#37474f" stroke-width="2"/>'
          '<path d="M18 30c10 5 22 7 32 7s22-2 32-7" fill="none" '
          'stroke="#37474f" stroke-width="2.5" opacity="0.45"/>'
          '<path d="M30 48c6 3 13 4 20 4s14-1 20-4" fill="none" '
          'stroke="#37474f" stroke-width="2.5" opacity="0.35"/></svg>')

HURRICANE = ('<svg class="bolt wxicon" viewBox="0 0 100 100" '
             'aria-hidden="true">'
             '<path d="M50 50 L50 10a40 40 0 0 1 40 40 27 27 0 0 0-27-27 '
             '15 15 0 0 1-13 27z" fill="#ef6c00"/>'
             '<path d="M50 50 L50 90a40 40 0 0 1-40-40 27 27 0 0 0 27 27 '
             '15 15 0 0 0 13-27z" fill="#fb8c00"/>'
             '<circle cx="50" cy="50" r="8.5" fill="none" stroke="#e65100" '
             'stroke-width="4"/></svg>')

WAVE = ('<svg class="bolt wxicon" viewBox="0 0 100 100" aria-hidden="true">'
        '<g fill="none" stroke="#1e88e5" stroke-width="8" '
        'stroke-linecap="round">'
        '<path d="M6 36q11-13 22 0t22 0 22 0 22 0"/>'
        '<path d="M6 64q11-13 22 0t22 0 22 0 22 0"/></g></svg>')


def alert_icon(event):
    """Per-type icon for weather alert pages (Morgan's set, Dec 2026):
    funnel cloud for tornadoes, hurricane spiral for hurricanes and
    tropical storms, icicles for freezing spray and ice storms,
    snowflake for winter storms, waves for floods, and the lightning
    bolt for severe thunderstorms and everything else."""
    e = (event or "").lower()
    if "tornado" in e:
        return FUNNEL
    if "hurricane" in e or "tropical storm" in e or "typhoon" in e:
        return HURRICANE
    if "freezing spray" in e or "ice storm" in e:
        return ICE
    if "winter" in e or "blizzard" in e or "snow" in e:
        return SNOWFLAKE
    if "flood" in e:
        return WAVE
    return BOLT


def esc(x):
    return html.escape("" if x is None else str(x), quote=True)


def page(title, description, root, body, build_stamp, head_extra="",
         canonical=""):
    canonical_tag = ('<link rel="canonical" href="' + esc(canonical) + '">'
                     if canonical else "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="xTULcnlPqGo3xHbw3g9k3xdakJszCUafPNbWkm2Rk4k">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="manifest" href="{root}manifest.webmanifest">
<meta name="theme-color" content="#10243e">
<link rel="apple-touch-icon" href="{root}assets/icons/apple-touch-icon.png">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{canonical_tag}
<style>{CSS}</style>
{ga_snippet()}
{head_extra}
</head>
<body>
<header class="site"><div class="wrap">
<div class="brand"><a href="{root}index.html">QuakeWire</a></div>
<div class="tag">Earthquakes and Severe Weather Alerts<br>From official feeds, minutes after they happen</div>
<nav class="main">
<div><a href="{root}index.html">Home</a>
<a href="{root}earthquakes/today/index.html">Earthquakes Today</a>
<a href="{root}search/index.html">Search</a></div>
<div><a href="{root}alerts/index.html">Weather Alerts</a>
<a href="{root}places/index.html">Places</a>
<a href="{root}tools/how-close/index.html">How Close?</a>
<a href="{root}clock/index.html">Big One Clock</a>
<a href="{root}tools/weather-history/index.html">Weather History</a>
<a href="{root}tools/shake-score/index.html">Shake Score</a>
<a href="{root}articles/index.html">Articles</a>
<a href="{root}about/index.html">About &amp; Sources</a></div>
<div style="white-space:nowrap"><a href="{root}history/index.html">The Largest Earthquakes - A Photographic History</a></div>
</nav>
</div></header>
<main>
{body}
</main>
<footer class="site"><div class="wrap">
<p>{esc(NOTICE)}</p>
<p>Data: <a href="https://www.usgs.gov">U.S. Geological Survey</a> and the
<a href="https://www.weather.gov">National Weather Service</a> (NOAA).
This site is not affiliated with USGS or NOAA. Figures are reproduced
exactly as the agencies published them; if a feed did not publish a
number, this site does not invent one.</p>
<p>Sister sites: <a href="https://tornadowire.net/">TornadoWire</a> — tornado warnings now and every recorded US tornado since 1950, and <a href="https://recallwire.net/">RecallWire</a> — every US food, drug, product and vehicle recall.</p>
<p class="small"><a href="{root}privacy/index.html">Privacy</a> · <a href="{root}about/index.html">About &amp; Sources</a></p>
{ga_note()}<p class="small">Page generated {esc(build_stamp)} UTC. Data refreshes automatically.</p>
</div></footer>
<script>
if ("serviceWorker" in navigator) {{
  window.addEventListener("load", function () {{
    navigator.serviceWorker.register("{root}sw.js").catch(function () {{}});
  }});
}}
</script>
</body>
</html>
"""


def notice_box():
    return f'<div class="notice"><strong>⚠ {esc(NOTICE)}</strong></div>'
