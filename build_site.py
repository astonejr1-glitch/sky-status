#!/usr/bin/env python3
"""
SkyStatus Static SEO Site Generator.
Writes a complete Cloudflare Pages / GitHub Pages ready site into ./dist/
including index.html, 40 programmatic US hub airport delay pages, api/latest.json, sitemap.xml, robots.txt.
"""

import html
import json
import os
from pathlib import Path
from core import collect_faa_status

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
SITE_URL = os.environ.get("SKY_SITE_URL", "https://skystatus.pages.dev").rstrip("/")

BASE_CSS = """
:root{--bg:#090d16;--card:#111827;--border:#1f2937;--text:#f1f5f9;--muted:#94a3b8;--accent:#38bdf8;--green:#4ade80;--warn:#ff8f2b;--red:#ff3b5c}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.55;padding:18px 14px 64px}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:980px;margin:0 auto}
header{border-bottom:1px solid var(--border);padding-bottom:16px;margin-bottom:20px;display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:10px}
.brand{font-size:1.5rem;font-weight:800;letter-spacing:-0.02em}
.brand span{color:var(--accent)}
.meta{font-size:12px;color:var(--muted)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin-bottom:18px}
.card{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:15px}
.k-label{font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted)}
.k-val{font-size:1.95rem;font-weight:800;margin:4px 0}
.pill{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;letter-spacing:0.04em;white-space:nowrap}
.ad-slot{border:1px dashed #2b384d;border-radius:8px;padding:14px;text-align:center;color:#55667f;font-size:12px;margin:18px 0}
h2{font-size:1.15rem;margin:24px 0 10px;color:#f8fafc}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--border)}
th{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:0.06em}
input.search{width:100%;padding:10px 12px;border-radius:8px;border:1px solid var(--border);background:#0b1220;color:var(--text);font-size:14px;margin-bottom:10px}
.alert-box{border-left:4px solid var(--warn);background:#171c2b;padding:10px 14px;border-radius:0 8px 8px 0;margin-bottom:10px;font-size:13.5px}
.alert-box.stop{border-left-color:var(--red)}
footer{margin-top:36px;padding-top:16px;border-top:1px solid var(--border);font-size:12px;color:var(--muted);display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
"""


def render_active_disruptions(data: dict) -> str:
    blocks = []
    for gs in data["ground_stops"]:
        blocks.append(
            f'<div class="alert-box stop"><strong>GROUND STOP — {html.escape(gs["airport"])}</strong>: '
            f'{html.escape(gs["reason"])} <span class="meta">(Expected end: {html.escape(gs["end_time"] or "TBD")})</span></div>'
        )
    for gd in data["ground_delays"]:
        blocks.append(
            f'<div class="alert-box"><strong>GROUND DELAY — {html.escape(gd["airport"])}</strong>: '
            f'Avg <strong>{html.escape(gd["avg_delay"])}</strong> · Max {html.escape(gd["max_delay"])} '
            f'<span class="meta">({html.escape(gd["reason"])})</span></div>'
        )
    for dl in data["arrival_departure_delays"]:
        blocks.append(
            f'<div class="alert-box"><strong>{html.escape(dl["direction"].upper())} DELAY — {html.escape(dl["airport"])}</strong>: '
            f'{html.escape(dl["min_delay"])} to {html.escape(dl["max_delay"])} '
            f'<span class="meta">({html.escape(dl["reason"])} · {html.escape(dl["trend"])})</span></div>'
        )
    for cl in data["commercial_closures"]:
        blocks.append(
            f'<div class="alert-box stop"><strong>CLOSURE — {html.escape(cl["airport"])}</strong>: '
            f'{html.escape(cl["reason"])} <span class="meta">(Reopen: {html.escape(cl["reopen"])})</span></div>'
        )
    if not blocks:
        return '<div class="meta" style="color:#4ade80">All US National Airspace commercial airports are currently operating with zero active FAA Ground Stops or Ground Delay Programs.</div>'
    return "".join(blocks)


