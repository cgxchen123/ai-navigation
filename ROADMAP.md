# 路线图

## 当前状态

- 52 个 AI 工具，覆盖 8 个分类（chat、image、search、coding、office、video、audio、translate）。
- 纯静态单页 `index.html`，通过 GitHub Pages 发布；`worker.js` 由 `scripts/build_worker.py` 从 `index.html` 生成，供可选的 Cloudflare Worker 部署。
- CI（`Check`）运行 `scripts/check_site.py`（工具字段、分类、重复项、密钥模式、worker 同步、分类标签数量、README 与 ROADMAP 数量与工具列表概览、资产与示例数据声明、首页与监控页双向链接、内联脚本语法）与 `scripts/check_worker.mjs`（Node 加载 worker 并核对返回页面）。
- 通过 issue 模板收集收录建议与失效链接反馈，标签为 `tool-suggestion`、`broken-link`。
- README 已包含站点首页截图（`docs/preview.png`）。
- 提供 `scripts/check_links.py` 本地外链巡检脚本（并发检查、HEAD 被拒回退 GET、支持 `--json`），用本地 HTTP 服务做单元测试并接入 CI。
- 搜索支持工具名、描述、英文分类 id 与中文分类名（如「聊天」「翻译」）；无结果时提示可尝试的分类关键词。
- 分类标签显示各类工具数量（如「全部 (52)」「聊天 (8)」），`scripts/check_site.py` 校验数量与 `tools` 数组一致。
- 首页页脚提供进入 `api-monitor.html` 的链接，监控页页脚提供返回首页链接，`scripts/check_site.py` 校验双向链接存在。
- README 工具列表概览的分类与示例工具名纳入检查：修正 `DeepL 翻译` 为 `DeepL`，`scripts/check_site.py` 新增 `check_readme_tools`，`scripts/test_check_site.py` 新增 `ReadmeToolListTests` 4 项（34 → 38）。
- `index.html` 与 `api-monitor.html` 内联脚本语法纳入检查：`scripts/check_site.py` 新增 `check_inline_scripts`（调用本机 `node --check`，无 node 时跳过），`scripts/test_check_site.py` 新增 `InlineScriptTests` 3 项（38 → 41）。
- 修复 `server.js` 路径穿越：请求路径先 URL 解码再 `path.resolve` 并校验仍在仓库根目录内，越界返回 403；`NO_OPEN=1` 时启动不打开浏览器；新增 `scripts/test_server_js.py` 2 项（首页/监控页可访问、`/../README.md` 被拒绝），测试 41 → 43。
- 搜索支持空格分隔的多关键词（需全部匹配）与中文工具拼音首字母别名（`alias` 字段，如 `wxyy` 匹配文心一言），搜索匹配逻辑抽为 `toolMatchesQuery`；`scripts/check_site.py` 校验中文工具必须有合法且不重复的 `alias`，`scripts/test_check_site.py` 新增 `AliasTests` 4 项，新增 `scripts/test_search_js.py` 4 项（提取校验 + 用 Node 执行搜索匹配函数验证多关键词与别名），测试 43 → 51。
- ROADMAP 工具数与分类数纳入检查：修正过期的工具数 34 与分类标签示例数字为 35，`scripts/check_site.py` 新增 `check_roadmap_counts`（校验「N 个 AI 工具，覆盖 M 个分类」与「全部 (N)」），`scripts/test_check_site.py` 新增 `RoadmapCountTests` 5 项（51 → 56）。
- 收录 Cline（开源 AI 编码助手，coding 分类，https://cline.bot）：`index.html` 工具数 35 → 36、「全部」标签 35 → 36、「编程」标签 7 → 8，重建 `worker.js`，README 与 ROADMAP 数量同步。
- 收录 Aider（终端开源 AI 结对编程，coding 分类，https://aider.chat）与 Descript（AI 音频与视频编辑，audio 分类，https://www.descript.com）：`index.html` 工具数 36 → 38、「全部」标签 36 → 38、「编程」标签 8 → 9、「音频」标签 3 → 4，重建 `worker.js`，README 与 ROADMAP 数量同步。
- 收录 Bolt（AI 全栈应用生成，coding 分类，https://bolt.new）与 Trae（字节跳动 AI 原生 IDE，coding 分类，https://www.trae.ai）：`index.html` 工具数 38 → 40、「全部」标签 38 → 40、「编程」标签 9 → 11，重建 `worker.js`，README 与 ROADMAP 数量同步。
- 收录 Windsurf（AI 原生 IDE，coding 分类，https://www.windsurf.com）与 Pitch（AI 演示文稿，office 分类，https://pitch.com）：`index.html` 工具数 40 → 42、「全部」标签 40 → 42、「编程」标签 11 → 12、「办公」标签 3 → 4，重建 `worker.js`，README 与 ROADMAP 数量同步。
- 收录 Zed（开源 AI 代码编辑器，coding 分类，https://zed.dev）与 Consensus（AI 学术搜索，search 分类，https://consensus.app）：`index.html` 工具数 42 → 44、「全部」标签 42 → 44、「编程」标签 12 → 13、「搜索」标签 3 → 4，重建 `worker.js`，README 与 ROADMAP 数量同步。
- 收录 海螺 AI（MiniMax 视频生成，video 分类，https://hailuoai.com）与 有道翻译（网易有道在线翻译，translate 分类，https://fanyi.youdao.com）：`index.html` 工具数 44 → 46、「全部」标签 44 → 46、「视频」标签 3 → 4、「翻译」标签 2 → 3，重建 `worker.js`，README 与 ROADMAP 数量同步。
- 收录 Continue（开源 AI 代码助手，coding 分类，https://continue.dev）与 Exa（面向 AI 的搜索引擎与 API，search 分类，https://exa.ai）：`index.html` 工具数 46 → 48、「全部」标签 46 → 48、「编程」标签 13 → 14、「搜索」标签 4 → 5，重建 `worker.js`，README 与 ROADMAP 数量同步。
- 收录 Kling（快手可灵 AI 视频生成，video 分类，https://klingai.com）与 Murf（AI 文本转语音与配音，audio 分类，https://murf.ai）：`index.html` 工具数 48 → 50、「全部」标签 48 → 50、「视频」标签 4 → 5、「音频」标签 4 → 5，重建 `worker.js`，README 与 ROADMAP 数量同步。
- 收录 CapCut（AI 视频剪辑工具，video 分类，https://capcut.com）与 Qodo（AI 代码审查与测试生成，coding 分类，https://qodo.ai）：`index.html` 工具数 50 → 52、「全部」标签 50 → 52、「视频」标签 5 → 6、「编程」标签 14 → 15，重建 `worker.js`，README 与 ROADMAP 数量同步。

## 近期

- 定期运行 `python scripts/check_links.py` 检查已收录工具的官网链接可用性，发现失效链接后通过 issue 跟踪；后续可评估手动触发的定时工作流。
- 继续按现有 8 个分类补充高质量工具，每个条目需通过 `scripts/check_site.py` 校验并同步 `worker.js`。

## 中期

- 工具数量增长后，评估把工具数据从 `index.html` 拆成独立数据文件，并同步调整 `build_worker.py` 与检查脚本。
- 搜索体验改进（例如别名/拼音匹配）需保持零后端、零追踪的纯静态实现。

## 边界

- 不引入后端、账号系统、统计或追踪脚本；保持纯静态、可直接部署到 GitHub Pages。
- 不收录导航站、合集或目录类站点，只收录 AI 工具本身。
- 新增功能以不破坏现有 `index.html` 结构与 CI 检查为前提。

## 参与方式

欢迎通过 issue 模板提交收录建议或失效链接反馈；提交 pull request 前请运行：

```bash
python scripts/check_site.py
node scripts/check_worker.mjs
python -m unittest discover -s scripts -p "test_*.py" -v
```
