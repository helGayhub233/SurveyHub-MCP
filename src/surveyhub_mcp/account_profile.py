"""Account-aware field selection based only on documented provider entitlements."""

from __future__ import annotations

from typing import Any


# FOFA's official GoFOFA client identifies these subscription and enterprise
# levels. Legacy, red-team and education levels do not imply a current plan.
FOFA_LEVELS = {0: ("registered", 0), 11: ("personal", 1), 12: ("professional", 2), 13: ("business", 3), 3: ("enterprise", 4), 5: ("enterprise", 4)}
FOFA_RESTRICTED_FIELDS = {
    **{name: 1 for name in ("header_hash", "banner_hash", "banner_fid")},
    **{name: 2 for name in ("cname", "lastupdatetime", "product", "product_category")},
    **{name: 3 for name in ("product.version", "icon_hash", "cert.is_valid", "cname_domain", "body", "cert.is_match", "cert.is_equal")},
    **{name: 4 for name in ("icon", "fid", "structinfo")},
}
ZOOMEYE_RESTRICTED_FIELDS = {
    **{name: 1 for name in ("iconhash_md5", "header_hash", "body_hash")},
    **{name: 2 for name in ("robots_md5", "security_md5", "body", "primary_industry", "sub_industry", "rank")},
}


def profile_from_info(platform: str, result: dict[str, Any]) -> dict[str, Any]:
    """Extract non-sensitive, explicitly identified account capabilities."""
    body = result.get("data") if isinstance(result.get("data"), dict) else {}
    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    profile: dict[str, Any] = {"state": "unknown", "tier": "unknown"}
    if platform == "FOFA":
        from .fofa import FOFA_SEARCH_FIELDS

        raw_level = body.get("vip_level")
        level = int(raw_level) if type(raw_level) is int or isinstance(raw_level, str) and raw_level.isdigit() else None
        identified = FOFA_LEVELS.get(level)
        if identified and not (body.get("isvip") is False and level != 0):
            tier, rank = identified
            profile.update(state="known", tier=tier, vip_level=level, rank=rank)
            profile["allowed_fields"] = [field for field in (part.strip() for part in FOFA_SEARCH_FIELDS.split(",")) if FOFA_RESTRICTED_FIELDS.get(field, 0) <= rank]
        elif level is not None:
            profile["vip_level"] = level
    elif platform == "ZoomEye":
        subscription = data.get("subscription") if isinstance(data.get("subscription"), dict) else {}
        plan = subscription.get("plan")
        ranks = {
            "registered": 0, "free": 0, "basic": 0, "personal": 0,
            "professional": 1, "pro": 1, "business": 2,
            "enterprise": 3, "corporate": 3,
        }
        if isinstance(plan, str) and plan.strip().lower() in ranks:
            from .zoomeye import ZOOMEYE_KNOWN_FIELDS

            tier = plan.strip().lower()
            profile.update(state="known", tier=tier, rank=ranks[tier])
            profile["allowed_fields"] = [field for field in ZOOMEYE_KNOWN_FIELDS.split(",") if ZOOMEYE_RESTRICTED_FIELDS.get(field, 0) <= ranks[tier]]
        elif isinstance(plan, str):
            profile["reported_plan"] = plan
    elif platform.startswith("Hunter"):
        account_type = data.get("type") or data.get("account_type")
        if isinstance(account_type, str):
            lowered = account_type.lower()
            tier = "enterprise" if "企业" in account_type or "enterprise" in lowered else "personal" if "个人" in account_type or "personal" in lowered else None
            if tier:
                from .hunter_enterprise import HUNTER_ENTERPRISE_FIELDS
                from .hunter_personal import HUNTER_PERSONAL_FIELDS

                fields = HUNTER_ENTERPRISE_FIELDS if tier == "enterprise" else HUNTER_PERSONAL_FIELDS
                profile.update(state="known", tier=tier, allowed_fields=[field.strip() for field in fields.split(",")], field_list_complete=False)
            else:
                profile["reported_type"] = account_type
    return profile