def build_index(data: dict) -> str:
    s = data["summary"]
    sorted_hubs = sorted(data["major_hubs"], key=lambda h: (-h["severity"], h["iata"]))

    rows = []
    for h in sorted_hubs:
        search_key = f'{h["iata"]} {h["city"]} {h["state"]} {h["name"]}'.lower()
        rows.append(
            f'<tr data-key="{html.escape(search_key)}">'
            f'<td><a href="airports/{h["iata"].lower()}.html"><strong>{h["iata"]}</strong></a></td>'
            f'<td><a href="airports/{h["iata"].lower()}.html">{html.escape(h["city"])}, {h["state"]}</a><div class="meta">{html.escape(h["name"])}</div></td>'
            f'<td><span class="pill" style="background:{h["color"]}22;color:{h["color"]}">{html.escape(h["status"])}</span></td>'
            f'<td>{html.escape(h["headline"])}</td>'
            f'</tr>'
        )

    ga_rows = "".join(
        f'<tr><td><strong>{html.escape(g["airport"])}</strong></td><td>{html.escape(g["start"])} → {html.escape(g["reopen"])}</td><td class="meta">{html.escape(g["reason"])}</td></tr>'
        for g in data["ga_notices"]
    ) or '<tr><td colspan="3" class="meta">None active.</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Live US Airport Delays &amp; FAA Ground Stops Right Now — SkyStatus</title>
<meta name="description" content="Live official FAA National Airspace System airport delay tracker: {s["active_ground_stops"]} ground stops, {s["active_ground_delays"]} ground delay programs, and live status for 40 major US airports.">
<style>{BASE_CSS}</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="brand">Sky<span>Status</span></div>
      <div class="meta">Live Official FAA Airport Delays, Ground Stops &amp; NAS Board</div>
    </div>
    <div class="meta">FAA Feed: <strong>{html.escape(data["faa_update_time"] or data["generated_utc"])}</strong> · <a href="api/latest.json">JSON API</a></div>
  </header>

  <div class="grid">
    <div class="card">
      <div class="k-label">Ground Stops</div>
      <div class="k-val" style="color:{"#ff3b5c" if s["active_ground_stops"] else "#4ade80"}">{s["active_ground_stops"]}</div>
      <div class="meta">Immediate departure holds</div>
    </div>
    <div class="card">
      <div class="k-label">Ground Delay Programs</div>
      <div class="k-val" style="color:{"#ff8f2b" if s["active_ground_delays"] else "#4ade80"}">{s["active_ground_delays"]}</div>
      <div class="meta">Weather / volume spacing</div>
    </div>
    <div class="card">
      <div class="k-label">Arr / Dep Delays</div>
      <div class="k-val" style="color:{"#f5be36" if s["active_arr_dep_delays"] else "#4ade80"}">{s["active_arr_dep_delays"]}</div>
      <div class="meta">Active airport queues</div>
    </div>
    <div class="card">
      <div class="k-label">Disrupted Major Hubs</div>
      <div class="k-val">{s["disrupted_major_hubs"]} / 40</div>
      <div class="meta">Top US commercial airports</div>
    </div>
  </div>

  <div class="ad-slot">Display Ad Slot — Top National Board Leaderboard</div>

  <h2>Active FAA Commercial Flight Disruptions</h2>
  <div class="card">{render_active_disruptions(data)}</div>

  <h2>Top 40 US Hub Airports — Live Status Board</h2>
  <div class="card">
    <input class="search" type="search" placeholder="Search airport code or city (e.g., SFO, JFK, Atlanta, Chicago)..." oninput="filterAirports(this.value)">
    <div style="overflow-x:auto">
      <table>
        <thead><tr><th>Code</th><th>Airport / City</th><th>Status</th><th>Current FAA Details</th></tr></thead>
        <tbody id="apBody">{"".join(rows)}</tbody>
      </table>
    </div>
  </div>

  <h2>General Aviation / Non-Scheduled PPR Notices (Commercial Flights Unaffected)</h2>
  <div class="card" style="overflow-x:auto">
    <table>
      <thead><tr><th>Code</th><th>Window</th><th>FAA NOTAM Notice</th></tr></thead>
      <tbody>{ga_rows}</tbody>
    </table>
  </div>

  <footer>
    <span>Official FAA National Airspace System (NAS) public status feed.</span>
    <span>Auto-generated static build · <a href="api/latest.json">Download Live JSON</a></span>
  </footer>
