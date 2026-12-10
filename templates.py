"""Shared HTML chrome: page shell, header, footer, and the standing
safety notice. Pages are self-contained static HTML; the only JavaScript
is on pages with a map, which load the vendored Leaflet library (kept in
the site's own assets/) and OpenStreetMap tiles. Charts are inline SVG
drawn at build time — no JavaScript involved.
"""
import html

NOTICE = ("Not a warning system. This site republishes data from official "
          "sources for information only. For official alerts, check the "
          "USGS and the National Weather Service. In an emergency, call 911.")

CSS = """
:root{--ink:#1a2332;--mut:#5a6a7f;--line:#d8dee7;--bg:#f7f9fb;--card:#fff;
--red:#b3261e;--org:#c2570a;--amb:#9a6b00;--grn:#1e7a34;--acc:#0b5394}
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;
color:var(--ink);background:var(--bg);line-height:1.5}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
header.site{background:#10243e;color:#fff;padding:14px 16px}
header.site .wrap,main,footer.site .wrap{max-width:960px;margin:0 auto}
header.site a{color:#fff}
.brand{font-size:22px;font-weight:700}
.tag{color:#bcd2ea;font-size:13px}
nav.main{margin-top:8px;font-size:14px}
nav.main a{margin-right:16px;color:#dcebfb}
main{padding:16px}
footer.site{border-top:1px solid var(--line);margin-top:32px;padding:16px;
font-size:13px;color:var(--mut);background:#fff}
h1{font-size:24px;margin:8px 0 12px}h2{font-size:18px;margin:24px 0 8px}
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
.stat .n{font-size:24px;font-weight:700}.stat .l{font-size:12px;color:var(--mut)}
.small{font-size:13px;color:var(--mut)}
ul.events{list-style:none;padding:0;margin:0}
ul.events li{padding:7px 0;border-bottom:1px solid var(--line)}
ul.events li:last-child{border-bottom:none}
.map{height:360px;border:1px solid var(--line);border-radius:8px;background:#e8eef4}
.map.tall{height:420px}
svg.chart{width:100%;height:auto;display:block}
svg.chart text{font-family:inherit}
"""


def esc(x):
    return html.escape("" if x is None else str(x), quote=True)


def page(title, description, root, body, build_stamp, head_extra=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="google-site-verification" content="xTULcnlPqGo3xHbw3g9k3xdakJszCUafPNbWkm2Rk4k">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<style>{CSS}</style>
{head_extra}
</head>
<body>
<header class="site"><div class="wrap">
<div class="brand"><a href="{root}index.html">QuakeWire</a></div>
<div class="tag">Every earthquake, storm, fire and flood — from the official feeds, minutes after they happen.</div>
<nav class="main">
<a href="{root}index.html">Home</a>
<a href="{root}earthquakes/today/index.html">Earthquakes today</a>
<a href="{root}alerts/index.html">Weather alerts</a>
<a href="{root}places/index.html">Places</a>
<a href="{root}about/index.html">About &amp; sources</a>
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
<p class="small">Page generated {esc(build_stamp)} UTC. Data refreshes automatically.</p>
</div></footer>
</body>
</html>
"""


def notice_box():
    return f'<div class="notice"><strong>⚠ {esc(NOTICE)}</strong></div>'
