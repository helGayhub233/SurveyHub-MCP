<h1 align="center">SurveyHub-MCP</h1>

<p align="center">聚合 FOFA、Quake、Hunter、ZoomEye 与 DayDayMap 的空间测绘 MCP Server</p>

<p align="center">
  <img src="https://badgen.net/pypi/v/surveyhub-mcp?label=PyPI&color=3775A9&cache=300" alt="PyPI 当前版本"/>
  <img src="https://badgen.net/badge/Python/%3E%3D3.10/3776AB" alt="Python >=3.10"/>
  <img src="https://badgen.net/badge/MCP%20SDK/2.3.0/6F42C1" alt="MCP SDK 2.3.0"/>
  <img src="https://badgen.net/pypi/dm/surveyhub-mcp?label=Downloads&color=2EA44F&cache=86400" alt="PyPI 下载量"/>
  <img src="https://badgen.net/github/license/helGayhub233/SurveyHub-MCP?label=License&color=blue" alt="许可证"/>
</p>

## 支持平台

| 平台 | 能力 |
| --- | --- |
| FOFA | 资产搜索、连续翻页、统计聚合、Host 聚合、账号信息 |
| 360 Quake | 服务/主机数据搜索、深度翻页、聚合、筛选字段、相似 favicon 查询、账号信息 |
| Hunter | 资产搜索、批量任务、任务状态、结果下载、结果拉取、账号信息 |
| ZoomEye | 资产搜索、账号信息 |
| DayDayMap | 资产搜索 |

## 快速开始

### 通过 pip 安装

要求 Python `>=3.10`，MCP Python SDK `mcp[cli]>=2.3.0,<3`（当前验证版本 `2.3.0`）。用户无需 clone 源码，可直接从 PyPI 安装：

```bash
python -m pip install -U surveyhub-mcp
```

安装后可直接启动聚合 MCP Server：

```bash
surveyhub-mcp
```

服务仅支持 MCP `2026-07-28`（stdio）；客户端通过 `server/discover` 建立连接。发送传统 `initialize`（含 2024-11-05 至 2025-11-25）会收到 JSON-RPC `-32022`，`data` 为 `{"supported":["2026-07-28"],"requested":"<客户端版本>"}`；被拒绝的连接需要重启客户端进程后重新连接。

仍只支持 `initialize` 握手的客户端，可在 MCP 配置中设置 `SURVEYHUB_ALLOW_LEGACY_INITIALIZE=1` 显式启用兼容模式：服务端放行握手，由 SDK 按客户端请求协商 2024-11-05 至 2025-11-25 的 legacy 版本，工具目录与响应契约不变。该开关默认关闭，不设置时行为与上文一致。

MCP 客户端配置：

```json
{
  "mcpServers": {
    "surveyhub": {
      "command": "surveyhub-mcp",
      "args": [],
      "env": {
        "CN_FOFA_KEY": "your_fofa_key",
        "CN_FOFA_EMAIL": "optional_fofa_email",
        "CN_QUAKE_KEY": "your_quake_key",
        "CN_ZOOMEYE_API_KEY": "your_zoomeye_api_key",
        "CN_ZOOMEYE_API_BASE_URL": "",
        "CN_HUNTER_PERSONAL_KEY": "your_hunter_personal_key",
        "CN_HUNTER_ENTERPRISE_KEY": "",
        "CN_DAYDAYMAP_API_KEY": "your_daydaymap_api_key"
      }
    }
  }
}
```

只运行单个平台入口时：

```bash
fofa-mcp
quake-mcp
zoomeye-mcp
hunter-personal-mcp # 个人版
hunter-enterprise-mcp # 企业版
daydaymap-mcp
```

### 通过 uvx 免安装运行

如果不想提前安装，也可以在 MCP 客户端中使用 `uvx` 直接运行 PyPI 包：

```json
{
  "mcpServers": {
    "surveyhub": {
      "command": "uvx",
      "args": [
        "surveyhub-mcp"
      ],
      "env": {
        "CN_FOFA_KEY": "your_fofa_key",
        "CN_FOFA_EMAIL": "optional_fofa_email",
        "CN_QUAKE_KEY": "your_quake_key",
        "CN_ZOOMEYE_API_KEY": "your_zoomeye_api_key",
        "CN_ZOOMEYE_API_BASE_URL": "",
        "CN_HUNTER_PERSONAL_KEY": "your_hunter_personal_key",
        "CN_HUNTER_ENTERPRISE_KEY": "",
        "CN_DAYDAYMAP_API_KEY": "your_daydaymap_api_key"
      }
    }
  }
}
```

