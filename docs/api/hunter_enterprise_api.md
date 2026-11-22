> MCP 批量入口默认限制 CSV 5 MiB、100 行；会在发起远程任务前拒绝超预算文件。

本地全部端点按相同凭证共享 SQLite 节流，间隔为 `1 秒/次`；两个 Hunter 版本使用同一 Key 时也共享账号桶，协调范围限同机、同用户且共用状态目录的进程。该间隔是本项目的本地保护值，不是上游官方速率声明：上游文档只按企业积分口径计费，未声明请求频率上限，HTTP/业务码 429 才是真实限速反馈。语法搜索及批次创建接入按凭证隔离的请求账本；批次创建遇到 HTTP/业务码 429 不自动重发，未知结果重复调用会被抑制，只有显式接受重复任务及扣费风险时使用 `force_retry=true`。

计费 JSON 请求前读取账号类型并核对个人/企业版本；`meta.account_profile` 列出已确认版本的字段。未知账号类型不会据此删除显式字段。搜索及批次默认保留原生查询；`exact_search=true` 才启用符合条件的精确比较改写。根域名及子域名查询建议使用 `domain.suffix="example.com"`。

上游业务成功码为 `200`；其他业务码转为 MCP 失败。官方帮助中心没有独立错误码表：`code=400` 同时用于任务不存在、上传失败、请求失败和字段越权，因此 MCP 保持 `validation_error` 并保留 `provider_message`，不按消息猜测权限类型。结果数组 `data.arr` 纳入 `returned_count` 和规范化 `pagination`。公开 JSON 负载最多 64 KiB，长数据字符串保留前 4096 个字符并标记裁剪；`meta.output` / `next_action=refine_query` 表示应缩小字段或单页大小。

MCP 下载工具额外接受 `overwrite=false`：目标已存在时在请求前拒绝，显式传 `overwrite=true` 才允许原子替换。写入失败保留旧文件；JSON 状态/错误响应不落为 CSV。下文为上游 API 参考，本地控制参数以上述说明及 `tools/list` 为准。

# Hunter 企业版 API 文档

来源：`https://hunter.qianxin.com/home/helpCenter`

抓取时间：2026-10-15

## 基础信息

- 接入域名：`hunter.qianxin.com`
- 认证参数：`api-key`
- 适用账号：企业主账号、企业子账号
- `api-key` 获取位置：个人中心的账号信息区域
- `api-key` 有效期：不会自动过期，可在个人中心手动更新
- 扣费口径：企业主账号或子账号调用接口后，扣除企业积分
- 查询语法编码：`search` 参数需要使用符合 RFC 4648 的 Base64 URL-safe 编码

## 认证说明

所有公开接口都需要携带 `api-key`。平台会校验账号权限，无权限时接口不可调用。

```json
{
  "code": 401,
  "message": "令牌过期",
  "data": null
}
```

## 语法查询接口

```http
GET /openApi/search
```

用途：小批量语法查询。平台搜索结果页可生成 Bash、Go、Python、PHP 调用样例。

### 参数

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `api-key` | 是 | 企业主账号或子账号 API Key |
| `search` | 是 | 查询语法的 Base64 URL-safe 编码结果 |
| `start_time` | 否 | 开始日期，格式 `YYYY-MM-DD` |
| `end_time` | 否 | 结束日期，格式 `YYYY-MM-DD` |
| `page` | 是 | 页码 |
| `page_size` | 是 | 每页资产条数。MCP 单次上限为 `100`（`10`/`50`/`100` 枚举）；上游未声明该端点的公开上限 |
| `is_web` | 否 | 资产类型：`1` Web 资产，`2` 非 Web 资产，`3` 全部 |
| `status_code` | 否 | 状态码列表，逗号分隔，如 `200,401` |
| `fields` | 否 | 返回字段列表，逗号分隔 |

### 企业版 `fields` 枚举

```text
ip, port, domain, ip_tag, url, web_title, is_risk_protocol, protocol,
base_protocol, status_code, os, company, number, icp_exception, country,
province, city, is_web, isp, as_org, cert_sha256, ssl_certificate,
component, asset_tag, updated_at, header, header_server, banner,
whois, body, vul_list, ip_type, cname_target, mx_target
```

