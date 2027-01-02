# AI 工具导航站

一个免费的 AI 工具导航网站，类似 zhouz.online。

在线地址：<https://cgxchen123.github.io/ai-navigation/>

![AI 工具导航站首页预览](docs/preview.png)

## 功能

- 🔍 搜索 AI 工具（支持工具名、描述、英文分类 id、中文分类名与中文工具拼音首字母别名，空格分隔多个关键词需同时匹配；例如搜「聊天」「翻译」能匹配对应分类，搜「wxyy」能匹配文心一言）
- 📁 分类筛选（聊天、图像、编程、办公等，标签显示各类工具数量，如「聊天 (8)」）
- ❤️ 收藏常用工具（「收藏」标签显示数量，空收藏时有引导提示）
- 🌙/☀️ 深色/浅色主题切换
- ✨ 粒子动画背景
- 📱 响应式设计
- ⌨️ 键盘快捷键：按 / 聚焦搜索框，按 Esc 清空搜索；分类标签可用 Tab 聚焦、Enter 或空格切换

## 工具列表

当前收录 52 个工具，覆盖 8 个分类：

- 聊天（chat）：ChatGPT、Claude、Gemini、DeepSeek 等
- 图像（image）：Midjourney、DALL-E、Stable Diffusion 等
- 搜索（search）：Perplexity、秘塔搜索、Consensus、Exa 等
- 编程（coding）：Cursor、GitHub Copilot、agent-qa、AgentsChat、Cline、Aider、Bolt、Trae、Windsurf、Zed、Continue、Qodo 等
- 办公（office）：Notion AI、飞书妙记、Pitch 等
- 视频（video）：Runway、Sora、海螺 AI、Kling、CapCut 等
- 音频（audio）：Suno、ElevenLabs、Descript、Murf 等
- 翻译（translate）：DeepL、有道翻译 等

## 快速开始

无需安装依赖，克隆仓库后直接启动本地预览：

```bash
git clone https://github.com/cgxchen123/ai-navigation.git
cd ai-navigation
python server.py
```

打开 <http://127.0.0.1:3210> 即可浏览。没有 Python 时可用 Node 版服务器：

```bash
node server.js
```

Windows 用户也可以双击 `启动.bat`（Python 服务器）、`启动服务器.bat`（Node 服务器）或 `打开网站.bat` 直接打开页面。也可以直接访问线上版本：<https://cgxchen123.github.io/ai-navigation/>。

## 用法

- 在首页搜索框输入名称或关键词即时筛选工具，支持空格分隔多个关键词（需同时匹配）与中文工具拼音首字母（如 `wxyy` 匹配文心一言）；按 / 聚焦搜索框，按 Esc 清空搜索并退出输入框。
- 点击分类标签按「聊天 / 图像 / 搜索 / 编程 / 办公 / 视频 / 音频 / 翻译」筛选，标签括号中的数字是该分类的工具数量；键盘可用 Tab 聚焦标签、Enter 或空格切换，标签带 `role="tab"` 与 `aria-selected` 状态，搜索框与主题按钮有 `aria-label`。
- 点击卡片上的收藏按钮收藏常用工具，「❤️ 收藏」标签会显示已收藏数量，点击后只看已收藏的工具；还没有收藏时页面会提示如何收藏。收藏记录保存在浏览器 localStorage，数据损坏时自动回退为空列表；点击主题按钮切换深色 / 浅色主题。
- 首页页脚的「API 状态监控（演示）」链接可打开 `api-monitor.html` 查看 AI API 状态监控演示页面（状态与数字为示例数据，非实时监控），监控页页脚有返回工具导航首页的链接。

维护工具数据时，编辑 `index.html` 里的 `tools` 数组（中文工具名需提供 `alias` 拼音首字母，如 `wxyy`），然后运行 `python scripts/build_worker.py` 同步 `worker.js`；提交前运行 `python scripts/check_site.py` 和 `node scripts/check_worker.mjs`。外链检查与部署步骤见下文对应章节。

## 目录说明

