import asyncio
import json
import os
from .engine import search_global_tenders


async def main() -> None:
    if os.environ.get("LOCAL_CI_TEST") == "1":
        res = search_global_tenders("energy", limit=10)
        assert len(res["tenders"]) >= 1, f"No tenders fetched: {res}"
        print(json.dumps(res, indent=2)[:2000])
        print("CI SMOKE TEST PASSED")
        return

    from apify import Actor

    async with Actor:
        inp = await Actor.get_input() or {}
        keyword = str(inp.get("keyword") or "energy")
        country = str(inp.get("countryCode") or "")
        limit = int(inp.get("limit") or 15)
        res = search_global_tenders(keyword=keyword, country=country, limit=limit)
        await Actor.push_data(res)
        try:
            await Actor.charge(event_name="tender-radar-lookup", count=1)
        except Exception:
            pass


if __name__ == "__main__":
    asyncio.run(main())