### 请求示例

```bash
curl -X GET -k "https://hunter.qianxin.com/openApi/search?api-key={api-key}&search={search}&page=1&page_size=10&is_web=1&start_time=2021-01-01&end_time=2021-03-01"
```

### Python 编码示例

```python
import base64

query = 'title="北京"'
search = base64.urlsafe_b64encode(query.encode("utf-8")).decode("ascii")
```

### 成功响应结构

| 字段 | 说明 |
| --- | --- |
| `code` | 状态码 |
| `message` | 响应消息 |
| `data.account_type` | 账号类型 |
| `data.total` | 资产总数 |
| `data.time` | 查询耗时 |
| `data.arr` | 资产列表 |
| `data.consume_quota` | 消耗积分 |
| `data.rest_quota` | 今日剩余积分 |
| `data.syntax_prompt` | 语法提示 |

企业版资产结果可包含 `whois`, `body`, `vul_list`, `ip_type`, `cname_target`, `mx_target`。

## 批量查询接口

企业版批量查询支持两类结果形式：文件导出和数组拉取。接口支持通过搜索语法或 CSV 文件创建异步任务。

### 创建批量任务

```http
POST /openApi/search/batch
```

#### 参数

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `api-key` | 是 | 企业主账号或子账号 API Key |
| `search` | 否 | 查询语法的 Base64 URL-safe 编码结果；传文件时可不传 |
| `file` | 否 | CSV 文件，通过 multipart form 上传 |
| `start_time` | 否 | 开始日期，格式 `YYYY-MM-DD` |
| `end_time` | 否 | 结束日期，格式 `YYYY-MM-DD` |
| `is_web` | 否 | `1` Web 资产，`2` 非 Web 资产 |
| `status_code` | 否 | 状态码列表，逗号分隔 |
| `fields` | 否 | 返回字段列表，枚举同企业版语法查询接口 |
| `search_type` | 否 | 上传文件类型，默认 `all` |
| `assets_limit` | 否 | 预期导出的资产数量 |
| `max_input_rows` | 否 | MCP CSV 输入行数预算，默认 100；仅在用户明确扩大批量时提高（personal 最大 100，enterprise 最大 10000） |

#### `search_type` 说明

| 值 | 说明 | 企业版数量限制 |
| --- | --- | --- |
| `all` | 混合检索，支持 IP、IP 段或域名 | 最多 10 个目标 |
| `ip` | 仅 IP、IP 段精确检索 | 最多 10000 个目标 |
| `domain` | 仅域名检索，等效于 `domain.suffix` 语法 | 最多 10000 个目标 |
| `company` | 仅企业名称检索，等效于 `icp.name` 精确检索 | 最多 10000 个目标 |

#### 请求示例

```bash
curl -X POST -k -F "file=@batch_file_template.csv" "https://hunter.qianxin.com/openApi/search/batch?api-key={api-key}&is_web=1&start_time=2021-01-01&end_time=2021-03-01"

curl -X POST -k "https://hunter.qianxin.com/openApi/search/batch?api-key={api-key}&search={search}&is_web=1&start_time=2021-01-01&end_time=2021-03-01"
```

#### 成功响应字段

| 字段 | 说明 |
| --- | --- |
| `data.task_id` | 任务 ID |
| `data.filename` | 导出文件名 |
| `data.consume_quota` | 消耗积分 |
| `data.rest_quota` | 今日剩余积分 |

### 查询导出进度

```http
GET /openApi/search/batch/{task_id}
```

```bash
curl -X GET -k "https://hunter.qianxin.com/openApi/search/batch/{task_id}?api-key={api-key}"
```

| 字段 | 说明 |
| --- | --- |
| `data.status` | 任务状态 |
| `data.progress` | 进度百分比 |
| `data.rest_time` | 预计剩余时间 |

### 下载导出文件

```http
GET /openApi/search/download/{task_id}
```

```bash
curl -X GET -k "https://hunter.qianxin.com/openApi/search/download/{task_id}?api-key={api-key}" -o output.csv
```

常见错误包括任务不存在、文件仍在生成中。

### 批量拉取数据

