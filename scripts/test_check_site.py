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
