# Build Report — QuakeWire, Phase 1 (MVP)

Renamed from Earth Events Today to QuakeWire on 2026-12-08 at Morgan's direction.

**Built:** 2026-12-08 (local run against the live feeds, ~23:05 EST)
**Status:** Working code + verified local build. **Not deployed** — no
accounts exist yet, and none were created. Deployment steps are in
`README.md`.

## What was built

A dependency-free Python pipeline (standard library only) in
`~/workspace/earth-events-today/`:

- **`collect.py`** — pulls both Phase 1 feeds into `data/store.json`:
  USGS FDSN event API (two queries: M4.5+ worldwide; M2.5+ across an
  Americas bounding box, with US events classified by `geo.py`) and
  api.weather.gov active alerts. First run seeds 30 days; later runs
  re-pull 3 days to absorb USGS revisions. A failed feed keeps the old
  data and records the error in the store metadata instead of aborting.
- **`build.py` + `templates.py` + `geo.py`** — renders the whole site
  into `dist/`: homepage dashboard, earthquake event pages, NWS warning
  pages, state and region place pages, daily archive pages,
  `sitemap.xml`, `robots.txt`, and a 404 page. Internal links are
  relative, so the site works from any domain or straight off disk.
- **`.github/workflows/build-deploy.yml`** — every 30 minutes: collect →
  build → deploy `dist/` to Cloudflare Pages via wrangler (secrets
  `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` as placeholders) →
  commit the updated event store back to the repo so history
  accumulates. YAML validated; also runnable on demand.
- **`run.py`** — one-command local pipeline (`python3 run.py`).

Every generated page carries the spec's mandatory elements: facts table
from the feed, the feed's own place/area wording, a context layer
(nearby events and largest-within-150 km computed only from collected
data; the official NWS description/instruction text on alert pages), a
link back to the official USGS/NWS record, agency attribution, and the
standing "Not a warning system … in an emergency, call 911" line.
Fields a feed did not publish are omitted — nothing is estimated.

## Live-build results (2026-12-08)

| Item | Count |
|---|---|
| USGS features pulled (M4.5+ world / M2.5+ Americas) | 508 / 1,033 |
| Unique earthquakes stored | 1,521 |
| Active NWS alerts pulled | 443 |
| **Earthquake event pages** | **1,468** |
| **Major warning pages** (Warning + Severe/Extreme) | **57** |
| State place pages | 23 |
| Region place pages | 45 |
| Daily pages (31 dates + "today") | 32 |
| Index/about/404 pages | 5 |
| **Total files in `dist/`** | **1,633** (~11 MB) |
| URLs in `sitemap.xml` | 1,630 (XML validated) |

Full pipeline run time locally: ~9 seconds. Spot checks confirmed the
biggest quake page and a flood-warning page render the complete facts
table, context layer, source link, and safety notice.

## Feed quirks and limitations found

1. **NWS rejects the `limit` parameter** on `/alerts/active` (HTTP 400).
   The collector fetches unparameterised and follows `pagination.next`
   if the API ever returns one (it did not today — all 443 alerts came
   in a single response).
2. **NWS severity is uneven:** most marine warnings (e.g., 80 Gale
   Warnings) carry Moderate/Minor severity, so the spec's "major"
   filter yields a small, high-signal set — 57 of 443 active alerts.
   Working as intended, but worth knowing the page count is
   weather-dependent and will swing with storm activity.
3. **Border misclassification — found in audit and fixed.** The
   bounding-box state fallback initially claimed 4 events in Canada and
   Mexico as Alaska/Texas. A foreign-place-name guard now runs before
   the fallback; a post-fix audit shows **0** misclassified events.
   The bbox fallback remains approximate near borders (documented in
   the README).
4. **Far Aleutians gap:** events east of 180° longitude can be missed
   by the M2.5 Americas query; the worldwide M4.5+ query still catches
   significant events there.
5. **Alert pages are transient by design:** the store holds only
   currently active alerts, so an expired warning's page disappears on
   the next build. The 404 page explains this to visitors.
6. **Place-page counts are window-honest:** at seed they cover 30 days
   and are labelled "in our records"; they grow toward the 400-day
   store horizon as the site runs. No backfilled history is claimed.
7. **Maps:** event pages show coordinates and link to OpenStreetMap
   rather than embedding a map (keeps pages self-contained and fast).
   This is the one place the build is lighter than spec §4's wording.
8. **State/region labels derive from USGS place strings** (the feed's
   own words). Offshore and mid-ocean events get descriptive region
   labels from those strings, which is why 88 distinct regions were
   collected but only 45 with ≥3 events (or a M6+) got pages.

## What remains for deployment (once accounts exist)

1. Create the GitHub repo and push; create the Cloudflare account and
   a Pages project named `earth-events-today`.
2. Add the two repository secrets named in the workflow.
3. Set the real `base_url` in `config.json` (placeholder
   `https://earth-events-today.pages.dev` until then — it only affects
   `sitemap.xml`/`robots.txt`).
4. Trigger the workflow once manually and verify.
5. **Leave Cloudflare Bot Fight Mode OFF** for this domain (documented
   in the README) so Googlebot is never challenged.
6. Later, on Morgan's call: Search Console + sitemap submission, and
   the ~$12/yr domain when traffic justifies an AdSense application.

Phase 2 (NASA FIRMS fires + EONET, EPA AirNow) and Phase 3 (volcanoes,
river gauges, space weather) are untouched, per the spec's sequencing.
