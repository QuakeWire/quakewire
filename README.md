# QuakeWire

An automated natural-events tracker. A collector pulls free US government
data feeds — **USGS earthquakes** and **National Weather Service alerts** —
into a local event store, and a generator rebuilds the whole site as
static HTML. No writing, no database server, no third-party Python
dependencies (standard library only, Python 3.11+).

**Hard rule:** no figure is ever invented. If a feed did not publish a
number, the page omits it. Every page carries agency attribution and a
"not a warning system" notice.

## What's in the site

| Page | Path |
|---|---|
| Live dashboard | `/` |
| Earthquake pages (M4.5+ world, M2.5+ US) | `/earthquakes/<usgs-id>/` |
| Today + daily archives | `/earthquakes/today/`, `/earthquakes/<date>/` |
| Major NWS warning pages (Severe/Extreme) | `/alerts/<slug>/` |
| US state pages | `/states/<state>/` |
| Country/region pages | `/regions/<region>/` |
| About & sources | `/about/` |
| `sitemap.xml`, `robots.txt` | at the root |

## Run it locally

```bash
python3 run.py              # collect live feeds, then build into dist/
python3 run.py --no-collect # rebuild from data/store.json only
python3 collect.py          # just update the store
python3 build.py            # just rebuild the site
```

The first collect seeds 30 days of earthquakes; later collects re-pull
3 days to catch USGS revisions. The store (`data/store.json`) is plain
JSON and is meant to be committed to git — that is how history
accumulates in CI. Events are pruned after 400 days. NWS alerts are
different: the store holds only *currently active* alerts, replaced on
every pull, so expired warnings disappear from the site automatically.

## How it deploys

`.github/workflows/build-deploy.yml` runs every 30 minutes: collect →
build → deploy `dist/` to Cloudflare Pages with wrangler → commit the
updated store back to the repo.

### Remaining setup (accounts do not exist yet — do these once)

1. **GitHub:** create a repository, push this project to it.
2. **Cloudflare:** create a free account, then create a Pages project
   named `earth-events-today` (dashboard → Workers & Pages → Create →
   Pages), or run once locally:
   `npx wrangler pages project create earth-events-today`
3. **Secrets:** in the GitHub repo → Settings → Secrets and variables →
   Actions, add:
   - `CLOUDFLARE_API_TOKEN` — a token with *Cloudflare Pages: Edit*
   - `CLOUDFLARE_ACCOUNT_ID` — from the Cloudflare dashboard
4. **Base URL:** edit `config.json` and set `base_url` to the real
   address (the `*.pages.dev` subdomain Cloudflare assigns, or a custom
   domain later). It is used only in `sitemap.xml`/`robots.txt`; all
   internal links are relative.
5. **First run:** trigger the workflow manually (Actions → Collect, build
   and deploy → Run workflow) and confirm the site loads.
6. **Cloudflare safety setting:** leave **Bot Fight Mode OFF** for this
   domain. It cannot be fine-tuned on the free plan and has been
   documented challenging Googlebot, which would quietly kill indexing.
   Default security settings are correct for this site.
7. **Later (optional):** submit `sitemap.xml` in Google Search Console;
   buy the ~$12/yr domain when traffic justifies an AdSense application
   (see the project spec, §6).

## Known limitations (Phase 1)

- Event pages link to OpenStreetMap for a map instead of embedding one.
- State assignment comes from the USGS place string, with a coarse
  bounding-box fallback; it is approximate near borders (foreign place
  names are explicitly excluded from the fallback).
- Far-western Aleutian events east of 180° longitude can be missed by
  the M2.5 Americas query; the worldwide M4.5+ query still catches
  significant events there.
- Place-page counts cover only the collected window (30 days at seed,
  growing over time) and are labelled "in our records".
- Alert pages are transient: when a warning expires, its page goes away
  on the next build (the 404 page explains this to visitors).

## Files

- `collect.py` — feed collection + store maintenance
- `build.py` — static site generation
- `templates.py` — shared page shell, CSS, safety notice
- `geo.py` — state/region detection, distances, slugs
- `config.json` — site name + base URL placeholder
- `data/store.json` — the accumulated event store (commit this)
- `dist/` — generated site (git-ignored; rebuilt every run)