只运行单个平台入口时：

```bash
uvx --from surveyhub-mcp fofa-mcp
uvx --from surveyhub-mcp quake-mcp
uvx --from surveyhub-mcp zoomeye-mcp
uvx --from surveyhub-mcp hunter-personal-mcp
uvx --from surveyhub-mcp hunter-enterprise-mcp
uvx --from surveyhub-mcp daydaymap-mcp
```

### 从源码运行

```bash
git clone https://github.com/helGayhub233/SurveyHub-MCP.git
cd SurveyHub-MCP
uv sync
uv run surveyhub-mcp
```

也可以只启动单个平台：

```bash
uv run fofa-mcp
uv run quake-mcp
uv run zoomeye-mcp
uv run hunter-personal-mcp
uv run hunter-enterprise-mcp
uv run daydaymap-mcp
```

## MCP 配置

### 资产关联公式

资产关联可以围绕 `ICP单位名称 <-> 域名 <-> IP <-> 证书指纹 <-> 图标Hash` 展开。对于域名，聚合入口的 `surveyhub_discover_domain` 会按各平台原生语法查询已配置来源的有界首页、合并一致的 IP/域名/端口并报告来源缺口；它不自动进行递归 pivot 或验证资产归属。其他节点的跨平台关联仍由客户端根据工具结果编排。

例如，`surveyhub_discover_domain` 可接收 `{"domain":"example.com","max_records":100}`。总记录预算限制各来源请求数量之和，默认每个来源最多一页；共同证据只在 IP、域名和端口均一致时合并。输出标记为部分结果，具体来源的分页和失败信息保留在 `data.sources`。`data.window` 标记为 `scope=requested` 并单列使用平台默认时间范围的来源；`data.coverage_gaps` 同时列出缺失凭据、失败来源以及未知或不可用的账号权益。Hunter 共用 Key 时需设置 `hunter_edition`；Quake 使用平台默认时间范围，付费账户是否恰为近一年未获确认。

搜索和计费 JSON 请求会先查询可用的账号信息；预检失败时不会发送计费请求。FOFA 按已确认的账号等级选择默认字段，高级字段仍可用；ZoomEye 按已确认的套餐选择默认字段；Hunter 检查账号版本。无法确定的等级不会被猜测，显式字段交由上游验证，并在 `meta.account_profile` / `warnings` 标记。Quake 的等级字段映射未确认；DayDayMap 没有公开账号信息接口，因此这两者不会凭猜测删除字段。账号信息可用不代表余额足够，实际扣费以上游为准。

从源码运行时，推荐使用 `uv --directory` 固定项目目录。使用 PyPI 包时可直接参考上方 `pip` 或 `uvx` 配置。

```json
{
  "mcpServers": {
    "surveyhub": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/SurveyHub-MCP",
        "run",
        "surveyhub-mcp"
      ],
      "env": {
        "CN_FOFA_KEY": "your_fofa_key",
        "CN_FOFA_EMAIL": "optional_fofa_email",
        "CN_QUAKE_KEY": "your_quake_key",
        "CN_ZOOMEYE_API_KEY": "your_zoomeye_api_key",
        "CN_ZOOMEYE_API_BASE_URL": "",
        "CN_HUNTER_PERSONAL_KEY": "your_hunter_personal_key",
        "CN_HUNTER_ENTERPRISE_KEY": "",
        "CN_DAYDAYMAP_API_KEY": "your_daydaymap_api_key"
      }
    }
  }
}
```

只使用某一个平台时，把 `args` 最后一个命令替换为对应入口，并只保留对应平台的 Key。

| 平台 | 单平台入口 | 必要环境变量 |
| --- | --- | --- |
| FOFA | `fofa-mcp` | `CN_FOFA_KEY` |
| Quake | `quake-mcp` | `CN_QUAKE_KEY` |
| ZoomEye | `zoomeye-mcp` | `CN_ZOOMEYE_API_KEY` |
| Hunter 个人版 | `hunter-personal-mcp` | `CN_HUNTER_PERSONAL_KEY` |
| Hunter 企业版 | `hunter-enterprise-mcp` | `CN_HUNTER_ENTERPRISE_KEY` |
| DayDayMap | `daydaymap-mcp` | `CN_DAYDAYMAP_API_KEY` |

`mcp.json.example` 和 `.env.example` 提供了可直接修改的示例。

