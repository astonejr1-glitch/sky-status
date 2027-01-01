#!/usr/bin/env python3
"""
SkyStatus Static SEO Site Generator.
Writes a complete GitHub Pages / Cloudflare Pages ready site into ./dist/
including index.html, 40 programmatic US hub airport delay pages, privacy.html, api/latest.json, sitemap.xml, robots.txt.
"""

import html
import json
import os
import shutil
import subprocess
from pathlib import Path
from core import collect_faa_status

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
SITE_URL = os.environ.get("SKY_SITE_URL", "https://astonejr1-glitch.github.io/sky-status").rstrip("/")
GOOGLE_SITE_VERIFICATION = os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip()
ADSENSE_CLIENT_ID = os.environ.get("ADSENSE_CLIENT_ID", "").strip()
APIFY_URL = os.environ.get("SKY_APIFY_URL", "").strip()
PAY_WALLETS = [
    ("btc", "BTC", "Bitcoin Network", "#f7931a", os.environ.get("PAY_BTC_ADDR", "").strip()),
    ("sol", "SOL", "Solana Network", "#14f195", os.environ.get("PAY_SOL_ADDR", "").strip()),
    ("eth", "ETH", "Ethereum Mainnet", "#627eea", os.environ.get("PAY_ETH_ADDR", "").strip()),
]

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
.ad-wrap{margin:18px 0;min-height:90px;text-align:center}
.cta-bar{background:linear-gradient(135deg,#0f1a2d,#132338);border:1px solid #223855;border-radius:10px;padding:14px 16px;margin:18px 0;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;font-size:13px}
.btn{display:inline-block;background:var(--accent);color:#04111d;font-weight:700;padding:7px 14px;border-radius:7px;font-size:12.5px}
.btn:hover{text-decoration:none;opacity:0.92}
h2{font-size:1.15rem;margin:24px 0 10px;color:#f8fafc}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:9px 8px;border-bottom:1px solid var(--border)}
th{color:var(--muted);font-size:11px;text-transform:uppercase;letter-spacing:0.06em}
input.search{width:100%;padding:10px 12px;border-radius:8px;border:1px solid var(--border);background:#0b1220;color:var(--text);font-size:14px;margin-bottom:10px}
.alert-box{border-left:4px solid var(--warn);background:#171c2b;padding:10px 14px;border-radius:0 8px 8px 0;margin-bottom:10px;font-size:13.5px}
.alert-box.stop{border-left-color:var(--red)}
.faq-q{font-weight:700;color:#f8fafc;margin-top:10px;font-size:14px}
.faq-a{font-size:13.5px;color:var(--muted);margin-top:3px}
.pay-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin-top:10px}
.pay-card{background:#0b1220;border:1px solid var(--border);border-radius:10px;padding:12px;display:flex;flex-direction:column;align-items:center;text-align:center;gap:8px}
.pay-qr{width:116px;height:116px;background:#fff;padding:6px;border-radius:8px;display:block}
.pay-addr{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:10.5px;color:#cbd5e1;word-break:break-all;background:#111827;padding:6px 8px;border-radius:6px;border:1px solid var(--border);width:100%}
.copy-btn{cursor:pointer;background:#172236;color:#e2e8f0;border:1px solid #2b3f5e;border-radius:6px;padding:6px 12px;font-size:12px;font-weight:600;width:100%}
.copy-btn:hover{background:#1f304c}
footer{margin-top:36px;padding-top:16px;border-top:1px solid var(--border);font-size:12px;color:var(--muted);display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
"""


def head_extras(title: str, desc: str, canonical: str, ld_json: dict) -> str:
    parts = [
        f'<link rel="canonical" href="{html.escape(canonical)}">',
        f'<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="SkyStatus">',
        f'<meta property="og:title" content="{html.escape(title)}">',
        f'<meta property="og:description" content="{html.escape(desc)}">',
        f'<meta property="og:url" content="{html.escape(canonical)}">',
        f'<meta name="twitter:card" content="summary">',
        f'<meta name="twitter:title" content="{html.escape(title)}">',
        f'<meta name="twitter:description" content="{html.escape(desc)}">',
    ]
    if GOOGLE_SITE_VERIFICATION:
        parts.append(f'<meta name="google-site-verification" content="{html.escape(GOOGLE_SITE_VERIFICATION)}">')
    if ADSENSE_CLIENT_ID:
        parts.append(
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={html.escape(ADSENSE_CLIENT_ID)}" crossorigin="anonymous"></script>'
        )
    parts.append(f'<script type="application/ld+json">{json.dumps(ld_json, separators=(",", ":"))}</script>')
    return "\n".join(parts)


def render_ad_unit(slot_name: str) -> str:
    if not ADSENSE_CLIENT_ID:
        return ""
    return (
        f'<div class="ad-wrap" data-slot="{html.escape(slot_name)}">'
        f'<ins class="adsbygoogle" style="display:block" data-ad-client="{html.escape(ADSENSE_CLIENT_ID)}" data-ad-format="auto" data-full-width-responsive="true"></ins>'
        f'<script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>'
        f'</div>'
    )


def render_api_cta(rel_api_path: str) -> str:
    if APIFY_URL:
        btn = f'<a class="btn" href="{html.escape(APIFY_URL)}" rel="noopener" target="_blank">Use Hosted Apify API →</a>'
    else:
        btn = f'<a class="btn" href="{html.escape(rel_api_path)}">Open Live JSON Feed →</a>'
    return (
        '<div class="cta-bar">'
        '<div><strong>Need real-time FAA airport delay JSON for travel apps, dispatch, or logistics?</strong>'
        '<div class="meta">Structured Ground Stops, Ground Delay Programs &amp; top-40 US hub status updated every 10 minutes.</div></div>'
        f'{btn}'
        '</div>'
    )


def render_crypto_pay(rel_prefix: str = "") -> str:
    active = [w for w in PAY_WALLETS if w[4]]
    if not active:
        return ""
    cards = []
    for key, sym, net, color, addr in active:
        qr_path = f"{rel_prefix}qr/{key}.svg"
        cards.append(
            f'<div class="pay-card">'
            f'<span class="pill" style="background:{color}22;color:{color}">{sym} · {html.escape(net)}</span>'
            f'<img class="pay-qr" src="{qr_path}" alt="{sym} payment QR code" loading="lazy">'
            f'<div class="pay-addr">{html.escape(addr)}</div>'
            f'<button class="copy-btn" type="button" onclick="copyWallet(this,\'{html.escape(addr)}\')">Copy {sym} Address</button>'
            f'</div>'
        )
    return (
        '<h2 id="support">Support SkyStatus / Commercial API (BTC · SOL · ETH)</h2>'
        '<div class="card">'
        '<div class="meta">Keep live 10-minute FAA NAS telemetry free and ad-light — or fund commercial API usage directly via crypto:</div>'
        f'<div class="pay-grid">{"".join(cards)}</div>'
        '</div>'
    )


COPY_JS = """
function copyWallet(btn, addr){
  const orig = btn.textContent;
  const done = () => { btn.textContent = 'Copied ✓'; setTimeout(() => { btn.textContent = orig; }, 1600); };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(addr).then(done).catch(() => { prompt('Copy address:', addr); });
  } else {
    prompt('Copy address:', addr);
  }
}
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

    title = "Live US Airport Delays & FAA Ground Stops Right Now — SkyStatus"
    desc = (
        f'Live official FAA National Airspace System airport delay tracker: {s["active_ground_stops"]} ground stops, '
        f'{s["active_ground_delays"]} ground delay programs, and live status for 40 major US hub airports updated every 10 minutes.'
    )
    canonical = f"{SITE_URL}/"
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "SkyStatus",
                "url": canonical,
                "description": desc,
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": "Are there any FAA airport ground stops right now?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": f'There are currently {s["active_ground_stops"]} active FAA Ground Stops and {s["active_ground_delays"]} Ground Delay Programs affecting {s["disrupted_major_hubs"]} of the top 40 US hub airports.',
                        },
                    },
                    {
                        "@type": "Question",
                        "name": "How often is SkyStatus airport delay data updated?",
                        "acceptedAnswer": {
                            "@type": "Answer",
                            "text": "SkyStatus refreshes directly from the official FAA National Airspace System (NAS) XML feed every 10 minutes.",
                        },
                    },
                ],
            },
        ],
    }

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
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{head_extras(title, desc, canonical, ld)}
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

  {render_ad_unit("top-national-leaderboard")}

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

  {render_api_cta("api/latest.json")}
  {render_crypto_pay("")}

  <footer>
    <span>Official FAA National Airspace System (NAS) public status feed.</span>
    <span><a href="api/latest.json">Live JSON</a> · <a href="#support">Pay with BTC/SOL/ETH</a> · <a href="privacy.html">About &amp; Privacy</a></span>
  </footer>
</div>
<script>
function filterAirports(q){{
  q = q.trim().toLowerCase();
  document.querySelectorAll('#apBody tr').forEach(tr => {{
    tr.style.display = (!q || tr.dataset.key.includes(q)) ? '' : 'none';
  }});
}}
{COPY_JS}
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

    title = f'{hub["iata"]} Flight Delays & FAA Status Right Now — {hub["name"]} | SkyStatus'
    desc = f'Is {hub["iata"]} ({hub["city"]}, {hub["state"]}) delayed right now? Live FAA status: {hub["status"]}. {hub["headline"]}'
    canonical = f'{SITE_URL}/airports/{hub["iata"].lower()}.html'
    ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f'Is {hub["iata"]} ({hub["name"]}) experiencing flight delays right now?',
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f'Current official FAA status for {hub["iata"]} ({hub["city"]}, {hub["state"]}) is "{hub["status"]}": {hub["headline"]}',
                },
            },
            {
                "@type": "Question",
                "name": f'Is there a Ground Stop at {hub["iata"]} right now?',
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f'{"Yes, an active FAA Ground Stop is reported for " + hub["iata"] + "." if any(e["type"] == "GROUND_STOP" for e in hub["events"]) else "No active FAA Ground Stop is currently reported for " + hub["iata"] + "."}',
                },
            },
        ],
    }

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{head_extras(title, desc, canonical, ld)}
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

  {render_ad_unit("airport-delay-unit")}

  <h2>Active FAA Advisories &amp; Delays for {hub["iata"]}</h2>
  <div class="card">{"".join(ev_html)}</div>

  <h2>{hub["iata"]} Live Delay FAQ</h2>
  <div class="card">
    <div class="faq-q">Is {hub["iata"]} delayed right now?</div>
    <div class="faq-a">Live FAA status for {html.escape(hub["name"])} ({hub["iata"]}) is <strong>{html.escape(hub["status"])}</strong> — {html.escape(hub["headline"])}.</div>
    <div class="faq-q">What causes FAA Ground Stops &amp; Ground Delay Programs?</div>
    <div class="faq-a">FAA Air Traffic Control issues Ground Stops (temporary departure holds) and Ground Delay Programs (average arrival spacing) during severe thunderstorms, low ceilings, high wind, runway maintenance, or peak airspace volume.</div>
  </div>

  <h2>Check Other Major US Airports</h2>
  <div class="card" style="font-size:13px;line-height:1.9">{other_links}</div>

  {render_api_cta("../api/latest.json")}
  {render_crypto_pay("../")}

  <footer>
    <span>Official FAA National Airspace System (NAS) feed · Auto-refreshed every 10 min</span>
    <span><a href="../index.html">National Delay Board</a> · <a href="#support">BTC/SOL/ETH</a> · <a href="../privacy.html">About &amp; Privacy</a></span>
  </footer>
