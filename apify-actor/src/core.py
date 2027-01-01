#!/usr/bin/env python3
"""
SkyStatus Core Engine — Zero-dependency FAA NAS live airport delay & ground-stop parser.
Powers both the static SEO utility website and the Apify Store Actor.
"""

import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

FAA_NAS_URL = "https://nasstatus.faa.gov/api/airport-status-information"

# Top 40 busiest US commercial hub airports: (IATA, Airport Name, City, State)
MAJOR_AIRPORTS = [
    ("ATL", "Hartsfield-Jackson Atlanta International", "Atlanta", "GA"),
    ("DFW", "Dallas/Fort Worth International", "Dallas-Fort Worth", "TX"),
    ("DEN", "Denver International", "Denver", "CO"),
    ("ORD", "Chicago O'Hare International", "Chicago", "IL"),
    ("LAX", "Los Angeles International", "Los Angeles", "CA"),
    ("JFK", "John F. Kennedy International", "New York", "NY"),
    ("LAS", "Harry Reid International", "Las Vegas", "NV"),
    ("MCO", "Orlando International", "Orlando", "FL"),
    ("MIA", "Miami International", "Miami", "FL"),
    ("CLT", "Charlotte Douglas International", "Charlotte", "NC"),
    ("SEA", "Seattle-Tacoma International", "Seattle", "WA"),
    ("PHX", "Phoenix Sky Harbor International", "Phoenix", "AZ"),
    ("EWR", "Newark Liberty International", "Newark", "NJ"),
    ("SFO", "San Francisco International", "San Francisco", "CA"),
    ("IAH", "George Bush Intercontinental", "Houston", "TX"),
    ("BOS", "Boston Logan International", "Boston", "MA"),
    ("FLL", "Fort Lauderdale-Hollywood International", "Fort Lauderdale", "FL"),
    ("MSP", "Minneapolis-Saint Paul International", "Minneapolis", "MN"),
    ("LGA", "LaGuardia Airport", "New York", "NY"),
    ("DTW", "Detroit Metropolitan Wayne County", "Detroit", "MI"),
    ("PHL", "Philadelphia International", "Philadelphia", "PA"),
    ("SLC", "Salt Lake City International", "Salt Lake City", "UT"),
    ("BWI", "Baltimore/Washington International", "Baltimore", "MD"),
    ("DCA", "Ronald Reagan Washington National", "Washington", "DC"),
    ("SAN", "San Diego International", "San Diego", "CA"),
    ("IAD", "Washington Dulles International", "Dulles", "VA"),
    ("TPA", "Tampa International", "Tampa", "FL"),
    ("BNA", "Nashville International", "Nashville", "TN"),
    ("AUS", "Austin-Bergstrom International", "Austin", "TX"),
    ("MDW", "Chicago Midway International", "Chicago", "IL"),
    ("HNL", "Daniel K. Inouye International", "Honolulu", "HI"),
    ("DAL", "Dallas Love Field", "Dallas", "TX"),
    ("PDX", "Portland International", "Portland", "OR"),
    ("STL", "St. Louis Lambert International", "St. Louis", "MO"),
    ("RDU", "Raleigh-Durham International", "Raleigh", "NC"),
    ("HOU", "William P. Hobby Airport", "Houston", "TX"),
    ("SMF", "Sacramento International", "Sacramento", "CA"),
    ("SJC", "San Jose Mineta International", "San Jose", "CA"),
    ("OAK", "San Francisco Bay Oakland International", "Oakland", "CA"),
    ("PIT", "Pittsburgh International", "Pittsburgh", "PA"),
]

AIRPORT_META = {code: {"iata": code, "name": name, "city": city, "state": st} for code, name, city, st in MAJOR_AIRPORTS}


def _txt(el, tag: str) -> str:
    node = el.find(tag)
    if node is None or node.text is None:
        return ""
    return " ".join(node.text.replace("\r", " ").replace("\n", " ").split())


def is_ga_or_military_only_closure(reason: str) -> bool:
    up = reason.upper()
    markers = ("NON SKED TRANSIENT GA", "V-22 VTOL", "F-35 VTOL", "EXC PPR", "EXC 24HR PPR", "EXC 15MIN PPR", "GA ACFT")
    return any(m in up for m in markers)