</div>
<script>
function filterAirports(q){{
  q = q.trim().toLowerCase();
  document.querySelectorAll('#apBody tr').forEach(tr => {{
    tr.style.display = (!q || tr.dataset.key.includes(q)) ? '' : 'none';
  }});
}}
</script>
</body>
</html>"""


def build_airport_page(data: dict, hub: dict) -> str:
    ev_html = []
    for e in hub["events"]:
        badge = e["type"].replace("_", " ")
        details = e.get("reason", "")
        if e["type"] == "GROUND_DELAY":
            details = f'Average {e["avg_delay"]} (Max {e["max_delay"]}) — {details}'
        elif e["type"] == "GROUND_STOP":
            details = f'Expected End: {e["end_time"] or "TBD"} — {details}'
        elif e["type"] == "ARRIVAL_DEPARTURE_DELAY":
            details = f'{e["direction"]} {e["min_delay"]}–{e["max_delay"]} ({e["trend"]}) — {details}'
        ev_html.append(f'<div class="alert-box"><strong>{html.escape(badge)}</strong>: {html.escape(details)}</div>')

    if not ev_html:
        ev_html.append('<div class="meta" style="color:#4ade80">No active FAA Ground Stops, Ground Delay Programs, or Arrival/Departure delays reported for this airport right now.</div>')

    other_links = " · ".join(
        f'<a href="{h["iata"].lower()}.html">{h["iata"]} ({html.escape(h["city"])})</a>'
        for h in data["major_hubs"][:18] if h["iata"] != hub["iata"]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{hub["iata"]} Flight Delays &amp; FAA Status Right Now — {html.escape(hub["name"])} | SkyStatus</title>
<meta name="description" content="Is {hub["iata"]} ({html.escape(hub["city"])}, {hub["state"]}) delayed right now? Live FAA status: {html.escape(hub["status"])}. {html.escape(hub["headline"])}">
<style>{BASE_CSS}</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="brand"><a href="../index.html" style="color:inherit;text-decoration:none">Sky<span>Status</span></a></div>
      <div class="meta"><a href="../index.html">← All 40 Major US Airports &amp; National FAA Board</a></div>
    </div>
    <div class="meta">FAA Feed: <strong>{html.escape(data["faa_update_time"] or data["generated_utc"])}</strong></div>
  </header>

  <h1 style="font-size:1.55rem;margin-bottom:6px">{hub["iata"]} — {html.escape(hub["name"])}</h1>
  <div class="meta" style="margin-bottom:16px">{html.escape(hub["city"])}, {hub["state"]} · Live FAA NAS Status</div>

  <div class="grid">
    <div class="card">
      <div class="k-label">Current FAA Status</div>
      <div class="k-val" style="font-size:1.45rem;color:{hub["color"]}">{html.escape(hub["status"])}</div>
      <div class="meta">{html.escape(hub["headline"])}</div>
    </div>
    <div class="card">
      <div class="k-label">National FAA Disruptions</div>
      <div class="k-val" style="font-size:1.45rem">{data["summary"]["active_ground_stops"]} Stops · {data["summary"]["active_ground_delays"]} GDPs</div>
      <div class="meta">Updated automatically from official FAA NAS XML</div>
    </div>
  </div>

  <div class="ad-slot">Display Ad Slot — Airport Delay Unit</div>

  <h2>Active FAA Advisories &amp; Delays for {hub["iata"]}</h2>
  <div class="card">{"".join(ev_html)}</div>

  <h2>Check Other Major US Airports</h2>
  <div class="card" style="font-size:13px;line-height:1.9">{other_links}</div>

  <footer>
    <span>Official FAA National Airspace System (NAS) feed · Auto-refreshed</span>
    <span><a href="../index.html">Back to National Delay Board</a></span>
  </footer>
</div>
</body>
</html>"""


def main():
    data = collect_faa_status()
    (DIST / "airports").mkdir(parents=True, exist_ok=True)
    (DIST / "api").mkdir(parents=True, exist_ok=True)

    (DIST / "api" / "latest.json").write_text(json.dumps(data, indent=2))
    (DIST / "index.html").write_text(build_index(data))

    urls = [f"{SITE_URL}/"]
    for hub in data["major_hubs"]:
        p = DIST / "airports" / f"{hub['iata'].lower()}.html"
        p.write_text(build_airport_page(data, hub))
        urls.append(f"{SITE_URL}/airports/{hub['iata'].lower()}.html")

    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u in urls:
        sitemap += f"  <url><loc>{u}</loc><lastmod>{data['generated_utc']}</lastmod><changefreq>always</changefreq></url>\n"
    sitemap += "</urlset>\n"
    (DIST / "sitemap.xml").write_text(sitemap)
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")

    print(f"Built SkyStatus static site in {DIST}: index.html + {len(data['major_hubs'])} airport pages + api/latest.json")


if __name__ == "__main__":
    main()