async def prepare_account_request(
    platform: str, url: str, kwargs: dict[str, Any], *, auto_fields: bool = False,
) -> tuple[dict[str, Any] | None, dict[str, Any], list[dict[str, Any]]]:
    """Probe the account before a metered call and select supported fields.

    The returned first value is an error payload when the paid request must stop.
    Unknown or undocumented plans are never assigned invented privileges.
    """
    from . import fofa, hunter_enterprise, hunter_personal, quake, zoomeye
    from .common import error_payload

    probes = {
        "FOFA": fofa.get_fofa_user_info,
        "Quake": quake.get_quake_user_info,
        "Hunter Personal": hunter_personal.get_hunter_personal_user_info,
        "Hunter Enterprise": hunter_enterprise.get_hunter_enterprise_user_info,
        "ZoomEye": zoomeye.get_zoomeye_user_info,
    }
    if platform == "DayDayMap":
        profile = {"state": "unknown", "tier": "unknown", "preflight": "unavailable"}
        return None, profile, [{"type": "account_capabilities_unknown", "message": "DayDayMap has no documented account-info endpoint; fields and permissions are checked by the provider."}]
    if platform not in probes:
        return None, {}, []

    info = await probes[platform]()
    if not info.get("ok"):
        return info, {"state": "unavailable", "preflight": "failed"}, []
    profile = profile_from_info(platform, info)
    profile["preflight"] = "passed"
    warnings: list[dict[str, Any]] = []
    if profile["state"] != "known":
        warnings.append({"type": "account_capabilities_unknown", "message": f"{platform} account access was verified, but its field entitlements could not be established. Explicit fields are preserved for provider validation."})

    if platform.startswith("Hunter") and profile["state"] == "known":
        expected = "personal" if platform.endswith("Personal") else "enterprise"
        if profile["tier"] != expected:
            return error_payload(platform=platform, error_type="wrong_hunter_edition", message=f"The account reports the {profile['tier']} edition. Use the matching Hunter tool family.", details={"requested_edition": expected, "configured_edition": profile["tier"], "recommended_tool": f"hunter_{profile['tier']}_search"}), profile, warnings

    request_data = kwargs.get("params") if isinstance(kwargs.get("params"), dict) else kwargs.get("json")
    if not isinstance(request_data, dict):
        return None, profile, warnings
    field_policy = (
        FOFA_RESTRICTED_FIELDS if platform == "FOFA" and (url.endswith("/search/all") or url.endswith("/search/next")) else
        ZOOMEYE_RESTRICTED_FIELDS if platform == "ZoomEye" and url.endswith("/v2/search") else {}
    )
    fields = request_data.get("fields")
    if field_policy and isinstance(fields, str):
        requested = [field.strip() for field in fields.split(",") if field.strip()]
        rank = profile.get("rank") if profile["state"] == "known" else None
        disallowed = [field for field in requested if field in field_policy and (rank is None or field_policy[field] > rank)]
        if disallowed and auto_fields:
            request_data["fields"] = ",".join(field for field in requested if field not in disallowed)
            profile["omitted_default_fields"] = disallowed
        elif disallowed and rank is not None:
            return error_payload(platform=platform, error_type="permission_denied", message="Some requested fields exceed the detected account tier; choose fields available to this account.", details={"account_tier": profile["tier"], "restricted_fields": disallowed}), profile, warnings

    if platform == "Hunter Personal" and profile["state"] == "known" and isinstance(fields, str):
        enterprise_only = {"whois", "body", "vul_list", "ip_type", "cname_target", "mx_target"}
        restricted = [field.strip() for field in fields.split(",") if field.strip() in enterprise_only]
        if restricted:
            warnings.append({"type": "field_entitlement_unverified", "message": "The requested fields are not in the documented personal field list; they were preserved for provider validation.", "details": {"fields": restricted}})
    return None, profile, warnings