```http
GET /openApi/search/batch/pull
```

用途：对批量查询任务结果进行分页拉取，返回数组形式的数据。

#### 参数

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `api-key` | 是 | 企业主账号或子账号 API Key |
| `task_id` | 是 | 批量查询接口返回的任务 ID |
| `page` | 是 | 页码 |
| `page_size` | 是 | 每页资产条数，可选 `100`, `200`, `500`, `1000` |

#### 示例

```bash
curl -X GET -k "https://hunter.qianxin.com/openApi/search/batch/pull?api-key={api-key}&task_id={task_id}&page=1&page_size=500"
```

#### 响应字段

| 字段 | 说明 |
| --- | --- |
| `data.total` | 总数 |
| `data.arr` | 当前页资产数组 |

## 用户信息接口

```http
GET /openApi/userInfo
```

用途：获取企业账号或企业子账号额度、积分和账号信息。

### 参数

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `api-key` | 是 | 企业主账号或子账号 API Key |

### 示例

```bash
curl -X GET -k "https://hunter.qianxin.com/openApi/userInfo?api-key={api-key}"
```

### 企业主账号响应字段

字段值为 `-1` 或字段缺失时，表示无对应限制。

| 字段 | 说明 |
| --- | --- |
| `data.type` | 账号类型，企业主账号为 `企业账号` |
| `data.rest_equity_point` | 剩余权益积分 |
| `data.rest_export_quota` | 当日剩余导出额度 |
| `data.day_export_quota` | 当日导出额度上限 |
| `data.once_export_quota` | 单次导出额度上限 |
| `data.enterprise_info.account` | 企业账号 |
| `data.enterprise_info.start_time` | 订单开始时间 |
| `data.enterprise_info.end_time` | 订单结束时间 |

### 企业子账号响应字段

| 字段 | 说明 |
| --- | --- |
| `data.type` | 账号类型，企业子账号为 `企业子账号` |
| `data.rest_equity_point` | 剩余权益积分 |
| `data.rest_export_quota` | 当日剩余导出额度 |
| `data.day_export_quota` | 当日导出额度上限 |
| `data.once_export_quota` | 单次导出额度上限 |
| `data.personal_info.username` | 子账号用户昵称 |
| `data.personal_info.phone` | 子账号手机号 |
| `data.enterprise_info.account` | 企业主账号 |
| `data.enterprise_info.start_time` | 订单开始时间 |
| `data.enterprise_info.end_time` | 订单结束时间 |

## 返回字段说明

| 字段 | 说明 |
| --- | --- |
| `code` | 状态码 |
| `message` | 响应消息 |
| `data` | 数据主体 |
| `total` | 资产总数 |
| `time` | 查询耗时 |
| `arr` | 资产列表 |
| `is_risk` | 风险资产标识 |
| `ip` | IP |
| `port` | 端口 |
| `domain` | 域名 |
| `ip_tag` | IP 标签 |
| `url` | URL |
| `web_title` | 网站标题 |
| `is_risk_protocol` | 是否高危协议 |
| `protocol` | 协议 |
| `base_protocol` | 通讯协议 |
| `status_code` | 网站状态码 |
| `os` | 操作系统 |
| `company` | 备案单位 |
| `number` | 备案号 |
| `icp_exception` | 备案异常 |
| `country` | 国家 |
| `province` | 省份 |
| `city` | 城市 |
| `is_web` | 是否 Web 资产 |
| `isp` | 运营商 |
| `as_org` | 注册机构 |
| `cert_sha256` | 证书 SHA256 |
| `ssl_certificate` | 证书 |
| `component` | 应用或组件 |
| `asset_tag` | 资产标签 |
| `updated_at` | 探查时间 |
| `header` | Header |
| `header_server` | Header Server |
| `banner` | Banner |
| `whois` | Whois 数据 |
| `body` | Body |
| `vul_list` | 历史漏洞 |
| `ip_type` | IP 版本 |
| `cname_target` | CNAME 目标 |
| `mx_target` | MX 目标 |
| `consume_quota` | 消耗积分 |
| `rest_quota` | 今日剩余积分 |
| `account_type` | 账号类型 |
| `syntax_prompt` | 语法提示 |