</div>
<script>{COPY_JS}</script>
</body>
</html>"""


def build_privacy_page(data: dict) -> str:
    title = "About & Privacy Policy — SkyStatus"
    desc = "About SkyStatus live official FAA airport delay board, public-domain data attribution, and privacy policy."
    canonical = f"{SITE_URL}/privacy.html"
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": canonical}
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{head_extras(title, desc, canonical, ld)}
<style>{BASE_CSS}</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="brand"><a href="index.html" style="color:inherit;text-decoration:none">Sky<span>Status</span></a></div>
      <div class="meta"><a href="index.html">← Back to National Airport Delay Board</a></div>
    </div>
    <div class="meta">Updated: <strong>{html.escape(data["generated_utc"])}</strong></div>
  </header>

  <h1 style="font-size:1.5rem;margin-bottom:14px">About SkyStatus &amp; Privacy Policy</h1>
  <div class="card" style="font-size:14px;color:var(--muted)">
    <p style="margin-bottom:12px"><strong>About:</strong> SkyStatus automatically ingests the public-domain U.S. Federal Aviation Administration National Airspace System (FAA NAS) status feed every 10 minutes to display active Ground Stops, Ground Delay Programs, Arrival/Departure delays, and hub airport conditions across the top 40 U.S. commercial airports.</p>
    <p style="margin-bottom:12px"><strong>No Personal Data Collected:</strong> SkyStatus is a static informational web site. We do not require accounts, do not track individual flights or itineraries, and do not collect or sell personal information.</p>
    <p style="margin-bottom:12px"><strong>Third-Party Advertising &amp; Hosting:</strong> Static pages are served via GitHub Pages. When third-party advertising networks (such as Google AdSense) are enabled, those partners may use cookies to serve relevant ads; visitors can manage ad personalization via Google Ad Settings.</p>
    <p><strong>Disclaimer:</strong> Flight status data is provided for informational purposes. Always confirm boarding times and gate updates directly with your airline.</p>
  </div>

  <footer>
    <span>Official FAA NAS public-domain telemetry</span>
    <span><a href="index.html">Back to National Delay Board</a></span>
  </footer>
</div>
</body>
</html>"""


def generate_qr_assets() -> None:
    qr_dir = DIST / "qr"
    qr_dir.mkdir(parents=True, exist_ok=True)
    qrencode_bin = shutil.which("qrencode")
    for key, _sym, _net, _col, addr in PAY_WALLETS:
        if addr and qrencode_bin:
            subprocess.run(
                [qrencode_bin, "-t", "SVG", "-m", "2", "--svg-path", "-o", str(qr_dir / f"{key}.svg"), addr],
                check=True,
            )


def main():
    data = collect_faa_status()
    (DIST / "airports").mkdir(parents=True, exist_ok=True)
    (DIST / "api").mkdir(parents=True, exist_ok=True)
    generate_qr_assets()

    (DIST / "api" / "latest.json").write_text(json.dumps(data, indent=2))
    (DIST / "index.html").write_text(build_index(data))
    (DIST / "privacy.html").write_text(build_privacy_page(data))

    urls = [f"{SITE_URL}/", f"{SITE_URL}/privacy.html"]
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

    print(f"Built SkyStatus static site in {DIST}: index.html + {len(data['major_hubs'])} airport pages + privacy.html + api/latest.json")


if __name__ == "__main__":
    main()
