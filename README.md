# muse-gateway 自托管接入包

把你在浏览器里已登录的 **Muse (muse.ai)** 会话，暴露成标准的 **OpenAI / Anthropic 兼容 API**，再接入任意 AI Harness 或客户端（DeepSeek Harness / Claude Code / OpenCode / Codex / Cline / LiteLLM / 任意 OpenAI SDK …）。

本目录在官方仓库 [Echiiiro453/muse-gateway](https://github.com/Echiiiro453/muse-gateway) 基础上，额外提供了一套**开箱即用工具**：Cookie 转换、启动/自启、连通性验证、一键接入 Harness，以及本份复现文档。

---

## 工作原理

```
浏览器(已登录 muse.ai)
   │  导出 Netscape 格式 cookies.txt
   ▼
convert_cookies.py  ──►  cookies-muse.txt（网关认的格式）
                              │
                              ▼
                   muse-gateway (server.py, FastAPI)
      ┌───────────────┼───────────────┐
      │ OpenAI 兼容   │ Anthropic 兼容 │
      │ /v1/*         │ /v1/messages   │
      └───────┬───────┴───────┬───────┘
              ▼               ▼
        任意 Harness / 客户端（本地 baseURL 指向 127.0.0.1:18081）
```

网关启动时自动生成一个随机 API Key（写入 `gateway-api-key.txt`），所有请求都必须带 `Authorization: Bearer <key>` 或 `x-api-key: <key>`，绑定在 `127.0.0.1`，不对外网暴露。

---

## 目录结构

```
muse-gateway-share/
├── README.md                      ← 本文档
├── muse-gateway/                  ← 网关本体（官方仓库，已去除敏感文件）
│   ├── server.py                  ← 主程序（端口 18081）
│   ├── muse/                      ← Muse 逆向客户端（Noise XX + protobuf）
│   ├── requirements.txt
│   ├── opencode.example.json      ← OpenCode 接入示例
│   └── scripts/start_gateway.cmd  ← 自带启动脚本
└── tools/                         ← 本包新增的开箱即用工具
    ├── fetch_cookies.py           ← 自动登录并抓取 Cookie（推荐）
    ├── convert_cookies.py         ← Cookie 转换（手动导出时的备用）
    ├── start_gateway.ps1          ← 后台启动网关
    ├── install_autostart.ps1      ← 开机自启
    ├── verify.py                  ← 连通性冒烟测试
    └── add_dsh_provider.py        ← 一键接入 DeepSeek Harness
```

---

## 快速开始（Windows）

### 0. 前置条件

- Windows 10/11，已安装 **Python 3.10+**（`python --version` 可查）。
- 一个 **muse.ai 账号**（Google / Apple / 邮箱均可登录）。

### 1. 获取 Cookie（自动登录，推荐）

无需任何浏览器插件，脚本会弹出一个窗口让你登录，登录完自动抓取：

```powershell
pip install playwright

cd 到本目录
python tools\fetch_cookies.py
```

脚本会打开一个 **Edge** 窗口（`channel=msedge`，用你系统里已有的 Edge，无需下载浏览器）打开 https://muse.ai ，你**在窗口里登录自己的 Muse 账号**，脚本检测到 `hatch_sess` / `hatch_vml` 会话 Cookie 后自动写入 `cookies-muse.txt` 并关闭窗口。

> 依赖 `playwright` 只在第一次需要安装；`fetch_cookies.py` 会用一个干净的浏览器上下文（不读你现有浏览器的 Cookie，也不碰加密），所以登录过程和你平时开无痕窗口一样安全。没有 Edge 的用户可自行 `playwright install chromium` 并去掉脚本里的 `channel="msedge"`。

#### 备用方式：手动导出 + 转换

如果你更想用自己浏览器里已登录的会话：

1. 安装扩展 **「Get cookies.txt LOCALLY」**（Edge / Chrome 应用商店搜索此名）。
2. 在 muse.ai 页面点击扩展图标 → **Export** → 选 `cookies.txt`（Netscape 格式）。
3. 转换：

```powershell
python tools\convert_cookies.py "D:\Downloads\muse.ai_cookies.txt" "muse-gateway\cookies-muse.txt"
```

> 说明：浏览器导出的 `#HttpOnly_` 前缀会让网关的 `load_cookies()` 整行跳过（行首是 `#`），导致会话 Cookie 丢失。`convert_cookies.py` 会剥离前缀、只保留 muse 相关域名，写出干净的文件。

### 3. 安装依赖

```powershell
cd muse-gateway
python -m venv .venv
.\ .venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. 启动网关

```powershell
# 方式 A：前台运行（调试用）
.\ .venv\Scripts\python.exe server.py --port 18081

# 方式 B：后台运行（推荐，关掉窗口也不断）
cd ..
powershell -ExecutionPolicy Bypass -File tools\start_gateway.ps1
```

首次启动会自动生成 `muse-gateway\gateway-api-key.txt`（32 位随机 Key）。

### 5. 验证

```powershell
python tools\verify.py --key-file muse-gateway\gateway-api-key.txt
```

`verify.py` 会依次测：`/healthz`、`/v1/chat/completions`、原生工具调用（两轮）、`/v1/messages`。全 PASS 即打通。

手动也可：

```powershell
$key = (Get-Content muse-gateway\gateway-api-key.txt -Raw).Trim()
curl.exe -s -H "Authorization: Bearer $key" http://127.0.0.1:18081/healthz
```

看到 `"ok":true` 且 `"noise":true` 即后端已连上。

### 6. 接入你的 Harness（见下一节）

---

## 接入各种 Harness / 客户端

网关统一暴露两条入口：

| 协议 | Base URL | 说明 |
|---|---|---|
| OpenAI 兼容 | `http://127.0.0.1:18081/v1` | `/chat/completions`、`/responses`、`/models` |
| Anthropic 兼容 | `http://127.0.0.1:18081` | `/v1/messages` |

模型名统一填 **`muse`**；API Key 取 `gateway-api-key.txt` 内容。

### A. DeepSeek Harness（DSH，桌面版）

```powershell
python tools\add_dsh_provider.py --key-file muse-gateway\gateway-api-key.txt
```

该脚本（幂等，可重复执行）会：
- 在 `~/.dsh/profiles/desktop/cordis.patch.yml` 的 `llm-pi-ai` 插件里新增 `muse` provider；
- 在 `~/.dsh/.credentials.yaml` 的 `refs` 里写入 `MUSE_GATEWAY_API_KEY`；
- 自动备份改动前的两个文件（`.bak-muse-<时间戳>`）。

然后 **刷新 DSH（Ctrl+R）或重启**，到 **设置 → 模型（Models）** 找到 **Muse Gateway → Muse**，在模型选择器里选它即可。

> 若你的 profile 目录不是默认位置，用 `--profile-dir` 指定；Key 也可用 `--key` 直接传。

### B. Claude Code（Anthropic 协议）

```powershell
$env:ANTHROPIC_BASE_URL = "http://127.0.0.1:18081"
$env:ANTHROPIC_API_KEY  = "<gateway-api-key.txt 内容>"
claude
```

### C. OpenCode

编辑 `%USERPROFILE%\.config\opencode\opencode.json`（或直接用仓库内 `muse-gateway\opencode.example.json`）：

```json
{
  "provider": {
    "muse": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "Muse Gateway",
      "options": {
        "baseURL": "http://127.0.0.1:18081/v1",
        "apiKey": "<gateway-api-key.txt 内容>"
      },
      "models": {
        "muse": { "name": "Muse", "tool_call": true }
      }
    }
  }
}
```

### D. Codex CLI

编辑 `~/.codex/config.toml`：

```toml
model = "muse"

[model_providers.muse]
name = "Muse Gateway"
base_url = "http://127.0.0.1:18081/v1"
env_key = "MUSE_API_KEY"
wire_api = "chat"
```

然后 `$env:MUSE_API_KEY = "<key>"` 后运行 `codex`。

### E. Cline / Roo Code / Continue（VS Code 插件）

在插件的 API Provider 里选 **OpenAI Compatible**，填：

- Base URL：`http://127.0.0.1:18081/v1`
- API Key：`<gateway-api-key.txt 内容>`
- Model ID：`muse`

### F. 任意 OpenAI 兼容客户端 / SDK

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:18081/v1",
    api_key="<gateway-api-key.txt 内容>",
)
resp = client.chat.completions.create(
    model="muse",
    messages=[{"role": "user", "content": "你好"}],
)
print(resp.choices[0].message.content)
```

LiteLLM、LangChain、aider、OpenHands 等只要支持自定义 `base_url`，照上面填即可——本质都是 OpenAI/Anthropic 兼容协议。

---

## 工具说明（tools/）

| 脚本 | 用途 | 用法 |
|---|---|---|
| `fetch_cookies.py` | 自动登录并抓取 Cookie（推荐） | `python fetch_cookies.py` |
| `convert_cookies.py` | 浏览器导出 → 网关格式（备用） | `python convert_cookies.py <输入> [输出]` |
| `verify.py` | 冒烟测试（health/chat/tools/anthropic） | `python verify.py --key-file gateway-api-key.txt` |
| `start_gateway.ps1` | 后台启动网关（隐藏窗口） | `powershell -File start_gateway.ps1` |
| `install_autostart.ps1` | 开机自启（写启动文件夹 .lnk） | `powershell -File install_autostart.ps1` |
| `add_dsh_provider.py` | 一键接入 DeepSeek Harness | `python add_dsh_provider.py --key-file gateway-api-key.txt` |

---

## 常见问题

**Q：healthz 返回 ok 但报 latin-1 / `\ufffd` 编码错？**
A：`cookies-muse.txt` 内容损坏（通常是直接用了没转换的导出文件，或含坏字符）。重新用 `convert_cookies.py` 生成即可。

**Q：对话报鉴权失败 / presence_denied？**
A：Muse 会话 Cookie 过期了。重新登录 muse.ai、重新导出、重新转换覆盖 `cookies-muse.txt`，重启网关。

**Q：首字很慢？**
A：Muse 后端本身思考较慢，冷会话首轮可能 5~15 秒，属正常。网关已做连接池预热。

**Q：换成 Linux / macOS？**
A：`server.py` 与 `tools/*.py` 跨平台；`start_gateway.ps1` / `install_autostart.ps1` 仅 Windows（Linux 用 `nohup python server.py &` + systemd 自启即可）。

---

## 安全提示

- 网关只监听 `127.0.0.1`，不对外网开放；不要用 `--host 0.0.0.0` 暴露到公网。
- `cookies-muse.txt` 与 `gateway-api-key.txt` 是敏感文件，**不要提交到 Git / 公开仓库**（本包已从仓库副本中排除）。

## 许可

网关本体沿用上游仓库 [Echiiiro453/muse-gateway](https://github.com/Echiiiro453/muse-gateway) 的 LICENSE；`tools/` 为随包新增脚本。仅供个人在已登录会话下的自用接入。
