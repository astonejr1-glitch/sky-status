import asyncio
from apify import Actor
from .core import collect_faa_status


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        ap_filter = {c.upper().strip() for c in inp.get("airports", []) if isinstance(c, str)}
        include_ga = bool(inp.get("includeGaNotices", False))

        data = collect_faa_status()
        if not include_ga:
            data.pop("ga_notices", None)
        if ap_filter:
            data["major_hubs"] = [h for h in data["major_hubs"] if h["iata"] in ap_filter]
            for key in ("ground_stops", "ground_delays", "arrival_departure_delays", "commercial_closures"):
                data[key] = [e for e in data[key] if e["airport"] in ap_filter]

        await Actor.push_data(data)


if __name__ == "__main__":
    asyncio.run(main())