- `index.html`：站点页面与工具数据（唯一数据源）
- `worker.js`：由 `scripts/build_worker.py` 从 `index.html` 生成的 Cloudflare Worker 版本，不要手改
- `scripts/build_worker.py`：根据 `index.html` 重新生成 `worker.js`
- `scripts/check_site.py`：校验工具字段、分类、重复项、中文工具别名（`alias` 必填、小写字母或空格分隔、不重复）、密钥模式、worker 同步、分类标签数量与 `tools` 一致、README 的「当前收录 N 个工具，覆盖 M 个分类」与 ROADMAP 的「N 个 AI 工具，覆盖 M 个分类」「全部 (N)」数量一致、README 工具列表概览的分类与示例工具名与 `tools` 一致，以及 `api-monitor.html` / `docs/preview.png` 存在、README 提及、`api-monitor.html` 的示例数据声明与返回 `index.html` 链接、首页到 `api-monitor.html` 的入口链接、`index.html` 与 `api-monitor.html` 内联脚本语法（调用本机 `node --check`，无 node 时跳过）
- `scripts/check_worker.mjs`：用 Node 加载 worker 并核对返回页面
- `scripts/check_links.py`：并发检查工具官网链接可达性（本地运行，需要外网）
- `scripts/test_check_links.py`：用本地 HTTP 服务测试外链巡检脚本
- `scripts/test_check_site.py`：测试 `check_site.py` 的工具字段/分类与别名校验、标签数量、README 与 ROADMAP 数量、工具列表概览、资产检查（含首页与监控页双向链接）、内联脚本语法与密钥扫描
- `scripts/test_search_js.py`：提取 `index.html` 的 `tools`、`catLabel` 与 `toolMatchesQuery`，用 Node 执行验证多关键词与拼音首字母别名匹配
- `scripts/test_server_js.py`：启动本地 `server.js` 验证首页/监控页可访问与路径穿越被拒绝
- `server.py` / `server.js`：本地预览服务器，默认端口 3210
- `api-monitor.html`：AI API 状态监控演示页面（示例数据）
- `deploy.js`：可选的 Cloudflare Worker 部署脚本，从环境变量读取凭据
- `docs/preview.png`：README 中使用的站点首页截图

## 部署

站点已通过 GitHub Pages 发布：`main` 分支根目录的 `index.html` 就是线上页面，推送到 `main` 后自动更新。

本地预览见[快速开始](#快速开始)。

Cloudflare Worker 部署（可选）：

1. 运行 `python scripts/build_worker.py`，从 `index.html` 重新生成 `worker.js`。
2. 设置环境变量 `CLOUDFLARE_API_TOKEN` 和 `CLOUDFLARE_ACCOUNT_ID`。
3. 运行 `node deploy.js`。

`worker.js` 由脚本生成，不要手动编辑；`python scripts/check_site.py` 会检查它是否与 `index.html` 同步。不要把手动填写的 Token 写进仓库文件；本地的 `.env` 或系统环境变量才是放凭据的地方。

## 自定义

编辑 `index.html` 中的 `tools` 数组即可修改工具列表，然后运行 `python scripts/build_worker.py` 同步 `worker.js`。提交前可以运行 `python scripts/check_site.py` 和 `node scripts/check_worker.mjs` 做检查，CI 也会在推送和拉取请求时自动运行。

## 外链巡检

`scripts/check_links.py` 读取 `index.html` 中的工具列表，并发检查每个官网链接是否可访问（HEAD 被拒时回退 GET，跟随重定向，默认超时 10 秒）：

```bash
python scripts/check_links.py
python scripts/check_links.py --timeout 8 --workers 8 --only-broken
python scripts/check_links.py --json
```

全部可访问返回 0，存在 4xx/5xx 或网络错误返回 1。该脚本需要访问外网，只在本地手动运行，不放入推送触发的 CI（避免外站波动造成误报）。

## 路线图

见 [ROADMAP.md](ROADMAP.md)。

## 贡献

欢迎通过 issue 模板提交工具收录建议或失效链接反馈，详细约定见 [CONTRIBUTING.md](CONTRIBUTING.md)；提交 pull request 前请运行：

```bash
python scripts/check_site.py
node scripts/check_worker.mjs
python -m unittest discover -s scripts -p "test_*.py" -v
```

## 安全

发现安全问题请按 [SECURITY.md](SECURITY.md) 私下报告，不要在公开 issue 中粘贴密钥或 Token。

## 许可证

[MIT](LICENSE)

<!-- repo-stats:start -->
## 仓库数据

| 指标 | 数量 |
| --- | ---: |
| 收藏（Stars） | 0 |
| 关注（Watchers） | 0 |
| 复刻（Forks） | 2 |
| 最近 14 天浏览（独立访客） | 7（5） |
| 累计浏览 | 7 |
| 最近 14 天克隆（独立克隆） | 356（117） |
| 累计克隆 | 356 |

<sub>数据来自 GitHub Traffic API；最近 14 天由 GitHub 提供，累计值由每日自动记录。最后更新：2027-01-02</sub>
<!-- repo-stats:end -->