示例默认面向 Hunter 个人版：将 `CN_HUNTER_PERSONAL_KEY` 替换为普通用户的 API Key，企业版变量保持为空。企业用户将个人版变量留空，改填 `CN_HUNTER_ENTERPRISE_KEY`；未使用的平台变量应留空或删除。

### Hunter 版本路由

聚合入口会按 MCP 子进程实际收到的凭据选择 Hunter 工具族：只配置
`CN_HUNTER_ENTERPRISE_KEY` 时仅暴露 `hunter_enterprise_*`，只配置
`CN_HUNTER_PERSONAL_KEY` 时仅暴露 `hunter_personal_*`。共享的 `CN_HUNTER_KEY`
无法表明账户版本，因此会保留两组工具供调用者明确选择；未配置
Hunter Key 时也会保留两组 schema，用于暴露配置要求。

一般只应选择下列一种配置，不要把占位值同时填入三个变量：

| 账户类型 | 建议配置 | 实际暴露的工具 |
| --- | --- | --- |
| Hunter 企业版 | `CN_HUNTER_ENTERPRISE_KEY` | `hunter_enterprise_*` |
| Hunter 个人版 | `CN_HUNTER_PERSONAL_KEY` | `hunter_personal_*` |
| 旧版共享配置 | `CN_HUNTER_KEY` | 两组 Hunter 工具 |

同时设置共享 `CN_HUNTER_KEY` 和任一版本专用 Key，也可能使两组工具同时
出现，因此新配置应优先使用版本专用变量。

如果已配置企业版仍提示未配置，请检查 Key 是否放在 MCP 客户端的
`mcpServers.<name>.env` 中，而不是只存在于另一个终端。环境变量修改后必须重启
MCP 子进程。企业版也可直接使用 `hunter-enterprise-mcp`，该入口只暴露
6 个企业版工具，能进一步避免 Agent 误选个人版。如果仍调用到错误版本，
返回的 `error.type=wrong_hunter_edition` 和 `error.details.recommended_tool` 会指明已配置版本及
应改用的工具；不应将该错误概括为“Hunter 未配置”。

## 环境变量

环境变量使用 `CN_` 前缀命名规范。

| 环境变量 | 说明 |
| --- | --- |
| `CN_FOFA_KEY` | FOFA API Key |
| `CN_FOFA_EMAIL` | FOFA Email |
| `CN_QUAKE_KEY` | 360 Quake API Key |
| `CN_ZOOMEYE_API_KEY` | ZoomEye API Key |
| `CN_ZOOMEYE_API_BASE_URL` | 可选；国内默认 `https://api.zoomeye.org`，国际账号可选 `https://api.zoomeye.ai`，Key 与地区需匹配 |
| `CN_HUNTER_KEY` | Hunter 通用 fallback API Key |
| `CN_HUNTER_PERSONAL_KEY` | Hunter 个人版 API Key |
| `CN_HUNTER_ENTERPRISE_KEY` | Hunter 企业版 API Key |
| `CN_DAYDAYMAP_API_KEY` | DayDayMap API Key |

API Key 获取入口：

- FOFA: `https://fofa.info`
- Quake: `https://quake.360.net`
- ZoomEye: `https://www.zoomeye.org`
- Hunter: `https://hunter.qianxin.com`
- DayDayMap: `https://www.daydaymap.com`

## 工具列表

下表是项目的完整能力集，不代表每个运行实例都会暴露全部工具。Hunter 工具会按
上述凭据版本动态选择，单平台入口则只暴露对应平台的工具。