def collect_faa_status() -> dict:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    req = urllib.request.Request(
        FAA_NAS_URL,
        headers={
            "User-Agent": "SkyStatus/1.0 (FAA Public NAS Status Feed)",
            "Accept": "application/xml,text/xml",
        },
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    faa_update_time = _txt(root, "Update_Time")

    ground_stops = []
    ground_delays = []
    arrival_departure_delays = []
    commercial_closures = []
    ga_notices = []

    for dtype in root.findall("Delay_type"):
        # Ground Stops
        for prog in dtype.findall(".//Ground_Stop_List/Program"):
            ground_stops.append({
                "airport": _txt(prog, "ARPT"),
                "reason": _txt(prog, "Reason"),
                "end_time": _txt(prog, "End_Time"),
                "type": "GROUND_STOP",
            })

        # Ground Delay Programs
        for gd in dtype.findall(".//Ground_Delay_List/Ground_Delay"):
            ground_delays.append({
                "airport": _txt(gd, "ARPT"),
                "reason": _txt(gd, "Reason"),
                "avg_delay": _txt(gd, "Avg"),
                "max_delay": _txt(gd, "Max"),
                "type": "GROUND_DELAY",
            })

        # Arrival / Departure Delays
        for dl in dtype.findall(".//Arrival_Departure_Delay_List/Delay"):
            ad = dl.find("Arrival_Departure")
            direction = ad.attrib.get("Type", "Delay") if ad is not None else "Delay"
            arrival_departure_delays.append({
                "airport": _txt(dl, "ARPT"),
                "reason": _txt(dl, "Reason"),
                "direction": direction,
                "min_delay": _txt(ad, "Min") if ad is not None else "",
                "max_delay": _txt(ad, "Max") if ad is not None else "",
                "trend": _txt(ad, "Trend") if ad is not None else "",
                "type": "ARRIVAL_DEPARTURE_DELAY",
            })

        # Airport Closures (separate full commercial closures from routine GA/VTOL PPR notices)
        for ap in dtype.findall(".//Airport_Closure_List/Airport"):
            reason = _txt(ap, "Reason")
            rec = {
                "airport": _txt(ap, "ARPT"),
                "reason": reason,
                "start": _txt(ap, "Start"),
                "reopen": _txt(ap, "Reopen"),
            }
            if is_ga_or_military_only_closure(reason):
                rec["type"] = "GA_PPR_NOTICE"
                ga_notices.append(rec)
            else:
                rec["type"] = "AIRPORT_CLOSURE"
                commercial_closures.append(rec)

    # Index events per airport code
    events_by_airport = {}
    for bucket in (ground_stops, ground_delays, arrival_departure_delays, commercial_closures, ga_notices):
        for ev in bucket:
            code = ev["airport"]
            if code:
                events_by_airport.setdefault(code, []).append(ev)

    # Build normalized status list for all 40 major US hubs
    hubs = []
    for code, name, city, st in MAJOR_AIRPORTS:
        evs = events_by_airport.get(code, [])
        types = {e["type"] for e in evs}
        if "GROUND_STOP" in types:
            status, color, severity = "GROUND STOP", "#ff3b5c", 4
        elif "AIRPORT_CLOSURE" in types:
            status, color, severity = "CLOSED", "#ff3b5c", 4
        elif "GROUND_DELAY" in types:
            status, color, severity = "GROUND DELAY", "#ff8f2b", 3
        elif "ARRIVAL_DEPARTURE_DELAY" in types:
            status, color, severity = "DELAYS", "#f5be36", 2
        elif "GA_PPR_NOTICE" in types:
            status, color, severity = "NORMAL (GA PPR)", "#4ade80", 1
        else:
            status, color, severity = "NORMAL", "#4ade80", 0

        primary_events = [e for e in evs if e["type"] != "GA_PPR_NOTICE"]
        headline = "Normal commercial operations."
        if primary_events:
            e0 = primary_events[0]
            if e0["type"] == "GROUND_STOP":
                headline = f"Ground Stop: {e0['reason']} (until {e0['end_time'] or 'TBD'})"
            elif e0["type"] == "GROUND_DELAY":
                headline = f"Ground Delay: avg {e0['avg_delay']}, max {e0['max_delay']} ({e0['reason']})"
            elif e0["type"] == "ARRIVAL_DEPARTURE_DELAY":
                headline = f"{e0['direction']} delays {e0['min_delay']}–{e0['max_delay']} ({e0['reason']})"
            elif e0["type"] == "AIRPORT_CLOSURE":
                headline = f"Closure: {e0['reason']}"

        hubs.append({
            "iata": code,
            "name": name,
            "city": city,
            "state": st,
            "status": status,
            "color": color,
            "severity": severity,
            "headline": headline,
            "events": evs,
        })

    # Sort disrupted hubs first for dashboard views while preserving hub list
    disrupted_count = sum(1 for h in hubs if h["severity"] >= 2)
    return {
        "generated_utc": now_iso,
        "faa_update_time": faa_update_time,
        "source": "FAA National Airspace System (NAS) Status",
        "summary": {
            "active_ground_stops": len(ground_stops),
            "active_ground_delays": len(ground_delays),
            "active_arr_dep_delays": len(arrival_departure_delays),
            "commercial_closures": len(commercial_closures),
            "ga_ppr_notices": len(ga_notices),
            "disrupted_major_hubs": disrupted_count,
        },
        "ground_stops": ground_stops,
        "ground_delays": ground_delays,
        "arrival_departure_delays": arrival_departure_delays,
        "commercial_closures": commercial_closures,
        "ga_notices": ga_notices,
        "major_hubs": hubs,
    }


if __name__ == "__main__":
    data = collect_faa_status()
    print(json.dumps({
        "generated_utc": data["generated_utc"],
        "faa_update_time": data["faa_update_time"],
        "summary": data["summary"],
        "ground_delays": data["ground_delays"],
        "ground_stops": data["ground_stops"],
    }, indent=2))
