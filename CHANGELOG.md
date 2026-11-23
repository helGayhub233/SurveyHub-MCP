# Changelog

All notable changes to SurveyHub-MCP will be documented in this file.

## [1.22.0.post2] - 2026-11-23

### Added

- Allow opt-in legacy `initialize` handshakes with `SURVEYHUB_ALLOW_LEGACY_INITIALIZE=1`. The default remains modern-only MCP `2026-07-28` over `server/discover`; when enabled, the SDK negotiates the client-requested legacy version and serves the same tool catalog and response contracts.

### Verification

- `unittest discover -s tests`: 95 tests pass.

## [1.22.0.post1] - 2026-11-22

### Changed

- Rebuild the 1.22.0 artifacts without the internal review documents `docs/mcp-tool-checklist.md` and `docs/audit-example-com-2026-11-21.md`, which are now local-only. No runtime or API changes; this release supersedes the yanked 1.22.0 upload.

### Verification

- `unittest discover -s tests`: 94 tests pass.
- `scripts/test_release_1_22.py`: 20 tests pass.

## [1.22.0] - 2026-11-22

### Breaking

- Serve only MCP `2026-07-28` over stdio. Every `initialize` request, including the 2024-11-05 through 2025-11-25 handshakes and a modern-version initialize, now returns JSON-RPC `-32022` with `data={"supported":["2026-07-28"],"requested":"<client version>"}`. Clients must use `server/discover` and per-request `_meta`; a connection rejected during `initialize` must be reconnected.
- Remove `logging/setLevel` and connection-level log filtering. The `logging` capability is no longer advertised, `logging/setLevel` returns `-32601`, and logs are emitted only when a request opts in via `_meta["io.modelcontextprotocol/logLevel"]`.
- Do not advertise change subscriptions. With a static in-process catalog, `tools.list_changed`, `prompts.list_changed`, and `resources.subscribe` are false; `subscriptions/listen` is not served.

### Added

- Add a modern-only protocol gate middleware. It rejects the legacy handshake and every request from a legacy-era connection with typed `-32022` data, and closes the `notifications/initialized` bypass.
- Add `surveyhub_discover_domain` for bounded, account-aware first-page searches across configured sources. A single call allocates at most 100 requested records, preserves per-source status and query evidence, and merges records only when IP, domain, and port all match. Shared Hunter credentials require an explicit edition; source failures do not cancel other sources.
- Inspect account information before metered JSON requests. FOFA and ZoomEye select default fields from confirmed account tiers, Hunter checks the account edition, and each response exposes an `account_profile`. Unknown entitlements retain explicitly requested fields for provider validation; DayDayMap reports that no account-info endpoint is documented.
- Support ZoomEye `sub_type=all` and a regional `CN_ZOOMEYE_API_BASE_URL` restricted to the provider's `.org` and `.ai` hosts; never automatically forward credentials across regions.
- Add repeatable offline domain-discovery and account-entitlement regressions under `scripts/`.

### Changed

- Declare `mcp-types>=2.3.0,<3` explicitly because the protocol gate imports it directly.
- Preserve native Hunter queries by default; opt in to exact-match rewriting with `exact_search=true`. Use `domain.suffix=` for domain discovery and omit batch-only `assets_limit` from normal Hunter searches.
- Keep advanced FOFA and ZoomEye fields available. Account-aware defaults include FOFA `icon_hash` for confirmed Business/Enterprise accounts and ZoomEye `iconhash_md5` for confirmed Professional-or-higher plans. Known insufficient tiers receive a permission error before a paid search; unknown tiers retain explicit requests.
- Preserve Quake fields absent from the local reference and warn that their support is unverified, instead of silently removing them. Domain discovery uses Quake's provider-default time range because explicit time filters are documented as paid-only.
- Validate tool arguments against the published JSON Schema before execution and declare the `jsonschema` dependency explicitly.

### Fixed

