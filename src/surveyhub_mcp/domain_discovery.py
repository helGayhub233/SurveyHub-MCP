"""Bounded, deterministic multi-source discovery for a domain seed."""

from __future__ import annotations

import asyncio
import ipaddress
import re
from datetime import date, timedelta
from typing import Annotated, Any, Literal

from mcp.server import MCPServer
from pydantic import Field

from . import daydaymap, fofa, hunter_enterprise, hunter_personal, quake, zoomeye
from .common import (
    METERED_READ_ONLY_REMOTE_TOOL,
    StructuredToolResult,
    error_payload,
    mcp_tool_result,
    platform_key,
    record_container,
)


def _domain(value: str) -> str | None:
    """Accept a bare DNS name; reject URLs, IPs, query syntax, and wildcards."""
    try:
        name = value.strip().rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        return None
    if len(name) > 253 or "." not in name:
        return None
    if not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in name.split(".")):
        return None
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return name
    return None


def _identity(record: Any) -> tuple[str, str, int] | None:
    """Merge only records with the same unambiguous IP, port, and domain."""
    if not isinstance(record, dict) or not isinstance(record.get("domain"), str):
        return None
    domain = _domain(record["domain"])
    try:
        address = str(ipaddress.ip_address(record.get("ip")))
        port = int(record.get("port"))
    except (ValueError, TypeError):
        return None
    if domain is None or not 1 <= port <= 65535:
        return None
    return address, domain, port


def _coverage_gap(source: dict[str, Any]) -> bool:
    """Report missing credentials, failed sources, and unconfirmed account entitlements."""
    if source["status"] not in {"ok", "edition_not_selected"}:
        return True
    profile = source.get("account_profile") or {}
    return bool(
        profile.get("preflight") in {"unavailable", "failed"}
        or profile.get("state") == "unknown"
        or profile.get("omitted_default_fields")
    )


