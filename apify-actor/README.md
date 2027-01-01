# SkyStatus — Live US Airport Delays & FAA Ground Stop API

Clean, normalized JSON API wrapping the official **FAA National Airspace System (NAS)** real-time XML status feed across the top 40 U.S. commercial hub airports.

Live web dashboard: https://astonejr1-glitch.github.io/sky-status/

## What This Actor Returns
- **National Disruption Summary** (`active_ground_stops`, `active_ground_delays`, `active_arr_dep_delays`, `disrupted_major_hubs`)
- **Active FAA Ground Stops** (airport code, reason, expected end time)
- **Active Ground Delay Programs (GDPs)** (average delay, maximum delay, reason)
- **Arrival & Departure Delays** (direction, min/max delay, trend, reason)
- **Top 40 US Commercial Hub Airport Status** (severity score, status pill, active event list per IATA code)
- **Optional General Aviation / VTOL PPR NOTAM Notices**

## Input Parameters
| Field | Type | Default | Description |
|---|---|---|---|
| `airports` | `string[]` | `[]` | Optional 3-letter IATA codes (e.g. `["SFO", "JFK", "ATL"]`). Empty returns full national report + all 40 major hubs. |
| `includeGaNotices` | `boolean` | `false` | Include non-commercial GA/VTOL closure NOTAMs. |

## Popular Use Cases
- **Travel, itinerary, and flight-alert apps** notifying passengers before airline apps update
- **Logistics, air cargo, and crew dispatch** monitoring Ground Stops and Ground Delay Programs
- **AI travel agents & automation workflows** (n8n, Make, Zapier, LangChain) checking airport health in real time
- **Operations dashboards** tracking weather disruptions across US hubs

## Data Source
Official public-domain real-time feed from the U.S. Federal Aviation Administration National Airspace System (FAA NAS).