- Classify FOFA `[-700]` and HTTP 401/403/429 responses, and recognize documented Quake symbolic business codes. A Quake rate-limit business response activates the local cooldown without replaying a paid request automatically.
- Redact credential-bearing HTTPX URL parameters and provider error messages; remove the current API token from Quake account-info output.
- Stop a metered search when account preflight fails, without reporting an empty asset result or sending the paid request.
- Redact provider body-level rate-limit messages, download error payloads, and non-JSON text fallbacks, and classify the observed FOFA field-permission code `820001` as `permission_denied`.
- Classify HTTP 402 (`credits_insufficient`) as `insufficient_credits`.
- Label the domain-discovery window as requested-only, list sources that fall back to their provider-default range, and report unavailable or unknown account entitlements in `coverage_gaps`.

### Verification

- `unittest discover -s tests`: 94 tests pass.
- `scripts/test_release_1_22.py`: 20 tests pass.
- Modern `server/discover` reports `supportedVersions=["2026-07-28"]` and 33 tools; the four legacy versions receive `-32022`.
- On 2026-11-21, unauthenticated or deliberately invalid-key requests reached FOFA, Quake, Hunter, ZoomEye `.org`, and DayDayMap official endpoints. ZoomEye `.ai` timed out during TLS connection from the test environment. Successful authenticated searches, account tiers, field access, and billing were not verified because no real credentials were supplied.
- On 2026-11-22, configured FOFA, Quake, Hunter Enterprise, Hunter Personal, ZoomEye, and DayDayMap credentials reached the official endpoints. One bounded discovery call issued one first-page search per configured source. The FOFA account reported `vip_level=2` and received `[820001]` for `icon_hash`; Quake returned `q3015` for a malformed query. The Hunter Personal account returned an 8-record first page and preserved the native query; a `whois` field request was preserved locally and rejected by the provider with a field-permission message. The ZoomEye account reported `plan=Free`, and its search was rejected with HTTP 402 `credits_insufficient`, so a successful ZoomEye search and paid field access remain unverified; `.ai` rejected `API-KEY`, Bearer, and raw Authorization headers with 401. Per-request billing fields are documented for FOFA (`consumed_fpoint`/`required_fpoints`), Hunter (`consume_quota`/`rest_quota`), and ZoomEye (`billing`), but were not reconciled against account balances in this audit; Quake and DayDayMap expose balances only in account or personal-center views.

## [1.21.0] - 2026-10-15

### Changed

- Compact repeated output-schema annotations while retaining self-contained validation constraints; expose the complete documented schema at `surveyhub://reference/response-schema` and shorten aggregate startup instructions.
- Publish SEP-2549 freshness hints for discovery, catalogs, and static reference reads; keep credential-dependent tools/discovery private and allow per-method constructor overrides.
- Reject unknown tool arguments instead of silently ignoring them, advertise `additionalProperties=false`, and provide the repository website in server metadata.
- Upgrade the MCP Python SDK minimum to `2.3.0` and synchronize the lockfile and README version references.
- Add Hunter Personal credentials to all MCP configuration examples, default the Enterprise credential to empty, and clarify account-specific variables in the environment template.
- Normalize provider business failures into MCP errors before caching or publishing execution receipts; count Hunter `arr` records, recognize FOFA totals, and expose typed pagination controls without guessing cursor offsets or exact totals.
- Bound each public tool payload to 64 KiB and large data strings to 4096 characters plus a truncation marker; distinguish local clipping with `meta.output`, `output_truncated`, and `next_action=refine_query`.
- Partition request fingerprints by credential identity and uploaded file content. Protect FOFA Host/Stats and Hunter batch creation with the request ledger; never infer billed attempts from successful HTTP attempts.
- Coordinate FOFA account and endpoint limits atomically across local processes; include account-info calls, share Quake limits, and add explicitly local one-second safeguards for ZoomEye and DayDayMap. Hunter editions share a bucket when their credential matches.
- Unify FOFA search defaults, expose mutually exclusive query inputs in JSON Schema, validate ZoomEye Base64 inputs, and keep tool discovery ordering deterministic.
- Make Hunter downloads refuse existing paths by default; `overwrite=true` explicitly permits an atomic replacement. JSON status/error responses do not create export files.

### Fixed

