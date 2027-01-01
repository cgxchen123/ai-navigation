import tempfile
import unittest
from pathlib import Path

import check_site


def make_tool(**overrides):
    tool = {
        "name": "Demo",
        "desc": "demo tool",
        "url": "https://example.com",
        "cat": "chat",
        "icon": "🤖",
        "color": "#10a37f",
    }
    tool.update(overrides)
    return tool


class ExtractToolsTests(unittest.TestCase):
    def test_extract_tools_reads_fields(self):
        html = (
            "const tools = [\n"
            "  {name:'A',desc:'a',url:'https://a.example',cat:'chat',icon:'🤖',color:'#123456'},\n"
            "];\n"
        )
        tools = check_site.extract_tools(html)
        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0]["name"], "A")
        self.assertEqual(tools[0]["url"], "https://a.example")

    def test_extract_tools_missing_array_exits(self):
        with self.assertRaises(SystemExit):
            check_site.extract_tools("const other = [];\n")


class ValidateToolsTests(unittest.TestCase):
    def test_valid_tools_pass(self):
        tools = [make_tool(name="A"), make_tool(name="B", cat="image")]
        self.assertEqual(check_site.validate_tools(tools, {"chat", "image"}), [])

    def test_missing_field_reported(self):
        tools = [make_tool(desc="")]
        errors = check_site.validate_tools(tools, {"chat"})
        self.assertIn("Demo: missing field desc", errors)

    def test_invalid_url_reported(self):
        tools = [make_tool(url="ftp://example.com")]
        errors = check_site.validate_tools(tools, {"chat"})
        self.assertIn("Demo: invalid url ftp://example.com", errors)

    def test_invalid_color_reported(self):
        tools = [make_tool(color="red")]
        errors = check_site.validate_tools(tools, {"chat"})
        self.assertIn("Demo: invalid color red", errors)

    def test_unknown_category_reported(self):
        tools = [make_tool(cat="other")]
        errors = check_site.validate_tools(tools, {"chat"})
        self.assertIn("Demo: unknown category other", errors)

    def test_duplicate_name_reported(self):
        tools = [make_tool(name="Same"), make_tool(name="Same")]
        errors = check_site.validate_tools(tools, {"chat"})
        self.assertIn("duplicate tool name: Same", errors)

    def test_empty_category_tab_reported(self):
        tools = [make_tool(name="A")]
        errors = check_site.validate_tools(tools, {"chat", "image"})
        self.assertIn("category tab has no tools: image", errors)


class AliasTests(unittest.TestCase):
    def test_repository_chinese_tools_have_aliases(self):
        html = check_site.INDEX.read_text(encoding="utf-8")
        tools = check_site.extract_tools(html)
        tabs = set(check_site.re.findall(r'data-cat="([^"]+)"', html)) - {"all", "fav"}
        self.assertEqual(check_site.validate_tools(tools, tabs), [])
        chinese = [tool for tool in tools if check_site.CJK_RE.search(tool.get("name", ""))]
        self.assertTrue(chinese)
        for tool in chinese:
            self.assertTrue(tool.get("alias"), tool["name"])

    def test_missing_alias_reported(self):
        tool = make_tool(name="文心一言")
        errors = check_site.validate_tools([tool], {"chat"})
        self.assertIn("文心一言: missing alias for Chinese tool name", errors)

    def test_invalid_alias_reported(self):
        tool = make_tool(name="文心一言", alias="WXYY")
        errors = check_site.validate_tools([tool], {"chat"})
        self.assertIn("文心一言: invalid alias WXYY", errors)

    def test_duplicate_alias_reported(self):
        tools = [make_tool(name="A", alias="gpt"), make_tool(name="B", alias="gpt")]
        errors = check_site.validate_tools(tools, {"chat"})
        self.assertIn("duplicate tool alias: gpt", errors)