| 工具名称 | 所属平台 | 说明 |
| --- | --- | --- |
| `surveyhub_discover_domain` | 聚合 | 按账号和全局预算查询域名首页，返回来源证据与覆盖缺口 |
| `fofa_search` | FOFA | 常规资产搜索 |
| `fofa_search_next` | FOFA | 连续翻页搜索 |
| `fofa_search_stats` | FOFA | 统计聚合 |
| `fofa_host` | FOFA | Host 聚合 |
| `fofa_user_info` | FOFA | 账号信息 |
| `quake_user_info` | Quake | 用户信息 |
| `quake_filterable_fields` | Quake | 服务数据可筛选字段 |
| `quake_service_search` | Quake | 实时服务搜索 |
| `quake_service_scroll` | Quake | 深度翻页搜索 |
| `quake_search` | Quake | 兼容别名，参数与 `quake_service_scroll` 完全一致 |
| `quake_aggregation_fields` | Quake | 聚合字段列表 |
| `quake_service_aggregation` | Quake | 服务聚合查询 |
| `quake_host_filterable_fields` | Quake | 主机数据可筛选字段 |
| `quake_host_search` | Quake | 主机数据实时搜索 |
| `quake_host_scroll` | Quake | 主机数据深度翻页 |
| `quake_host_aggregation_fields` | Quake | 主机聚合字段列表 |
| `quake_host_aggregation` | Quake | 主机聚合查询 |
| `quake_similar_icon` | Quake | 相似 favicon 聚合查询 |
| `zoomeye_user_info` | ZoomEye | 用户信息、订阅信息和积分情况 |
| `zoomeye_search` | ZoomEye | 付费账号 v2 资产搜索 |
| `hunter_personal_search` | Hunter 个人版 | 资产搜索 |
| `hunter_personal_batch_create` | Hunter 个人版 | 创建批量任务 |
| `hunter_personal_batch_status` | Hunter 个人版 | 查询批量任务状态 |
| `hunter_personal_batch_download` | Hunter 个人版 | 下载批量任务结果 |
| `hunter_personal_user_info` | Hunter 个人版 | 账号信息 |
| `hunter_enterprise_search` | Hunter 企业版 | 资产搜索 |
| `hunter_enterprise_batch_create` | Hunter 企业版 | 创建批量任务 |
| `hunter_enterprise_batch_status` | Hunter 企业版 | 查询批量任务状态 |
| `hunter_enterprise_batch_download` | Hunter 企业版 | 下载批量任务结果 |
| `hunter_enterprise_batch_pull` | Hunter 企业版 | 拉取批量任务结果 JSON |
| `hunter_enterprise_user_info` | Hunter 企业版 | 账号信息 |
| `daydaymap_search` | DayDayMap | 资产搜索 |

工具返回结构化结果：成功时包含 `ok=true`、`platform` 和 `data` 或 `text`；失败时包含 `ok=false`、`platform` 和 `error`。MCP 协议层的 `is_error` 标志与 `ok` 字段保持一致——所有平台在 `ok=false` 时均设置 `is_error=true`，便于客户端可靠区分成功与失败。`meta.execution` 还会返回 `request_id`、脱敏请求指纹、传输状态、重试安全性、配额风险与数据完整性，便于 AI 区分"确认空结果"与"执行结果未知"。

实际工具目录、入参和输出 Schema 以连接后 `tools/list` 为准。HTTP 200 不等于业务成功：服务会按 FOFA 的 `error` 标志，以及 Quake、Hunter、ZoomEye、DayDayMap 各自的业务状态码转换失败；业务错误同样返回 `ok=false` 和 `is_error=true`。

参数缺失、类型错误、超出范围及多余参数统一返回 `error.type=validation_error`，`error.details.validation_errors` 列出字段路径、错误类别和说明，不回显被拒绝的参数值。未知工具返回 `tool_not_found`，预期执行失败返回 `tool_error`，意外异常返回 `internal_error`；这些结果都有 `structuredContent`，且与文本中的 JSON 相等。协议错误仍使用 JSON-RPC 错误响应。

每个工具保留独立、可校验的 `SurveyHubResponse` 输出 Schema，目录中省去重复的说明、标题和默认值注释；完整字段说明可通过 `resources/read` 读取 `surveyhub://reference/response-schema`。工具目录的校验约束和本地 `$defs` 均保留。

MCP `2026-07-28` 的 `tools/list` 和 `server/discover` 提供 5 分钟、`private` 缓存提示，因为 Hunter 工具可见性和启动说明依赖凭证配置；`prompts/list`、`resources/list`、`resources/templates/list` 提供 5 分钟、`public` 提示，静态 `resources/read` 提供 1 小时、`public` 提示。是否复用由客户端决定；工具目录在进程内静态，不提供变更订阅。

`server/discover` 不宣告已废弃的 `logging` 能力；`logging/setLevel` 不再注册，调用会得到 `-32601`。日志仅在请求 `_meta["io.modelcontextprotocol/logLevel"]` 明确启用时按级别发送，并关联当前请求。

搜索结果的 `pagination` 提供规范化总量、总量关系（精确 `eq` 或下界 `gte`）、是否还有结果，以及可原样复用的 `next_cursor` / `cursor_parameter`。页码或偏移已知时，也提供 `next_page` / `next_offset`。游标后续页的累计偏移无法确认时会省略该值；未知完整性不会被推断为完整。Hunter 的 `data.arr` 和 FOFA 的总量 `size` 均纳入计数。FOFA 搜索默认字段根据账号等级选择，位置数组的实际列顺序见 `meta.fields`；高级字段可通过 `fields` 显式请求。

