# SkyStatus — Automated FAA Airport Delay Site + Apify Actor

One zero-dependency Python engine (`core.py`) powering:
1. **Static SEO Utility Site** (`dist/`): Live National FAA Delay Board + 40 major US hub airport pages + JSON API (`dist/api/latest.json`) ready for free Cloudflare Pages / GitHub Pages hosting + AdSense.
2. **Apify Store Actor** (`apify-actor/`): Monetized clean JSON wrapper over the official FAA NAS Status XML feed.

## Quick Commands
- Build/refresh static site locally:
  ```bash
  python3 /srv/ideas/sky-status/build_site.py
  ```
- Auto-refresh every 10 minutes via cron (pushing to Cloudflare Pages or GitHub Pages):
  ```cron
  */10 * * * * python3 /srv/ideas/sky-status/build_site.py && npx wrangler pages deploy /srv/ideas/sky-status/dist --project-name=skystatus
  ```
- Publish to Apify Store (free developer account, pay-per-event monetization):
  ```bash
  cp /srv/ideas/sky-status/core.py /srv/ideas/sky-status/apify-actor/src/core.py
  cd /srv/ideas/sky-status/apify-actor && apify login && apify push
  ```
