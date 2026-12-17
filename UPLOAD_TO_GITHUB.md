# 让 Muse 帮我把这个项目上传到 GitHub

> 本文档是一份「可直接复制粘贴给 Muse 的指令」。你已经在 Muse 里连接了 GitHub 账号，把下面这段话发给它，它就会用 GitHub 能力帮你建仓库并推送。

---

## 第一步：你要准备的东西

1. 这个 zip 包：`muse-gateway-share.zip`（已经剥离所有敏感信息，可安全公开）。
2. 一个 GitHub 账号（已连接到 Muse）。

---

## 第二步：直接把下面整段话发给 Muse

```text
请帮我把一个项目上传到我的 GitHub 仓库，用你已经连接的 GitHub 账号操作。

项目信息：
- 仓库名：muse-gateway（如果重名，用 muse-gateway-selfhost）
- 可见性：public（公开）
- 描述：自托管网关，把已登录的 Muse (muse.ai) 会话暴露成 OpenAI / Anthropic 兼容 API，可接入任意 AI Harness 与客户端。
- 许可证：沿用上游仓库的 LICENSE（MIT 风格，仓库里已带 LICENSE 文件）。

项目内容（这些文件我已经准备好，接下来我会把压缩包解压后的文件清单给你，或直接把文件内容贴给你）：

根目录：
- README.md                —— 完整复现文档 + 多 Harness 接入说明
- UPLOAD_TO_GITHUB.md      —— 本文件

muse-gateway/（网关本体）：
- server.py                —— 主程序，端口 18081
- requirements.txt
- opencode.example.json
- LICENSE
- SECURITY.md
- Dockerfile
- docker-compose.yml
- .gitignore
- .dockerignore
- muse/                    —— Muse 逆向客户端目录（__init__.py、bridge.py、client.py、noise.py、presence.py、proto.py、response_store.py、responses_bridge.py、transport.py）
- docs/                    —— agent-battery.md、demo.gif、opencode-demo.gif、performance-notes.md
- scripts/                 —— bench_latency.py、start_gateway.cmd
- tests/                   —— 15 个测试文件
- .github/workflows/ci.yml

tools/（随包新增的 5 个工具）：
- convert_cookies.py
- verify.py
- start_gateway.ps1
- install_autostart.ps1
- add_dsh_provider.py

请你执行以下步骤：

1. 用 GitHub 连接能力创建一个新仓库，名字和可见性按上面信息，不要初始化 README（文件我们自己提供）。
2. 把我接下来提供给你的每一个文件，按其相对路径原样写入仓库（保持目录结构）。
3. 全部写入后，做一次 commit，提交信息写：
   "init: self-hosted muse gateway + harness integration toolkit"
4. 完成后，把仓库的 HTTPS 链接和 clone 命令返回给我。

注意：不要往仓库里写入任何 API key、cookie、token 或密码；这个项目本身就不含这些。
```

---

## 第三步：把文件内容喂给 Muse

上面那段话是「总指令」。发完它之后，Muse 会问你要文件内容。你有两种喂法：

### 方式 A（最省事）：上传 zip，让 Muse 自己解

把 `muse-gateway-share.zip` 直接拖进 Muse 的对话输入框上传，然后补一句：

```text
项目文件就在这个 zip 里，请解压后按里面的目录结构原样上传到仓库。
```

> 前提：Muse 支持附件上传与解压。若它表示打不开 zip，改用方式 B。

### 方式 B（最稳）：让 Muse 按清单逐个要文件

发完总指令后，Muse 会说「请提供 XXX 文件内容」。你每次把它要的那个文件内容贴给它即可。它要哪个你贴哪个，直到清单里所有文件都齐了。

---

## 预期结果

Muse 完成后会给你类似这样的信息：

```text
已创建仓库并推送完成：
https://github.com/<你的用户名>/muse-gateway
```

拿到这个链接，就是你可以在任何地方分享的项目地址。

---

## 常见问题

**Q：Muse 说没有创建仓库的权限 / 找不到 GitHub 连接？**
A：在 muse.ai 的设置或对话里重新连接 GitHub，确认授权范围包含 `repo`（读写仓库）权限。连接后重发上面的总指令。

**Q：仓库名被占用了？**
A：让 Muse 改用 `muse-gateway-selfhost` 或加后缀，比如 `muse-gateway-<你的用户名>`。

**Q：想先私有测试再公开？**
A：把总指令里的 `可见性：public` 改成 `private`，之后在 GitHub 仓库 Settings → General → Danger Zone 里可随时改为 public。

**Q：以后项目更新了怎么同步？**
A：让 Muse 或任何 GitHub 客户端在仓库目录里执行：
```
git add -A
git commit -m "update ..."
git push
```