async def discover_domain(
    *, domain: str, max_records: int = 100,
    hunter_edition: Literal["auto", "personal", "enterprise"] = "auto",
) -> dict[str, Any]:
    target = _domain(domain)
    if target is None:
        return error_payload(platform="SurveyHub", error_type="validation_error", message="Provide a bare domain name, such as example.com; URLs, IPs, and query expressions are not accepted.")

    today = date.today()
    start = (today - timedelta(days=365)).isoformat()
    end = today.isoformat()
    hunter_personal_key = hunter_personal._hunter_key()
    hunter_enterprise_key = hunter_enterprise._hunter_key()
    ambiguous_hunter = bool(hunter_personal_key and hunter_personal_key == hunter_enterprise_key and hunter_edition == "auto")

    sources: list[dict[str, Any]] = []
    configured = [
        ("FOFA", bool(platform_key("FOFA_KEY"))),
        ("Quake", bool(platform_key("QUAKE_KEY"))),
        ("Hunter Personal", bool(hunter_personal_key) and hunter_edition != "enterprise" and not ambiguous_hunter),
        ("Hunter Enterprise", bool(hunter_enterprise_key) and hunter_edition != "personal" and not ambiguous_hunter),
        ("ZoomEye", bool(platform_key("ZOOMEYE_API_KEY"))),
        ("DayDayMap", bool(platform_key("DAYDAYMAP_API_KEY"))),
    ]
    active = [name for name, available in configured if available]
    for name, available in configured:
        if not available:
            if name.startswith("Hunter") and ambiguous_hunter:
                status = "ambiguous_edition"
            elif name.startswith("Hunter") and hunter_edition != "auto" and not name.lower().endswith(hunter_edition):
                status = "edition_not_selected"
            else:
                status = "missing_credentials"
            sources.append({"platform": name, "status": status})

    if not active:
        return error_payload(
            platform="SurveyHub", error_type="no_available_sources",
            message="No configured source can be searched. Configure a platform key or choose the Hunter edition when using a shared key.",
            details={"sources": sources},
        )

    base, extra = divmod(max_records, len(active))
    allocations: dict[str, int] = {}
    for index, name in enumerate(active):
        share = base + (index < extra)
        if name.startswith("Hunter"):
            share = max((allowed for allowed in (10, 50, 100) if allowed <= share), default=0)
        allocations[name] = share

    async def run_source(name: str) -> tuple[dict[str, Any], list[Any]]:
        size = allocations[name]
        if size == 0:
            return {"platform": name, "status": "skipped_budget", "requested_size": 0}, []
        if name == "FOFA":
            result = await fofa.search_fofa(query=f'domain="{target}"', size=size, full=False)
        elif name == "Quake":
            # Quake documents explicit time parameters as paid-only. Its free
            # default covers one year; paid-account default range is unverified.
            result = await quake.search_quake_service(query=f'domain:"{target}"', size=size)
        elif name == "Hunter Personal":
            result = await hunter_personal.search_hunter_personal(query=f'domain.suffix="{target}"', page_size=size, start_time=start, end_time=end, exact_search=False)
        elif name == "Hunter Enterprise":
            result = await hunter_enterprise.search_hunter_enterprise(query=f'domain.suffix="{target}"', page_size=size, start_time=start, end_time=end, exact_search=False)
        elif name == "ZoomEye":
            result = await zoomeye.search_zoomeye_assets(query=f'domain="{target}" && after="{start}"', pagesize=size, sub_type="all")
        else:
            result = await daydaymap.search_daydaymap(query=f'domain="{target}" && time>"{start}"', page_size=size)

        status: dict[str, Any] = {
            "platform": name,
            "status": "ok" if result.get("ok") else "preflight_failed" if result.get("meta", {}).get("account_profile", {}).get("preflight") == "failed" else "search_failed",
            "requested_size": size,
            "preflight": result.get("meta", {}).get("account_profile", {}).get("preflight", "unknown"),
            "account_profile": result.get("meta", {}).get("account_profile"),
            "quota_sufficiency": "unknown",
            "time_range": "provider_default_unverified" if name == "Quake" else "one_year_requested",
            "executed_query": result.get("meta", {}).get("executed_query"),
            "completeness": result.get("completeness", "unknown"),
            "next_action": result.get("next_action", "unknown"),
            "pagination": result.get("pagination"),
            "execution": result.get("meta", {}).get("execution"),
            "error": result.get("error"),
        }
        if not result.get("ok"):
            return status, []
        container = record_container(result.get("data"))
        records = list(container[0]) if container else []
        status["provider_returned_count"] = len(records)
        if len(records) > size:
            status["omitted_over_budget"] = len(records) - size
            records = records[:size]
        if name == "FOFA":
            fields = result.get("meta", {}).get("fields") or []
            records = [dict(zip(fields, item)) if isinstance(item, list) else item for item in records]
        return status, records

    async def guarded_source(name: str) -> tuple[dict[str, Any], list[Any]]:
        try:
            return await run_source(name)
        except Exception as error:
            return {"platform": name, "status": "internal_error", "error": {"type": type(error).__name__, "message": "Source failed unexpectedly; inspect server diagnostics."}}, []

    outcomes = await asyncio.gather(*(guarded_source(name) for name in active))
    assets: list[dict[str, Any]] = []
    by_identity: dict[tuple[str, str, int], dict[str, Any]] = {}
    for status, records in outcomes:
        sources.append(status)
        for record in records:
            identity = _identity(record)
            evidence = {"source": status["platform"], "record": record}
            if identity is not None and identity in by_identity:
                by_identity[identity]["evidence"].append(evidence)
                continue
            asset: dict[str, Any] = {"evidence": [evidence]}
            if identity is not None:
                asset.update(ip=identity[0], domain=identity[1], port=identity[2])
                by_identity[identity] = asset
            assets.append(asset)

    if not any(item["status"] == "ok" for item in sources):
        return error_payload(platform="SurveyHub", error_type="no_successful_sources", message="No source completed a search; inspect the per-source status before retrying.", details={"sources": sources})

    provider_default_sources = [
        item["platform"] for item in sources if item.get("time_range") == "provider_default_unverified"
    ]
    requested_time_filter_sources = [
        item["platform"] for item in sources if item.get("time_range") == "one_year_requested"
    ]
    return {
        "ok": True,
        "platform": "SurveyHub",
        "data": {
            "target": target,
            "window": {
                "from": start,
                "to": end,
                "scope": "requested",
                "requested_time_filter_sources": requested_time_filter_sources,
                "provider_default_sources": provider_default_sources,
            },
            "max_records": max_records,
            "requested_records": sum(allocations.values()),
            "results": assets,
            "sources": sources,
            "coverage_gaps": [item["platform"] for item in sources if _coverage_gap(item)],
        },
        "meta": {"domain_discovery": True},
        "warnings": ([{
            "type": "time_window_unverified",
            "message": "Some sources did not apply the requested one-year window; their provider-default range applies and remains unverified.",
            "details": {"sources": provider_default_sources},
        }] if provider_default_sources else None),
    }


def register_domain_discovery_tool(server: MCPServer) -> None:
    @server.tool(
        name="surveyhub_discover_domain",
        title="Discover a Domain Across Configured Sources",
        description=(
            "Use for a bare domain or root-domain asset discovery across configured sources. "
            "Checks account access where available, searches one page per source in native syntax, "
            "enforces a 100-record maximum across requests, and reports source gaps. Requests a "
            "one-year window where the provider supports it; Quake uses its provider-default range, "
            "which is reported as unverified. Searches can consume provider credits, especially "
            "Hunter equity points. "
            "Shared Hunter keys require the caller to select the account edition. This is a bounded "
            "first-page search, not an exhaustive traversal or ownership verification."
        ),
        annotations=METERED_READ_ONLY_REMOTE_TOOL,
    )
    async def surveyhub_discover_domain(
        domain: Annotated[str, Field(min_length=1, description="Bare domain, for example example.com; no URL or query expression.")],
        max_records: Annotated[int, Field(ge=1, le=100, description="Total maximum requested provider records across all sources.")] = 100,
        hunter_edition: Annotated[Literal["auto", "personal", "enterprise"], Field(description="Choose the Hunter account edition for a shared key; auto skips ambiguous shared keys.")] = "auto",
    ) -> StructuredToolResult:
        return mcp_tool_result(await discover_domain(domain=domain, max_records=max_records, hunter_edition=hunter_edition))