每个工具的公开 JSON 负载最多 64 KiB；数据字段中的长字符串保留前 4096 个字符并附截断标记，任务 ID、查询和游标不会被改写。超预算时保留可容纳的记录前缀，返回 `meta.output`、`output_truncated` 警告和 `next_action=refine_query`。这表示本地裁剪，应缩小字段、查询或单页大小；直接翻页会跳过本页被省略的记录。64 KiB 分别约束结构化 JSON 及其兼容文本副本，不表示两份内容的传输合计或精确 token 上限。

计费型资产搜索默认使用 `retry_mode=safe_only`：仅在请求确认未发送的连接或连接池失败时自动重试；写入或读取超时会返回 `final_state=indeterminate`，不会自动重发。相同指纹的请求在未知状态后 60 秒内会被请求账本抑制；只有明确接受重复扣费风险时才应设置 `force_retry=true`。

请求指纹按凭证身份隔离，CSV 批次还包含文件内容摘要；确认的业务失败不会写入成功缓存。FOFA Host/Stats 和 Hunter 批次创建也接入请求账本。Hunter 创建任务不会因 HTTP 或业务码 429 自动重发，只有确认未发送的连接失败可安全重试。`meta.metered=true` 表示该操作按计费请求保护，缺省不能推断为免费；`charged_attempts` 只有确认未发送或复用缓存时为 0，其余为 `unknown`，实际扣费仍以上游回执为准。MCP annotations 是提示，不承担费用控制。

Hunter 下载默认 `overwrite=false`，目标已存在时在请求前返回 `file_exists`；明确指定 `overwrite=true` 才允许替换。文件先写入同目录临时文件，再原子提交，写入或提交失败会保留旧文件。`surveyhub_discover_domain` 执行单次跨平台记录预算；分别调用各平台工具和派生 pivot 的总预算仍由客户端控制。

## 资源提示

服务会暴露查询语法和 API 文档资源，URI 前缀为 `surveyhub://reference/`，例如：

- `surveyhub://reference/fofa-syntax`
- `surveyhub://reference/quake-syntax`
- `surveyhub://reference/hunter-syntax`
- `surveyhub://reference/zoomeye-syntax`
- `surveyhub://reference/daydaymap-api`

聚合入口额外提供两个 Prompt：

- `surveyhub_search_plan`：根据目标和平台生成资产搜索计划
- `surveyhub_query_help`：检查并优化指定平台查询语句

## 请求限制

项目会对可在本地判断的参数做校验或节流。账号等级、积分额度、CSV 文件内容等仍以平台返回为准。

