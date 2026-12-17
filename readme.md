<div align="center">
  <h1>Blender MCP Connect</h1>
  <p><strong>基于官方 Blender MCP 的安装连接优化版：免装 MCP Server、免配端口，自动、安全连接 Blender。</strong></p>
  <p><em>An install-and-connect optimized downstream of the official Blender Lab MCP — no repo clone or port setup, with automatic, authenticated local Blender discovery.</em></p>
  <p>
    <a href="#why-this-fork">English</a> ·
    <a href="#中文说明">中文说明</a> ·
    <a href="llm.md">AI Agent Setup (<code>llm.md</code>)</a> ·
    <a href="docs/bridge-protocol.md">Bridge Protocol</a> ·
    <a href="UPSTREAM.md">Upstream Sync</a>
  </p>
</div>

> **Unofficial community downstream** of [Blender Lab MCP](https://projects.blender.org/lab/blender_mcp).
> Not affiliated with or endorsed by the Blender Foundation.
> Licensed under **GPL-3.0-or-later**; automatically synced daily from upstream (see [`UPSTREAM.md`](UPSTREAM.md)).

---

## Why This Fork?

[Blender Lab MCP](https://projects.blender.org/lab/blender_mcp) provides a clean, minimal two-process MCP bridge for Blender, but setting it up and running it day-to-day involves several practical friction points:

- **Manual server installation**: Requires cloning the repository, setting up a Python environment, and wiring local script paths into every MCP client.
- **Fixed-port conflicts**: Defaults to a static port (`9876`), which collides with Windows Hyper-V excluded port ranges (e.g. `9784–9883`) and breaks when multiple Blender instances are open.
- **Unauthenticated localhost socket**: Any local process can send arbitrary Python code to the fixed port without verifying instance identity.
- **Ambiguous multi-instance & drop behavior**: No built-in way to distinguish multiple running Blender instances, pin a session to one instance, or prevent blind retries after a connection drop.
- **Windows CLI deadlock**: Child Blender CLI subprocesses can inherit the live MCP stdio pipe on Windows and hang ([upstream #42](https://projects.blender.org/lab/blender_mcp/issues/42)).

**Blender MCP Connect** keeps the official two-process architecture, all official MCP tools, and bundled Blender API/manual documentation intact, while fixing the install and connection layer:

| Area | Official Blender Lab MCP | Blender MCP Connect |
|---|---|---|
| **MCP Server install** | Clone repo / local `pip` & venv / manual paths | Published on PyPI — run anywhere via `uvx` with zero local setup |
| **Port configuration** | Fixed port (`9876`) / manual `BLENDER_MCP_PORT` | OS-assigned loopback port (`0`) + automatic per-instance discovery |
| **Blender executable** | Requires `BLENDER_PATH` if not on `PATH` | Auto-resolved from the running Blender instance's descriptor |
| **Local bridge auth** | Unauthenticated TCP socket on localhost | Per-instance UUIDv4 + random token verified on `hello` and every `execute` |
| **Multiple instances** | Manual port management | Fail-closed detection; explicit selection (`--blender-instance` / `BLENDER_MCP_INSTANCE`) with session affinity |
| **Mid-request disconnects** | Risk of duplicate execution on retry | Strict no-replay once transmission (`SENDING`) has started |
| **Windows CLI subprocess** | Can deadlock inheriting MCP stdio ([upstream #42](https://projects.blender.org/lab/blender_mcp/issues/42)) | Fixed with `stdin=subprocess.DEVNULL` |
| **Upstream compatibility** | Upstream source | Daily automated sync from `projects.blender.org/lab/blender_mcp` ([`UPSTREAM.md`](UPSTREAM.md)) |

> To stay compliant with Blender's trademark guidelines and avoid conflicts with official releases, this downstream uses its own PyPI package (`blender-mcp-connect`), CLI entry point (`blender-mcp-connect`), and Blender Extension ID (`blender_mcp_connect` / **MCP Connect**).

---

## Let AI Install It for You

If you are using an AI coding agent (Claude Code, Cursor, Codex, etc.) to set up Blender MCP Connect, point it to **[`llm.md`](llm.md)**. It guides the agent through the interactive flow: confirming the target Blender installation → downloading and verifying the Extension ZIP → installing it → writing `mcp.json` → verifying the live connection.

---

## Installation

### Prerequisites

- **Blender 5.1 or newer**
- **`uv`** (provides `uvx` to run the MCP server without manual installation — see the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/))
- **Online Access enabled in Blender**: **Edit → Preferences → System → Network → Allow Online Access** (required by Blender's extension network permission even for `127.0.0.1` loopback sockets)

> **Important:** Do **not** enable the official Blender Lab MCP add-on and **MCP Connect** at the same time.

### Step 1: Install the Blender Extension

**GUI (recommended):**

1. Download [**`blender_mcp_connect_0.2.0.zip`**](https://github.com/marble810/blender-mcp-connect/releases/download/connect-v0.2.0/blender_mcp_connect_0.2.0.zip) from [GitHub Releases](https://github.com/marble810/blender-mcp-connect/releases) *(optional: verify its SHA-256 against `SHA256SUMS.txt` on the release page)*.
2. In Blender, open **Edit → Preferences → Get Extensions → Install from Disk…** and select the downloaded ZIP.
3. Enable **MCP Connect**. The bridge server auto-starts on an OS-assigned loopback port (`127.0.0.1:<port>`) and writes a per-instance descriptor for automatic discovery.

<details>
<summary>CLI installation (optional / scriptable)</summary>

```bash
blender --background --online-mode \
  --command extension install-file blender_mcp_connect_0.2.0.zip --repo user_default --enable
```

Verify the extension is installed:

```bash
blender --background --command extension list | grep blender_mcp_connect
```

</details>

### Step 2: Configure Your MCP Client

Add the following entry to your MCP client configuration (pin the version with `==0.2.0`; first run downloads the package via `uvx`):

```json
{
  "mcpServers": {
    "blender": {
      "command": "uvx",
      "args": [
        "--from",
        "blender-mcp-connect==0.2.0",
        "blender-mcp-connect"
      ]
    }
  }
}
```

No repository clone, no server script path, no bridge port, and no `BLENDER_PATH` are needed.

**Client-specific locations:**

| Client | Configuration |
|---|---|
| **Claude Code** | Run `claude mcp add blender -- uvx --from blender-mcp-connect==0.2.0 blender-mcp-connect`, or edit `.mcp.json` / `~/.claude.json` |
| **Claude Desktop** | `claude_desktop_config.json` — macOS: `~/Library/Application Support/Claude/`, Windows: `%APPDATA%\Claude\` |
| **Cursor** | `.cursor/mcp.json` (project) or Cursor MCP Settings (user) |
| **Other MCP clients** | Add the JSON snippet above to your client's `mcp.json` (Streamable HTTP is also supported via `--transport http` for clients such as [Llama.cpp](https://projects.blender.org/lab/blender_mcp/wiki/Llama.cpp)) |

### Step 3: Verify the Connection

1. Keep Blender open with **MCP Connect** enabled (you should see `Server is running on 127.0.0.1:<port>` in the add-on preferences).
2. Run the diagnostic check in a terminal:

```bash
uvx --from blender-mcp-connect==0.2.0 blender-mcp-connect --list-instances
```

You should see one instance with `ok` status, its Blender version, open `.blend` filename, and loopback endpoint.

3. In your MCP client, ask a simple question such as: *"List the objects in the current Blender scene."*

---

## Advanced Usage & Troubleshooting

### Multiple Blender Instances

If more than one healthy Blender instance is running, the server **fails closed** instead of guessing. List available instances first:

```bash
uvx --from blender-mcp-connect==0.2.0 blender-mcp-connect --list-instances
```

Then pin the target instance by full instance ID via CLI argument (`--blender-instance <id>`) or environment variable (`BLENDER_MCP_INSTANCE=<id>`). Once selected, the server stays pinned to that instance and will not silently switch if it exits. After a Blender restart, the agent reconnects with the `list_blender_instances` and `select_blender_instance` tools; the MCP server does not need a restart.

### Headless / Background Mode

```bash
blender --background scene.blend --online-mode --command blender_mcp
```

This starts the bridge on an OS-assigned port by default (deferred responses are only supported in interactive GUI mode; background mode executes requests synchronously).

### Legacy Fixed-Port Compatibility

To connect to an official Blender Lab MCP add-on or a fixed-port bridge, set `BLENDER_MCP_HOST` and `BLENDER_MCP_PORT` explicitly. See [`docs/bridge-protocol.md`](docs/bridge-protocol.md) for the full compatibility matrix and resolution precedence.

### Troubleshooting

| Symptom | Cause & Fix |
|---|---|
| `Online access must be enabled in the system preferences` | Enable **Edit → Preferences → System → Network → Allow Online Access** (or pass `--online-mode` in CLI/headless mode). |
| `No Blender MCP Connect instance was found` | Ensure Blender is running, **MCP Connect** is enabled, and the bridge server is started in the add-on preferences. |
| `Multiple healthy Blender instances were found` | Close extra Blender instances or set `BLENDER_MCP_INSTANCE=<full instance id>` from `--list-instances`. |
| `The selected Blender instance is no longer reachable` | The pinned Blender process closed or restarted. Ask the agent to call `list_blender_instances` and `select_blender_instance`; the error lists the running instances. |
| `Execution outcome is unknown. The request was not retried.` | Connection dropped after transmission started. Inspect Blender before manually retrying any destructive operation. |
| `stale` shown in `--list-instances` | A descriptor whose process is alive but whose bridge does not answer. Descriptors of exited processes are deleted automatically. |
| `Protocol version mismatch` | Upgrade both the Blender Extension ZIP and the pinned `blender-mcp-connect` version in your MCP config. |

---

## Security Warning

The MCP server executes **LLM-generated Python code directly inside Blender** without a sandbox protecting your files or network. Loopback binding and per-instance tokens provide **local capability authentication**, not a security sandbox.

Following the [official Blender Lab MCP guidance](https://www.blender.org/lab/mcp-server/), use a virtual machine or a system without access to sensitive data when running untrusted prompts or models. See [`SECURITY.md`](SECURITY.md) for details.

---

## Architecture & Reference

```text
MCP Client  ⇐ MCP/stdio (or HTTP) ⇒  blender-mcp-connect  ⇐ Authenticated local TCP ⇒  Blender Extension
```

- **Blender Extension** (`addon/blender_mcp_addon/`): Runs inside Blender, binds an OS-assigned loopback TCP socket, publishes a per-instance runtime descriptor, and executes requests on Blender's main thread.
- **MCP Server** (`mcp/blmcp/`, entry point `blender-mcp-connect`): External Python process launched by the MCP client. Auto-discovers tools in `mcp/blmcp/tools/` and bundles Blender Python API & user manual RST docs in `mcp/blmcp/data/`.

**Documentation links:**

- Available MCP tools: [`readme_tools.rst`](readme_tools.rst)
- Bridge protocol & descriptor spec: [`docs/bridge-protocol.md`](docs/bridge-protocol.md)
- Upstream sync policy & versioning: [`UPSTREAM.md`](UPSTREAM.md)
- Changelog, license & notices: [`CHANGELOG.md`](CHANGELOG.md), [`NOTICE.md`](NOTICE.md), [`SECURITY.md`](SECURITY.md)
- Official upstream documentation: [blender.org/lab/mcp-server](https://www.blender.org/lab/mcp-server/)

---

# 中文说明

> **非官方社区下游版本**，基于 [Blender Lab MCP](https://projects.blender.org/lab/blender_mcp) 维护，与 Blender Foundation 无关联、未获其背书。遵循 **GPL-3.0-or-later** 协议，每日自动同步上游更新（详见 [`UPSTREAM.md`](UPSTREAM.md)）。

## 目录

- [为什么 Fork 官方仓库](#为什么-fork-官方仓库)
- [让 AI 帮你安装](#让-ai-帮你安装)
- [安装指引](#安装指引)
- [进阶用法与常见问题](#进阶用法与常见问题)
- [安全提示](#安全提示)
- [架构与参考文档](#架构与参考文档)

## 为什么 Fork 官方仓库

官方 [Blender Lab MCP](https://projects.blender.org/lab/blender_mcp) 的双进程架构本身非常克制、易维护，但在日常安装与连接中存在几个明显的痛点：

- **MCP Server 安装繁琐**：需要克隆仓库、手动管理 Python 环境，并在每个 MCP 客户端中填写本地脚本路径。
- **固定端口容易冲突**：默认使用固定端口 `9876`，在 Windows 上容易撞上 Hyper-V 保留端口段（如 `9784–9883`），且多开 Blender 时会产生端口冲突。
- **本地 Socket 无鉴权**：本地任意进程都可以直接向固定端口发送 Python 代码，缺少实例身份校验。
- **多实例与断连行为不明确**：无法自动区分多个 Blender 实例、无法锁定会话目标，连接中断时存在误重试风险。
- **Windows 子进程死锁**：Blender CLI 子进程在 Windows 上会继承 MCP 的 stdio 管道导致卡死（[上游 #42](https://projects.blender.org/lab/blender_mcp/issues/42)）。

**Blender MCP Connect** 完整保留官方的双进程架构、所有 MCP 工具与内置 Blender API/手册文档，仅针对安装分发与本地连接层做了以下改进：

| 维度 | 官方 Blender Lab MCP | Blender MCP Connect |
|---|---|---|
| **MCP Server 安装** | 需克隆仓库 / 本地 `pip` 环境 / 手动配置路径 | 已发布至 PyPI，通过 `uvx` 零安装直接运行 |
| **端口配置** | 固定端口 `9876`，需手动维护 `BLENDER_MCP_PORT` | 默认由系统分配回环端口（`0`）+ 实例描述符自动发现 |
| **Blender 路径** | 不在 `PATH` 中时需手动配置 `BLENDER_PATH` | 从运行中的 Blender 实例描述符自动解析可执行文件路径 |
| **本地连接鉴权** | localhost 明文 TCP Socket，无鉴权 | 每次启动生成独立 UUIDv4 + 随机 Token，在 `hello` 与每次 `execute` 时校验 |
| **多实例管理** | 需手动错开端口 | 检测到多个实例时默认拒绝猜测（Fail-closed），支持 `--blender-instance` / `BLENDER_MCP_INSTANCE` 显式指定并锁定会话 |
| **断连防重放** | 异常断连后可能重复执行操作 | 进入发送阶段（`SENDING`）后严格禁止自动重试，避免重复执行破坏性操作 |
| **Windows CLI 修复** | 子进程继承 stdio 管道可能死锁（[上游 #42](https://projects.blender.org/lab/blender_mcp/issues/42)） | 通过 `stdin=subprocess.DEVNULL` 修复 |
| **上游同步** | 上游源码 | 通过 GitHub Actions 每日自动同步官方主分支（[`UPSTREAM.md`](UPSTREAM.md)） |

> 为遵守 Blender 商标规范并避免与官方版本混淆，本仓库使用独立的 PyPI 包名（`blender-mcp-connect`）、命令行入口（`blender-mcp-connect`）及 Blender 扩展标识（`blender_mcp_connect` / **MCP Connect**）。

## 让 AI 帮你安装

如果你正在使用 AI 编程助手（Claude Code、Cursor、Codex 等）协助配置，请让它先阅读 **[`llm.md`](llm.md)**。该文档会引导 AI 完成完整交互流程：确认目标 Blender → 下载并校验扩展 ZIP → 安装插件 → 写入 `mcp.json` → 验证连接。

## 安装指引

### 前置条件

- **Blender 5.1 或更高版本**
- **已安装 `uv`**（用于通过 `uvx` 直接运行 MCP Server，安装方法见 [uv 官方文档](https://docs.astral.sh/uv/getting-started/installation/)）
- **在 Blender 中开启在线访问**：**编辑 → 偏好设置 → 系统 → 网络 → 允许在线访问**（Blender 扩展网络权限策略要求，即使仅监听 `127.0.0.1` 也需开启）

> **注意**：官方 Blender Lab MCP 插件与 **MCP Connect** 不能同时启用。

### 第一步：安装 Blender 扩展

**图形界面安装（推荐）：**

1. 前往 [GitHub Releases](https://github.com/marble810/blender-mcp-connect/releases) 下载 [**`blender_mcp_connect_0.2.0.zip`**](https://github.com/marble810/blender-mcp-connect/releases/download/connect-v0.2.0/blender_mcp_connect_0.2.0.zip)（可选：对照发布页的 `SHA256SUMS.txt` 校验哈希）。
2. 在 Blender 中打开 **编辑 → 偏好设置 → 获取扩展 → 从磁盘安装…**，选择下载的 ZIP。
3. 启用 **MCP Connect** 插件。桥接服务会自动在系统分配的回环端口（`127.0.0.1:<port>`）启动，并写入实例描述符供自动发现。

<details>
<summary>命令行安装（可选 / 适合脚本化部署）</summary>

```bash
blender --background --online-mode \
  --command extension install-file blender_mcp_connect_0.2.0.zip --repo user_default --enable
```

验证扩展是否已安装：

```bash
blender --background --command extension list | grep blender_mcp_connect
```

</details>

### 第二步：配置 MCP 客户端

将以下配置加入你的 MCP 客户端（建议锁定版本 `==0.2.0`，首次运行会由 `uvx` 自动下载包）：

```json
{
  "mcpServers": {
    "blender": {
      "command": "uvx",
      "args": [
        "--from",
        "blender-mcp-connect==0.2.0",
        "blender-mcp-connect"
      ]
    }
  }
}
```

无需克隆仓库、无需填写脚本路径、无需配置端口，也无需设置 `BLENDER_PATH`。

**常见客户端配置位置：**

| 客户端 | 配置方式 / 文件路径 |
|---|---|
| **Claude Code** | 运行 `claude mcp add blender -- uvx --from blender-mcp-connect==0.2.0 blender-mcp-connect`，或编辑 `.mcp.json` / `~/.claude.json` |
| **Claude Desktop** | `claude_desktop_config.json`（macOS：`~/Library/Application Support/Claude/`，Windows：`%APPDATA%\Claude\`） |
| **Cursor** | `.cursor/mcp.json`（项目级）或 Cursor MCP 设置（用户级） |
| **其他 MCP 客户端** | 将上述 JSON 写入对应 `mcp.json`（也支持 `--transport http` 以对接 [Llama.cpp](https://projects.blender.org/lab/blender_mcp/wiki/Llama.cpp) 等客户端） |

### 第三步：验证连接

1. 保持 Blender 运行，并确认插件偏好设置中显示 `Server is running on 127.0.0.1:<port>`。
2. 在终端运行诊断命令：

```bash
uvx --from blender-mcp-connect==0.2.0 blender-mcp-connect --list-instances
```

正常情况下会输出一条状态为 `ok` 的实例记录，包含 Blender 版本、当前 `.blend` 文件名与回环地址。

3. 在 MCP 客户端中提问测试，例如：*“列出当前 Blender 场景中的所有物体。”*

## 进阶用法与常见问题

### 多开 Blender 实例

当同时运行多个健康的 Blender 实例时，服务会**主动拒绝猜测**。请先查看实例列表：

```bash
uvx --from blender-mcp-connect==0.2.0 blender-mcp-connect --list-instances
```

然后通过命令行参数 `--blender-instance <完整实例ID>` 或环境变量 `BLENDER_MCP_INSTANCE=<完整实例ID>` 指定目标实例。会话建立后会锁定该实例，即使目标 Blender 退出也不会静默切换到其他项目。

### 后台 / 无界面模式

```bash
blender --background scene.blend --online-mode --command blender_mcp
```

默认使用系统分配端口启动（后台模式仅支持同步请求，不支持延迟响应）。

### 兼容官方固定端口模式

如需对接官方 Blender Lab MCP 插件或固定端口桥接服务，可显式设置 `BLENDER_MCP_HOST` 与 `BLENDER_MCP_PORT`。完整兼容矩阵与优先级规则见 [`docs/bridge-protocol.md`](docs/bridge-protocol.md)。

### 常见问题排查

| 现象 | 原因与解决方法 |
|---|---|
| `Online access must be enabled in the system preferences` | 在 Blender 中开启 **编辑 → 偏好设置 → 系统 → 网络 → 允许在线访问**（命令行/后台模式需加 `--online-mode`）。 |
| `No Blender MCP Connect instance was found` | 确认 Blender 已启动、**MCP Connect** 已启用且桥接服务处于运行状态。 |
| `Multiple healthy Blender instances were found` | 关闭多余的 Blender 实例，或通过 `--list-instances` 获取完整 ID 并设置 `BLENDER_MCP_INSTANCE`。 |
| `The selected Blender instance is no longer reachable` | 已锁定的 Blender 进程已退出或重启。让 Agent 调用 `list_blender_instances` 和 `select_blender_instance` 重新绑定即可，无需重启 MCP Server；报错中已列出正在运行的实例。 |
| `Execution outcome is unknown. The request was not retried.` | 请求开始发送后连接中断，系统已禁止自动重试。请先在 Blender 中确认执行状态再决定是否手动重试。 |
| `--list-instances` 显示 `stale` | 进程仍在但桥接服务无响应的描述符。已退出进程的描述符会被自动删除。 |
| `Protocol version mismatch` | 插件版本与 MCP Server 版本不匹配，请同步升级扩展 ZIP 与配置中的版本号。 |

## 安全提示

MCP Server 会在 Blender 内**直接执行由 LLM 生成的 Python 代码**，没有隔离文件系统或网络的沙箱。本地回环监听与单实例 Token 仅用于**本地访问鉴权**，并非安全沙箱。

遵循[官方安全建议](https://www.blender.org/lab/mcp-server/)，请在虚拟机或不含敏感数据的环境中使用。详见 [`SECURITY.md`](SECURITY.md)。

## 架构与参考文档

```text
MCP 客户端  ⇐ MCP/stdio (或 HTTP) ⇒  blender-mcp-connect  ⇐ 本地鉴权 TCP ⇒  Blender 扩展
```

- **Blender 扩展**（`addon/blender_mcp_addon/`）：运行在 Blender 内，监听系统分配的回环 TCP 端口，写入实例描述符并在主线程执行请求。
- **MCP 服务器**（`mcp/blmcp/`，入口命令 `blender-mcp-connect`）：由 MCP 客户端启动的独立 Python 进程，自动发现 `mcp/blmcp/tools/` 下的工具，并内置 `mcp/blmcp/data/` 中的 Blender API 与用户手册文档。

**相关文档：**

- MCP 工具列表：[`readme_tools.rst`](readme_tools.rst)
- 桥接协议与实例描述符规范：[`docs/bridge-protocol.md`](docs/bridge-protocol.md)
- 上游同步策略与版本规范：[`UPSTREAM.md`](UPSTREAM.md)
- 变更日志、声明与安全文档：[`CHANGELOG.md`](CHANGELOG.md)、[`NOTICE.md`](NOTICE.md)、[`SECURITY.md`](SECURITY.md)
- 官方上游文档：[blender.org/lab/mcp-server](https://www.blender.org/lab/mcp-server/)
