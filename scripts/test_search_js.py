import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
TOOLS_RE = re.compile(r"const tools = \[.*?\n\];", re.S)
CAT_LABEL_RE = re.compile(r"function catLabel\(c\) \{.*?\n\}", re.S)
MATCH_RE = re.compile(r"function toolMatchesQuery\(t, query, label\) \{.*?\n\}", re.S)


def extract_search_script(html):
    parts = []
    for pattern in (TOOLS_RE, CAT_LABEL_RE, MATCH_RE):
        match = pattern.search(html)
        if not match:
            return None
        parts.append(match.group(0))
    return "\n".join(parts)


def run_node(script):
    result = subprocess.run(
        ["node", "-e", script],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


class SearchSourceTests(unittest.TestCase):
    def test_extract_search_script_from_repository(self):
        html = INDEX.read_text(encoding="utf-8")
        script = extract_search_script(html)
        self.assertIsNotNone(script)
        self.assertIn("function toolMatchesQuery", script)

    def test_missing_search_function_returns_none(self):
        self.assertIsNone(extract_search_script("const tools = [\n];\n"))


@unittest.skipUnless(shutil.which("node"), "node not available")
class SearchBehaviorTests(unittest.TestCase):
    def setUp(self):
        script = extract_search_script(INDEX.read_text(encoding="utf-8"))
        if script is None:
            self.fail("search functions not found in index.html")
        self.script = script

    def test_multi_term_and_alias_search_behavior(self):
        cases = """
const cases = [
  ['文心一言', 'wxyy', 'chat', true],
  ['文心一言', '百度', 'chat', true],
  ['ChatGPT', 'openai 聊天', 'chat', true],
  ['ChatGPT', 'openai 翻译', 'chat', false],
  ['DeepL', '翻译', 'translate', true],
  ['豆包', 'db 字节', 'chat', true],
  ['豆包', 'db 翻译', 'chat', false],
];
for (const [name, query, cat, expected] of cases) {
  const tool = tools.find(t => t.name === name);
  if (!tool) { console.error('missing tool', name); process.exit(1); }
  const actual = toolMatchesQuery(tool, query, catLabel(cat));
  if (actual !== expected) { console.error('FAIL', name, query, actual, expected); process.exit(1); }
}
console.log('OK');
"""
        code, out, err = run_node(self.script + cases)
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "OK")

    def test_every_chinese_tool_alias_matches_itself(self):
        checks = """
const chinese = tools.filter(t => /[\\u4e00-\\u9fff]/.test(t.name));
if (chinese.length === 0) { console.error('no Chinese tools'); process.exit(1); }
for (const t of chinese) {
  if (!t.alias) { console.error('missing alias', t.name); process.exit(1); }
  if (!toolMatchesQuery(t, t.alias, catLabel(t.cat))) { console.error('alias does not match', t.name); process.exit(1); }
  if (!toolMatchesQuery(t, t.alias.toUpperCase(), catLabel(t.cat))) { console.error('uppercase alias does not match', t.name); process.exit(1); }
}
console.log('OK ' + chinese.length);
"""
        code, out, err = run_node(self.script + checks)
        self.assertEqual(code, 0, err)
        self.assertTrue(out.startswith("OK "), out)


if __name__ == "__main__":
    unittest.main()