| 平台 | 工具 | 控制方式 |
| --- | --- | --- |
| FOFA | 全部工具 | 同一凭证共享 SQLite 节流，账号级 `0.6 秒/次`，包含 `user_info` |
| FOFA | `fofa_search_stats` | 在账号级节流之外，统计端点另限 `5 秒/次`，两种约束原子协调 |
| FOFA | `fofa_host` | 在账号级节流之外，Host 端点另限 `1 秒/次`，两种约束原子协调 |
| FOFA | `fofa_search`, `fofa_search_next` | 本地校验，返回 `body` 时 `size <= 500` |
| FOFA | `fofa_search`, `fofa_search_next` | 本地校验，返回 `cert` 或 `banner` 时 `size <= 2000` |
| FOFA | `fofa_search`, `fofa_search_next` | 不使用未文档化响应字段控制重试；`full=true` 且供应商未明确确认时，返回 `completeness.state=unknown` |
| Quake | 全部工具 | 同一凭证共享 SQLite 节流，`5 秒/次` |
| Quake | `quake_service_search`, `quake_service_scroll`, `quake_host_search`, `quake_host_scroll` | 参数 schema 限制，`size <= 500` |
| Quake | `quake_service_search`, `quake_service_scroll`, `quake_host_search`, `quake_host_scroll` | 保留 `include/exclude` 中不在本地参考清单的字段，并以 warning 提示需要由上游验证 |
| Quake | 搜索与聚合工具 | 默认 `safe_only` 仅重试确认未发送的失败；读/写超时不自动重发，`aggressive` 模式的多次 HTTP 尝试会返回可能重复消耗配额的 warning |
| Quake | `quake_service_aggregation`, `quake_host_aggregation` | 本地校验聚合字段最多 2 个，参数 schema 限制 `size <= 1000` |
| Quake | `quake_similar_icon` | 参数 schema 限制：`favicon_hash` 必须为 32 位 MD5，`similar` 范围 `0-1`，`size <= 50` |
| ZoomEye | `zoomeye_search` | 仅调用付费账号 `POST /v2/search`，参数 schema 限制 `pagesize <= 1000` |
| ZoomEye / DayDayMap | 全部工具 | 本地保护间隔 `1 秒/次`，按凭证共享 SQLite 状态；这是 MCP 防突发策略，不宣称为上游官方限额 |
| Hunter 个人版 | 全部搜索工具 | 基于 API Key 的 SQLite 跨进程共享节流，`1 秒/次` |
| Hunter 个人版 | 搜索和批量查询语句 | 默认保留原生语法；可显式设置 `exact_search=true` 改写符合条件的比较 |
| Hunter 个人版 | 批量任务 | 工具描述提示平台限制：`all <= 10`，`ip/domain/company <= 100` |
| Hunter 企业版 | 全部搜索工具 | 基于 API Key 的 SQLite 跨进程共享节流，`1 秒/次` |
| Hunter 企业版 | 搜索和批量查询语句 | 默认保留原生语法；可显式设置 `exact_search=true` 改写符合条件的比较 |
| Hunter 企业版 | 批量任务 | 工具描述提示平台限制：`all <= 10`，`ip/domain/company <= 10000` |
| DayDayMap | `daydaymap_search` | 本地拒绝空白查询；限制 `page <= 10000`、`page_size <= 1000`、`page × page_size <= 10000`；应用层错误（HTTP 200 但 `code!=200`）时 `meta.execution.final_state` 重写为 `confirmed_failure` |
| 全部平台 | 全部 HTTP 请求 | 进程内熔断保护，连续 3 次可恢复失败后暂停 15 秒 |

共享节流限于同一机器、同一用户且共用状态目录的 MCP 进程，默认位于用户缓存目录，可通过 `SURVEYHUB_STATE_DIR` 指定。Hunter 两个版本在使用相同 Key 时也共享账号桶；不同 Key 互不影响。多主机部署或其他程序直接使用同一凭证，需要额外的统一网关/协调服务。

搜索响应的顶层 `meta` 包含 MCP 实际执行信息，例如 `original_query`、`executed_query`、`attempts` 和 `partial_data`；顶层 `warnings` 保留不会使请求失败、但可能影响完整性的供应商或参数提示。

全部平台的熔断状态保存在单 MCP 进程内；频率控制按上述凭证范围共享本地 SQLite 状态。

## API 文档

已整理的接口文档位于 `docs/api/`：

- `docs/api/fofa_api.md`
- `docs/api/quake_api.md`
- `docs/api/zoomeye_api.md`
- `docs/api/hunter_personal_api.md`
- `docs/api/hunter_enterprise_api.md`
- `docs/api/daydaymap_api.md`

版本发布和迭代记录见 `CHANGELOG.md`。

## 项目结构

```text
src/
  surveyhub_mcp/
    server.py             # 聚合 MCP 入口
    protocol.py           # 协议策略：默认仅服务 2026-07-28；SURVEYHUB_ALLOW_LEGACY_INITIALIZE=1 放开 legacy initialize
    fofa.py               # FOFA 工具
    quake.py              # Quake 工具
    zoomeye.py            # ZoomEye 工具
    hunter_personal.py    # Hunter 个人版工具
    hunter_enterprise.py  # Hunter 企业版工具
    daydaymap.py          # DayDayMap 工具
    domain_discovery.py   # 跨平台域名发现与来源覆盖缺口
    account_profile.py    # 账号预检与按权益选择默认字段
    contracts.py          # 供应商响应语义与错误分类
    output_budget.py      # 公开输出预算与截断
    reference.py          # MCP resources 和 prompts
    common.py             # 共享编码、HTTP、错误处理和节流工具
glama.json                # Glama 注册表维护者声明
```

## 手动编译

```bash
uv sync
uv run python -m compileall src/surveyhub_mcp
uv build --wheel
```

## 注意事项

**本项目仅供学习和技术研究使用，严禁用于任何商业或非法用途。**

请只在合法授权范围内使用本项目，并遵守各平台的 API 服务条款和额度限制。

## 许可证

MIT License，见 `LICENSE`。
