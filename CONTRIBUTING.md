# 贡献指南

感谢愿意改进 AI 工具导航站。提 issue 或 pull request 之前，请先看下面几条约定。

## 报告问题

- 收录建议：说明工具名称、官网地址、建议分类（chat、image、search、coding、office、video、audio、translate 之一），并确认它是 AI 工具本身，而不是导航站或合集。
- 失效链接：附上工具名称与当前地址，说明访问时看到的错误（404、域名过期等）。
- 功能问题：说明浏览器、复现步骤、期望结果与实际结果。

## 提交改动

1. 先开 issue 描述要改的内容，避免重复劳动。
2. Fork 仓库并新建分支；工具数据只改 `index.html` 里的 `tools` 数组，不要手改 `worker.js`。
3. 改完 `index.html` 后运行 `python scripts/build_worker.py` 同步 `worker.js`。
4. 本地确认以下命令全部通过：

   ```bash
   python scripts/check_site.py
   node scripts/check_worker.mjs
   python -m unittest discover -s scripts -p "test_*.py" -v
   ```

5. 提交 pull request，说明改动内容与验证结果。

## 约定

- 不要把 API Token、密钥或 `.env` 文件提交进仓库；凭据只放本机环境变量。
- 新增工具要填写真实可访问的官网链接，不要编造地址。
- 保持站点零构建依赖：页面是纯静态 HTML/CSS/JS，本地预览用 `server.py` 或 `server.js`。