class TabCountTests(unittest.TestCase):
    def make_html(self, tabs):
        return "\n".join(
            f'<div class="filter-tab" data-cat="{cat}" role="tab">{label}</div>'
            for cat, label in tabs
        )

    def test_matching_counts_pass(self):
        html = self.make_html([
            ("all", "全部 (2)"),
            ("fav", "❤️ 收藏"),
            ("chat", "聊天 (1)"),
            ("image", "图像 (1)"),
        ])
        tools = [make_tool(name="A"), make_tool(name="B", cat="image")]
        self.assertEqual(check_site.check_tab_counts(html, tools), [])

    def test_category_count_mismatch_reported(self):
        html = self.make_html([
            ("all", "全部 (2)"),
            ("chat", "聊天 (2)"),
            ("image", "图像 (0)"),
        ])
        tools = [make_tool(name="A"), make_tool(name="B", cat="image")]
        self.assertEqual(
            check_site.check_tab_counts(html, tools),
            ["category chat: tab count 2 != 1 tools", "category image: tab count 0 != 1 tools"],
        )

    def test_all_count_mismatch_reported(self):
        html = self.make_html([("all", "全部 (3)"), ("chat", "聊天 (1)")])
        tools = [make_tool(name="A")]
        self.assertEqual(check_site.check_tab_counts(html, tools), ["all tab: count 3 != 1 tools"])

    def test_missing_count_reported(self):
        html = self.make_html([("all", "全部"), ("chat", "聊天")])
        tools = [make_tool(name="A")]
        self.assertEqual(
            check_site.check_tab_counts(html, tools),
            ["all tab: missing tool count", "category chat: missing tool count in tab label '聊天'"],
        )


class ReadmeCountTests(unittest.TestCase):
    def test_matching_counts_pass(self):
        readme = "当前收录 2 个工具，覆盖 2 个分类：\n"
        tools = [make_tool(name="A"), make_tool(name="B", cat="image")]
        self.assertEqual(check_site.check_readme_counts(readme, tools, {"chat", "image"}), [])

    def test_tool_count_mismatch_reported(self):
        readme = "当前收录 5 个工具，覆盖 1 个分类：\n"
        tools = [make_tool(name="A")]
        errors = check_site.check_readme_counts(readme, tools, {"chat"})
        self.assertEqual(errors, ["README.md: tool count 5 does not match 1 tools in index.html"])

    def test_category_count_mismatch_reported(self):
        readme = "当前收录 1 个工具，覆盖 3 个分类：\n"
        tools = [make_tool(name="A")]
        errors = check_site.check_readme_counts(readme, tools, {"chat"})
        self.assertEqual(
            errors,
            ["README.md: category count 3 does not match 1 categories / 1 category tabs"],
        )

    def test_missing_line_reported(self):
        errors = check_site.check_readme_counts("# no counts\n", [make_tool(name="A")], {"chat"})
        self.assertEqual(len(errors), 1)
        self.assertIn("missing tool count line", errors[0])


class RoadmapCountTests(unittest.TestCase):
    def test_matching_counts_pass(self):
        roadmap = "- 2 个 AI 工具，覆盖 2 个分类（chat、image）。\n- 如「全部 (2)」「聊天 (1)」。\n"
        tools = [make_tool(name="A"), make_tool(name="B", cat="image")]
        self.assertEqual(check_site.check_roadmap_counts(roadmap, tools, {"chat", "image"}), [])

    def test_tool_count_mismatch_reported(self):
        roadmap = "- 5 个 AI 工具，覆盖 1 个分类（chat）。\n"
        tools = [make_tool(name="A")]
        errors = check_site.check_roadmap_counts(roadmap, tools, {"chat"})
        self.assertEqual(errors, ["ROADMAP.md: tool count 5 does not match 1 tools in index.html"])

    def test_category_count_mismatch_reported(self):
        roadmap = "- 1 个 AI 工具，覆盖 3 个分类（chat）。\n"
        tools = [make_tool(name="A")]
        errors = check_site.check_roadmap_counts(roadmap, tools, {"chat"})
        self.assertEqual(
            errors,
            ["ROADMAP.md: category count 3 does not match 1 categories / 1 category tabs"],
        )

    def test_all_tab_count_mismatch_reported(self):
        roadmap = "- 1 个 AI 工具，覆盖 1 个分类（chat）。\n- 分类标签显示各类工具数量（如「全部 (34)」「聊天 (1)」）。\n"
        tools = [make_tool(name="A")]
        errors = check_site.check_roadmap_counts(roadmap, tools, {"chat"})
        self.assertEqual(errors, ["ROADMAP.md: all tab count 34 does not match 1 tools in index.html"])

    def test_missing_line_reported(self):
        errors = check_site.check_roadmap_counts("# no counts\n", [make_tool(name="A")], {"chat"})
        self.assertEqual(len(errors), 1)
        self.assertIn("missing tool count line", errors[0])