- Normalize SDK argument-validation failures, unknown tools, anticipated execution errors, and unexpected tool exceptions into `SurveyHubResponse` with matching text/structured output and stable error categories; preserve protocol errors and cancellation.
- Omit the deprecated logging capability from modern discovery while preserving legacy `logging/setLevel`; filter modern logs using public request metadata instead of SDK-private log state.
- Keep `safe_only` retries limited to confirmed pre-send failures; HTTP/business 429 retries require explicit aggressive mode and an operation that permits replay. Never retry non-idempotent batch creation on 429.
- Do not cache confirmed business failures as successes or mark a timeout in the local request queue as a sent request. Missing business status, empty responses, and malformed JSON remain indeterminate and are protected from blind replay.

## [1.20.0] - 2026-09-11

### Added

- Added top-level `returned_count`, `truncated`, `completeness`, and `next_action` fields to search responses, with provider pagination signals promoted into the stable response envelope.
- Added local Hunter batch CSV budgets: input files are limited to 5 MiB and 100 rows by default, with an explicit `max_input_rows` override bounded by each edition's provider limit.
- Added glama.json maintainer declaration.
- Added the full resilience, schema, budget, and pagination regression suite to the development tree.
- Added Quake tools covering the official host-data API family and similar-icon aggregation added upstream in 2026: quake_host_filterable_fields, quake_host_search, quake_host_scroll, quake_host_aggregation_fields, quake_host_aggregation, and quake_similar_icon (MD5 favicon + similarity threshold). Host include/exclude fields are validated against the host filterable list; host payloads omit the service-only latest field.
- Added the single-target discovery workflow: infer the target node, query every configured source in one batch, default to the last 1 year, classify icon hashes as official or vendor provenance, and merge/deduplicate the final relationship graph.
- Added a stable target/asset/relationship/icon-evidence/coverage output contract to the search-planning prompt.

### Changed

- Upgraded the pinned MCP Python SDK from 2.0.0 to 2.2.0 and declared the `cli` extra in the package dependency.
- Capped high-volume single calls at 1000 results or aggregation buckets for FOFA, ZoomEye, DayDayMap, and Quake aggregation tools.
- Defaulted Hunter batch exports to an `assets_limit` of 100 and required an explicit user budget before larger collection or export operations.
- Constrained aggregate search and planning guidance to one bounded page per platform, at most three derived pivots, and 100 total records unless the user explicitly requests exhaustive collection or export.
- Search tool descriptions now declare each platform's asset-correlation pivot syntax (domain/IP/ICP/icon/TLS) and instruct probing remaining quota via the matching user_info tool before metered calls.
- Aggregate server instructions now embed a multi-source discovery workflow: the domain -> IP -> ICP -> icon hash -> TLS fingerprint correlation chain, runtime platform configuration status, quota pre-check guidance, and the DayDayMap error-2004 caveat (no user_info tool).
- The surveyhub_search_plan prompt now emits a multi-platform correlation plan covering source selection, quota probes, seed queries, cross-platform pivoting, and de-duplication.
- Encoded the official asset-correlation formula (ICP unit name <-> domain <-> IP <-> certificate fingerprint <-> icon hash) into aggregate server guidance and the search-planning prompt, including per-platform node support and sibling-node derivation for unsupported seed nodes.
- FOFA correlation searches now return domain, IP, ICP, icon hash, and certificate fields by default.
- ZoomEye searches now return hostname and SSL JARM/JA3S pivot fields by default, while documenting Professional-only icon hash output as an explicit opt-in.
- Quake and Hunter tool descriptions now expose certificate SHA256/SPKI query pivots; DayDayMap now documents that SSL details can return SHA256 but only certificate MD5 is queryable.
- Provider `data` output schemas now declare portable JSON container types instead of an unconstrained `any` schema.

### Fixed

- Search failures and conflicting pagination evidence no longer claim a complete dataset or recommend another page.
- Hunter batch validation failures now return structured errors and never send a remote task request after local validation fails.

## [1.19.0] - 2026-08-03

### Added

- Added top-level response `meta` and `warnings` for executed queries, HTTP attempts, and provider diagnostics.
- Added `meta.execution` receipts with credential-safe request fingerprints, transport state, retry safety, quota risk, and completeness.
- Added a SQLite request ledger and short-lived response reuse to suppress duplicate metered searches across MCP processes.
- Added MCP progress notifications and credential-safe structured execution logs, including legacy `2025-11-25` `logging/setLevel` support.
- Added local Quake `include`/`exclude` filtering against the official service filterable-fields list.
- Added a Quake warning when retries may have caused duplicate provider quota consumption.

