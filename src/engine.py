"""
EU & Global Public Tenders Radar MCP Engine (100% Python stdlib core).
Queries official public procurement APIs (World Bank Procurement API + EU TED Search API v3)
with zero brittle browser scraping.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

USER_AGENT = "UncelimAll-Global-Tenders-MCP/1.0"


def fetch_worldbank_tenders(keyword: str, country: str = "", limit: int = 15) -> list[dict[str, Any]]:
    try:
        params = {
            "format": "json",
            "qterm": keyword,
            "rows": str(min(50, max(5, limit))),
        }
        if country.strip():
            params["countryname_exact"] = country.strip()
        url = "https://search.worldbank.org/api/v2/procnotices?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        notices = data.get("procnotices") or []
        out: list[dict[str, Any]] = []
        for n in notices[:limit]:
            if not isinstance(n, dict):
                continue
            out.append({
                "source": "world_bank",
                "id": str(n.get("id") or ""),
                "title": str(n.get("notice_text") or n.get("project_name") or n.get("bid_description") or "")[:220],
                "projectName": str(n.get("project_name") or ""),
                "country": str(n.get("countryname") or ""),
                "noticeType": str(n.get("notice_type") or ""),
                "procurementMethod": str(n.get("procurement_method_name") or ""),
                "publishedDate": str(n.get("noticedate") or ""),
                "deadlineDate": str(n.get("submission_date") or ""),
                "url": f"https://projects.worldbank.org/en/projects-operations/procurement-detail/{n.get('id')}" if n.get("id") else "",
            })
        return out
    except Exception:
        return []


def fetch_eu_ted_tenders(keyword: str, limit: int = 10) -> list[dict[str, Any]]:
    try:
        url = "https://api.ted.europa.eu/v3/notices/search"
        payload = {
            "query": f"FT ~ ({keyword})",
            "fields": ["publication-number", "notice-title", "buyer-name", "publication-date", "deadline-receipt-tender-date-lot"],
            "limit": min(25, max(1, limit)),
            "scope": "ACTIVE",
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"User-Agent": USER_AGENT, "Content-Type": "application/json", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        notices = data.get("notices") or []
        out: list[dict[str, Any]] = []
        for n in notices[:limit]:
            if not isinstance(n, dict):
                continue
            pub_no = str(n.get("publication-number") or "")
            raw_title = n.get("notice-title")
            if isinstance(raw_title, dict):
                title = str(raw_title.get("eng") or next(iter(raw_title.values()), ""))
            else:
                title = str(raw_title or "")
            raw_buyer = n.get("buyer-name")
            if isinstance(raw_buyer, dict):
                first_b = next(iter(raw_buyer.values()), "")
                buyer = str(first_b[0] if isinstance(first_b, list) and first_b else first_b)
            else:
                buyer = str(raw_buyer or "")
            out.append({
                "source": "eu_ted",
                "id": pub_no,
                "title": title[:220],
                "buyer": buyer[:140],
                "publishedDate": str(n.get("publication-date") or ""),
                "deadlineDate": str(n.get("deadline-receipt-tender-date-lot") or ""),
                "url": f"https://ted.europa.eu/en/notice/-/detail/{pub_no}" if pub_no else "",
            })
        return out
    except Exception:
        return []


def search_global_tenders(keyword: str, country: str = "", limit: int = 15) -> dict[str, Any]:
    wb = fetch_worldbank_tenders(keyword, country=country, limit=limit)
    ted = fetch_eu_ted_tenders(keyword, limit=min(10, limit))
    combined = (ted + wb)[:limit]
    return {
        "fetchedAtUtc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "keyword": keyword,
        "countryFilter": country,
        "counts": {"eu_ted": len(ted), "world_bank": len(wb), "returned": len(combined)},
        "tenders": combined,
    }