class ReadmeToolListTests(unittest.TestCase):
    def make_readme(self, lines):
        return "# demo\n\n## 工具列表\n\n" + "\n".join(lines) + "\n"

    def test_matching_tool_list_passes(self):
        readme = self.make_readme([
            "- 聊天（chat）：A、B 等",
            "- 图像（image）：C 等",
        ])
        tools = [make_tool(name="A"), make_tool(name="B"), make_tool(name="C", cat="image")]
        self.assertEqual(check_site.check_readme_tools(readme, tools, {"chat", "image"}), [])

    def test_unknown_sample_tool_reported(self):
        readme = self.make_readme(["- 聊天（chat）：A、Z 等"])
        tools = [make_tool(name="A")]
        self.assertEqual(
            check_site.check_readme_tools(readme, tools, {"chat"}),
            ["README.md: sample tool Z not found in category chat"],
        )

    def test_missing_and_unknown_category_reported(self):
        readme = self.make_readme(["- 未知（other）：A 等"])
        tools = [make_tool(name="A")]
        errors = check_site.check_readme_tools(readme, tools, {"chat"})
        self.assertIn("README.md: unknown category other in tool list", errors)
        self.assertIn("README.md: tool list missing category chat", errors)

    def test_missing_tool_list_reported(self):
        self.assertEqual(
            check_site.check_readme_tools("# demo\n", [make_tool(name="A")], {"chat"}),
            ["README.md: missing tool list overview lines"],
        )


class HomeLinkTests(unittest.TestCase):
    def test_monitor_link_passes(self):
        self.assertEqual(check_site.check_home_links('<a href="api-monitor.html">监控</a>'), [])

    def test_missing_monitor_link_reported(self):
        self.assertEqual(
            check_site.check_home_links("<p>AI 工具导航站</p>"),
            ["index.html: missing link to api-monitor.html"],
        )


class AssetTests(unittest.TestCase):
    def make_root(self, tmp, monitor='<p>静态演示页面：服务状态与可用率为示例数据，数字每次刷新随机生成，并非实时监控</p><a href="index.html">返回</a>', preview=True):
        root = Path(tmp)
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "api-monitor.html").write_text(monitor, encoding="utf-8")
        if preview:
            (root / "docs/preview.png").write_bytes(b"png")
        return root

    def test_assets_and_readme_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            readme = "![preview](docs/preview.png)\n打开 api-monitor.html 查看演示\n"
            self.assertEqual(check_site.check_assets(root, readme), [])

    def test_missing_monitor_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp)
            (root / "api-monitor.html").unlink()
            errors = check_site.check_assets(root, "api-monitor.html docs/preview.png")
            self.assertIn("api-monitor.html: missing", errors)

    def test_missing_disclaimer_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp, monitor="<p>AI API 状态监控</p>")
            errors = check_site.check_assets(root, "api-monitor.html docs/preview.png")
            self.assertTrue(any("sample-data disclaimer" in error for error in errors))

    def test_missing_back_link_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp, monitor="<p>示例数据 非实时监控</p>")
            readme = "![preview](docs/preview.png)\n打开 api-monitor.html 查看演示\n"
            errors = check_site.check_assets(root, readme)
            self.assertEqual(errors, ["api-monitor.html: missing link back to index.html"])

    def test_missing_preview_and_readme_mentions_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_root(tmp, preview=False)
            errors = check_site.check_assets(root, "")
            self.assertIn("docs/preview.png: missing", errors)
            self.assertIn("README.md: api-monitor.html not mentioned", errors)
            self.assertIn("README.md: docs/preview.png not referenced", errors)


class InlineScriptTests(unittest.TestCase):
    def test_repository_inline_scripts_compile(self):
        self.assertEqual(check_site.check_inline_scripts(check_site.ROOT), [])

    def test_inline_script_syntax_error_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("<script>const = ;</script>\n", encoding="utf-8")
            (root / "api-monitor.html").write_text("<script>console.log(1);</script>\n", encoding="utf-8")
            self.assertEqual(
                check_site.check_inline_scripts(root),
                ["index.html: inline script #1 syntax error"],
            )

    def test_missing_inline_script_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("<p>hi</p>\n", encoding="utf-8")
            (root / "api-monitor.html").write_text("<script>console.log(1);</script>\n", encoding="utf-8")
            self.assertEqual(
                check_site.check_inline_scripts(root),
                ["index.html: no inline script found"],
            )


class ScanSecretsTests(unittest.TestCase):
    def test_detects_github_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "notes.md").write_text("token: " + "ghp_" + "a" * 36 + "\n", encoding="utf-8")
            errors = check_site.scan_secrets(root)
        self.assertEqual(len(errors), 1)
        self.assertIn("possible GitHub token in notes.md", errors[0])

    def test_skips_image_suffixes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "logo.png").write_text("ghp_" + "a" * 36, encoding="utf-8")
            self.assertEqual(check_site.scan_secrets(root), [])

    def test_clean_directory_has_no_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# clean\n", encoding="utf-8")
            self.assertEqual(check_site.scan_secrets(root), [])


if __name__ == "__main__":
    unittest.main()