### Changed

- Hunter searches default to converting `field="value"` into `field=="value"`; callers can set `exact_search=false` to preserve native contains semantics.
- The aggregate server now exposes only the configured Hunter edition when a version-specific key is present, while retaining both editions for discovery when no Hunter key or only the shared fallback key is configured.
- Classified HTTP timeouts by pool, connect, write, and read phase; safe mode retries only requests known not to have been sent.
- Marked metered search tools as non-idempotent and added explicit `retry_mode` and `force_retry` controls.
- Quake POST searches retry only pre-send failures by default and expose explicit aggressive retry controls.
- FOFA full-history searches report unverified completeness when no documented acknowledgement exists.
- Removed FOFA's undocumented `tip` field from retry and completeness decisions.
- Hunter exact-search normalization now respects quoted strings, escaped quotes, and existing comparison operators.
- GET downloads now retry bounded timeouts and report their actual HTTP attempt count.
- MCP cancellation now records metered requests as `failed`, `indeterminate`, or `completed` according to observed transport state.

### Fixed

- Distinguished Hunter Personal and Enterprise credential failures, returned a structured `wrong_hunter_edition` recovery target, and corrected credential hints to use the canonical `CN_` environment variables.
- Added credential-safe runtime instructions so agents do not report all of Hunter as unavailable when the enterprise edition is configured.
- Prevented unsupported Quake response fields from failing the entire upstream request.
- Prevented undocumented FOFA response fields from controlling retries or being treated as completeness evidence.
- Corrected README documentation for the three-failure circuit-breaker threshold and Hunter's SQLite cross-process rate limiting.

## [1.18.0] - 2026-07-29

### Added

- Added a unified Pydantic output contract for provider data, normalized errors, and local download metadata.

### Changed

- Added meaningful titles, complete parameter descriptions, output schemas, and MCP Tool Annotations across the public tool surface.
- Reworked tool descriptions to distinguish sibling tools and disclose authentication, quota, rate-limit, and file-write behavior.
- Disclosed FOFA, Quake, and Hunter request pacing wherever those limits apply.
- Shortened the DayDayMap tool description and moved its field catalog into parameter schema and reference guidance.
- Updated the README compatibility badge to MCP SDK 2.0.0.
- Migrated from FastMCP v1 to the official MCP Python SDK 2.0.0 `MCPServer` API.
- Added dual-era support for MCP `2026-07-28` and legacy `2025-11-25` clients.
- Migrated MCP protocol model construction to the SDK v2 snake_case field names.

## [1.17.0] - 2026-07-14

### Changed

- ZoomEye is now explicitly treated as a paid-account query source using only `/v2/userinfo` and `/v2/search`.
- Legacy/free ZoomEye APIs and automatic 402 fallback are intentionally unsupported.
- DayDayMap now rejects blank queries and pagination beyond the first 10,000 results before making a paid request.
- DayDayMap business errors now expose specific structured error types instead of a generic `api_error`.

### Fixed

- Corrected DayDayMap MCP query examples to use `ip.port` and `protocol.service`.

## [1.16.0] - 2026-07-13

### Added

- Added shared provider cooldowns and bounded rate-limit queues for concurrent requests.
- Added dependency-free SQLite coordination for Hunter rate limits across local MCP processes sharing an API key.
- Added Hunter business-code 429 handling across personal and enterprise APIs.

### Changed

- Hunter idempotent requests now use jittered retries and honor server `Retry-After` values up to 120 seconds.
- Non-idempotent Hunter batch creation requests no longer retry automatically after rate limiting.
- Interactive MCP calls now fail fast with retry metadata instead of blocking through shared cooldowns longer than 10 seconds.

### Fixed

- Fixed Hunter HTTP 200 responses with business code 429 being reported as successful MCP results.
- Fixed concurrent Hunter calls continuing at the normal request cadence while another call was backing off.
- Fixed Hunter API failures being returned as successful MCP tool calls instead of `isError: true` results.

## [1.15.0] - 2026-07-08

### Added

- Added MCP reference resources for platform syntax and API documentation.
- Added aggregate-server prompts for search planning and query help.

### Changed

- Raised the MCP Python SDK minimum version to `>=1.28.0`.
- Switched tool results to structured MCP output with consistent `ok`, `platform`, `data`, `text`, and `error` fields.
- Aligned MCP handshake server version with the package version.
- Included documentation resources in the built wheel.

## [1.14.0] - 2026-07-06

### Changed

- Hunter personal and enterprise queries now default to exact string comparisons by converting `field="value"` to `field=="value"`.
- Added `exact_search=false` opt-out for Hunter search and query-based batch tasks to preserve native fuzzy matching when needed.

### Removed

- Removed the tracked unit test file from the production package repository.

## [1.13.0] - 2026-06-26

### Changed

- Tuned Quake's process-local rate limit from 1 second to 5 seconds per request.

## [1.12.0] - 2026-06-26

### Added

- Added process-local circuit breaker protection for all platform HTTP requests.
- Added unit tests for circuit breaker state transitions and retry delay caps.

### Changed

- Tuned default HTTP timeout and retry delays for interactive MCP clients.
- Capped `Retry-After` wait time to avoid long IDE/tool-call stalls.

## [1.11.0] - 2026-06-25

### Removed

- Removed Shodan platform support (`shodan.py`, `shodan-mcp` entry point, `docs/api/shodan_api.md`).
- Removed Censys platform support (`censys.py`, `censys-mcp` entry point, `docs/api/censys_api.md`).
- Removed SecurityTrails platform support (`securitytrails.py`, `securitytrails-mcp` entry point, `docs/api/securitytrails_api.md`).
- Removed BinaryEdge platform support (`binaryedge.py`, `binaryedge-mcp` entry point, `docs/api/binaryedge_api.md`).
- Removed Netlas platform support (`netlas.py`, `netlas-mcp` entry point, `docs/api/netlas_api.md`).
- Removed Onyphe platform support (`onyphe.py`, `onyphe-mcp` entry point, `docs/api/onyphe_api.md`).
- Removed LeakIX platform support (`leakix.py`, `leakix-mcp` entry point, `docs/api/leakix_api.md`).
- Removed FullHunt platform support (`fullhunt.py`, `fullhunt-mcp` entry point, `docs/api/fullhunt_api.md`).
- Removed Criminal IP platform support (`criminalip.py`, `criminalip-mcp` entry point, `docs/api/criminalip_api.md`).
- Removed all non-CN region prefixes (US_, PT_, CY_, FR_, AE_, KR_) from `PLATFORM_PREFIX`, `.env.example`, `mcp.json.example`, and README — project now focuses exclusively on Chinese cyberspace mapping platforms.

### Added

- Added `AsyncRateLimiter` (1 req/s) to Quake tools to prevent HTTP 429 rate-limit errors.
- Added `AsyncRateLimiter` (1 req/s) to Hunter Personal tools to prevent HTTP 429 rate-limit errors.
- Added `AsyncRateLimiter` (1 req/s) to Hunter Enterprise tools to prevent HTTP 429 rate-limit errors.

### Changed

- README simplified to reflect Chinese-platform-only focus.
- `pyproject.toml` shortened description and keywords, removed 9 single-platform entry points.
- Centralized rate limiting in the shared HTTP helpers so 429 retries are throttled along with initial requests.
- Improved 429 `Retry-After` handling to support both seconds and HTTP-date values.

## [1.10.0] - 2026-06-17

### Added

- Added Criminal IP platform support with 4 tools: `criminalip_ip`, `criminalip_search`, `criminalip_domain`, `criminalip_account`.

### Changed

- Merged per-platform tool tables in README into a single unified 61-tool overview table with platform column.

### Removed

- Removed `securitytrails_ip` (IP WHOIS) and `securitytrails_dns_history` (DNS history) — IP attribution and historical DNS records are intelligence-class data, not asset discovery.
- Removed `netlas_whois_ip` (IP WHOIS) — IP attribution is intelligence-class data, not asset discovery.

## [1.9.0] - 2026-06-17

### Added

- Added FullHunt platform support with 4 tools: `fullhunt_domain`, `fullhunt_subdomains`, `fullhunt_host`, `fullhunt_account`.

## [1.8.0] - 2026-06-17

### Added

- Added LeakIX platform support with 4 tools: `leakix_search`, `leakix_host`, `leakix_subdomains`, `leakix_plugins`.

## [1.7.0] - 2026-06-17

### Added

- Added Onyphe platform support with 4 tools: `onyphe_search`, `onyphe_summary_ip`, `onyphe_summary_domain`, `onyphe_account`.

## [1.6.0] - 2026-06-17

### Added

- Added Netlas platform support with 3 tools: `netlas_search`, `netlas_domain`, `netlas_account`.

## [1.5.0] - 2026-06-17

### Added

- Added BinaryEdge platform support with 3 tools: `binaryedge_search`, `binaryedge_subdomains`, `binaryedge_account`.

### Changed

- Renamed environment variable prefix for BinaryEdge from `ES_` to `PT_`.

## [1.4.0] - 2026-06-17

### Added

- Added SecurityTrails platform support with 2 tools: `securitytrails_domain`, `securitytrails_subdomains`.

## [1.3.0] - 2026-06-17

### Added

- Added Censys platform support with 4 tools: `censys_search`, `censys_aggregate`, `censys_view_host`, `censys_account`.
- Censys authentication uses HTTP Basic Auth with API ID + API Secret.
- Added `censys-mcp` single-platform entry point.
- Added Censys API documentation at `docs/api/censys_api.md`.
- Added `US_CENSYS_API_ID` and `US_CENSYS_API_SECRET` environment variables.

## [1.2.0] - 2026-06-17

### Added

- Added Shodan platform support with 7 tools: `shodan_search`, `shodan_search_count`, `shodan_host`, `shodan_api_info`, `shodan_domain`, `shodan_dns_resolve`, `shodan_dns_reverse`.
- Added `shodan-mcp` single-platform entry point.
- Added Shodan API documentation at `docs/api/shodan_api.md`.
- Added `US_SHODAN_API_KEY` environment variable (with `SHODAN_API_KEY` fallback).

### Changed

- Refactored environment variable naming to region-based prefix convention (`CN_` / `US_` / `PT_` / `CY_` / `FR_` / `AE_` / `KR_`).
- Added `platform_key()` and `platform_env()` helpers to `common.py` that try the prefixed env var first and fall back to the unprefixed name, ensuring backward compatibility.
- All platform modules now use the new helpers instead of direct `os.getenv()` / `first_env()` calls.
- Updated `.env.example`, `mcp.json.example`, and README to document the prefix convention and reserved international platform slots.

## [1.1.0] - 2026-06-17

### Added

- Added DayDayMap platform support with asset search via `/api/v1/raymap/search/all`.
- Added `daydaymap_search` tool with Base64 keyword encoding and application-level error code handling.
- Added `daydaymap-mcp` single-platform entry point.
- Added DayDayMap API documentation at `docs/api/daydaymap_api.md`.
- Added `DAYDAYMAP_API_KEY` environment variable.

## [1.0.2] - 2026-06-17

### Fixed

- Add `AsyncRateLimiter` (0.6s) to `fofa_search` and `fofa_search_next` to comply with FOFA's recommended 2 requests/second rate limit.
- Add HTTP 429 automatic retry with exponential backoff (max 3 retries) to `request_json` and `request_download` to handle rate-limit errors gracefully.

## [1.0.1] - 2026-05-14

### Changed

- Lowered the published Python requirement from `>=3.12` to `>=3.10`, matching the current source syntax and dependency requirements.
- Improved missing-credential examples to use the PyPI `uvx surveyhub-mcp` workflow.

### Fixed

- Handle successful non-JSON API responses without reporting them as query errors.
- Return JSON responses from download endpoints instead of writing API status payloads to CSV output files.
- Reject ambiguous Hunter batch task requests that provide both `query` and `file_path`.

## [1.0] - 2026-05-14

### Changed

- Renamed the distribution, package, aggregate server, command, and documentation from the previous project identity to SurveyHub-MCP.
- Updated project metadata and repository links for `https://github.com/helGayhub233/SurveyHub-MCP`.
- Aligned the Python package directory with the published import name `surveyhub_mcp`.
- Moved source code into the `src/surveyhub_mcp` layout for cleaner PyPI packaging.

### Added

- Added this release iteration record for pre-release tracking.
