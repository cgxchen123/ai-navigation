#!/usr/bin/env python3
"""Static checks for the AI navigation site."""

import os
import re
import shutil
import subprocess
import tempfile
import sys
from collections import Counter
from pathlib import Path

from build_worker import render_worker

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
WORKER = ROOT / "worker.js"

REQUIRED_FIELDS = ("name", "desc", "url", "cat", "icon", "color")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
ALIAS_RE = re.compile(r"^[a-z]+( [a-z]+)*$")
SECRET_PATTERNS = (
    ("Cloudflare API token", re.compile(r"\b(?:cfoat|cfut)_[A-Za-z0-9_\-.]{10,}")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".zip"}
README_COUNT_RE = re.compile(r"当前收录 (\d+) 个工具，覆盖 (\d+) 个分类")


def extract_tools(html):
    match = re.search(r"const tools\s*=\s*\[(.*?)\n\];", html, re.S)
    if not match:
        raise SystemExit("FAIL: tools array not found in index.html")
    tools = []
    for obj in re.findall(r"\{([^{}]+)\}", match.group(1)):
        tools.append(dict(re.findall(r"(\w+):'([^']*)'", obj)))
    return tools


def validate_tools(tools, tabs):
    errors = []
    names = Counter()
    cats = Counter()
    aliases = Counter()
    for index, tool in enumerate(tools, 1):
        label = tool.get("name") or f"tool #{index}"
        for field in REQUIRED_FIELDS:
            if not tool.get(field):
                errors.append(f"{label}: missing field {field}")
        alias = tool.get("alias")
        if CJK_RE.search(tool.get("name", "")) and not alias:
            errors.append(f"{label}: missing alias for Chinese tool name")
        if alias:
            if not ALIAS_RE.match(alias):
                errors.append(f"{label}: invalid alias {alias}")
            aliases[alias] += 1
        if tool.get("name"):
            names[tool["name"]] += 1
        if tool.get("url") and not re.match(r"^https?://", tool["url"]):
            errors.append(f"{label}: invalid url {tool['url']}")
        if tool.get("color") and not re.match(r"^#[0-9a-fA-F]{6}$", tool["color"]):
            errors.append(f"{label}: invalid color {tool['color']}")
        if tool.get("cat"):
            cats[tool["cat"]] += 1
            if tabs and tool["cat"] not in tabs:
                errors.append(f"{label}: unknown category {tool['cat']}")
    for name, count in names.items():
        if count > 1:
            errors.append(f"duplicate tool name: {name}")
    for alias, count in aliases.items():
        if count > 1:
            errors.append(f"duplicate tool alias: {alias}")
    for cat in sorted(tabs):
        if cats.get(cat, 0) == 0:
            errors.append(f"category tab has no tools: {cat}")
    return errors


TAB_LABEL_RE = re.compile(r'data-cat="([^"]+)"[^>]*>([^<]+)<')


def check_home_links(html):
    if 'href="api-monitor.html"' not in html:
        return ["index.html: missing link to api-monitor.html"]
    return []
TAB_COUNT_RE = re.compile(r" \((\d+)\)$")


def check_tab_counts(html, tools):
    tabs = TAB_LABEL_RE.findall(html)
    if not tabs:
        return ["no category tabs found in index.html"]
    counts = Counter(tool.get("cat") for tool in tools)
    errors = []
    for cat, raw_label in tabs:
        if cat == "fav":
            continue
        label = raw_label.strip()
        match = TAB_COUNT_RE.search(label)
        if cat == "all":
            if not match:
                errors.append("all tab: missing tool count")
            elif int(match.group(1)) != len(tools):
                errors.append(f"all tab: count {match.group(1)} != {len(tools)} tools")
            continue
        if not match:
            errors.append(f"category {cat}: missing tool count in tab label {label!r}")
        elif int(match.group(1)) != counts.get(cat, 0):
            errors.append(f"category {cat}: tab count {match.group(1)} != {counts.get(cat, 0)} tools")
    return errors


def check_readme_counts(readme, tools, tabs):
    match = README_COUNT_RE.search(readme)
    if not match:
        return ["README.md: missing tool count line (当前收录 N 个工具，覆盖 M 个分类)"]
    errors = []
    tool_count, category_count = int(match.group(1)), int(match.group(2))
    actual_categories = {tool.get("cat") for tool in tools if tool.get("cat")}
    if tool_count != len(tools):
        errors.append(f"README.md: tool count {tool_count} does not match {len(tools)} tools in index.html")
    if category_count != len(actual_categories) or (tabs and category_count != len(tabs)):
        errors.append(
            f"README.md: category count {category_count} does not match "
            f"{len(actual_categories)} categories / {len(tabs)} category tabs"
        )
    return errors


ROADMAP_COUNT_RE = re.compile(r"(\d+) 个 AI 工具，覆盖 (\d+) 个分类")
ROADMAP_ALL_RE = re.compile(r"「全部 \((\d+)\)」")


def check_roadmap_counts(roadmap, tools, tabs):
    match = ROADMAP_COUNT_RE.search(roadmap)
    if not match:
        return ["ROADMAP.md: missing tool count line (N 个 AI 工具，覆盖 M 个分类)"]
    errors = []
    tool_count, category_count = int(match.group(1)), int(match.group(2))
    actual_categories = {tool.get("cat") for tool in tools if tool.get("cat")}
    if tool_count != len(tools):
        errors.append(f"ROADMAP.md: tool count {tool_count} does not match {len(tools)} tools in index.html")
    if category_count != len(actual_categories) or (tabs and category_count != len(tabs)):
        errors.append(
            f"ROADMAP.md: category count {category_count} does not match "
            f"{len(actual_categories)} categories / {len(tabs)} category tabs"
        )
    for raw in ROADMAP_ALL_RE.findall(roadmap):
        if int(raw) != len(tools):
            errors.append(f"ROADMAP.md: all tab count {raw} does not match {len(tools)} tools in index.html")
    return errors


README_TOOL_LINE_RE = re.compile(r"^- (.+?)（([a-z0-9-]+)）：(.+?)(?: 等)?$", re.M)


def check_readme_tools(readme, tools, tabs):
    lines = README_TOOL_LINE_RE.findall(readme)
    if not lines:
        return ["README.md: missing tool list overview lines"]
    names_by_cat = {}
    for tool in tools:
        if tool.get("cat"):
            names_by_cat.setdefault(tool["cat"], set()).add(tool.get("name"))
    errors = []
    listed_cats = []
    for _, cat, samples in lines:
        listed_cats.append(cat)
        if tabs and cat not in tabs:
            errors.append(f"README.md: unknown category {cat} in tool list")
            continue
        names = [item.strip() for item in samples.split("、") if item.strip()]
        if not names:
            errors.append(f"README.md: no sample tools listed for category {cat}")
        for name in names:
            if name not in names_by_cat.get(cat, set()):
                errors.append(f"README.md: sample tool {name} not found in category {cat}")
    if len(set(listed_cats)) != len(listed_cats):
        errors.append("README.md: duplicate category in tool list")
    for cat in sorted(tabs or set(names_by_cat)):
        if cat not in listed_cats:
            errors.append(f"README.md: tool list missing category {cat}")
    return errors


def check_assets(root, readme):
    errors = []
    monitor = root / "api-monitor.html"
    preview = root / "docs/preview.png"
    if not monitor.is_file():
        errors.append("api-monitor.html: missing")
    else:
        text = monitor.read_text(encoding="utf-8")
        if "示例数据" not in text or "非实时监控" not in text:
            errors.append("api-monitor.html: missing sample-data disclaimer (示例数据 / 非实时监控)")
        if 'href="index.html"' not in text:
            errors.append("api-monitor.html: missing link back to index.html")
    if not preview.is_file():
        errors.append("docs/preview.png: missing")
    if "api-monitor.html" not in readme:
        errors.append("README.md: api-monitor.html not mentioned")
    if "docs/preview.png" not in readme:
        errors.append("README.md: docs/preview.png not referenced")
    return errors


def check_inline_scripts(root):
    node = shutil.which("node")
    if node is None:
        return []
    errors = []
    for name in ("index.html", "api-monitor.html"):
        path = root / name
        if not path.is_file():
            errors.append(f"{name}: missing")
            continue
        html = path.read_text(encoding="utf-8")
        scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S | re.I)
        if not scripts:
            errors.append(f"{name}: no inline script found")
            continue
        for index, code in enumerate(scripts, 1):
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as handle:
                handle.write(code)
                tmp_path = handle.name
            try:
                result = subprocess.run([node, "--check", tmp_path], capture_output=True, text=True)
            finally:
                os.unlink(tmp_path)
            if result.returncode != 0:
                errors.append(f"{name}: inline script #{index} syntax error")
    return errors


def scan_secrets(root):
    errors = []
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for kind, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"possible {kind} in {path.relative_to(root)}")
    return errors


def main():
    html = INDEX.read_text(encoding="utf-8")
    errors = []

    tabs = set(re.findall(r'data-cat="([^"]+)"', html)) - {"all", "fav"}
    if not tabs:
        errors.append("no category tabs found in index.html")

    tools = extract_tools(html)
    if not tools:
        errors.append("no tools found in tools array")

    errors.extend(validate_tools(tools, tabs))
    errors.extend(check_tab_counts(html, tools))
    errors.extend(check_home_links(html))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    errors.extend(check_readme_counts(readme, tools, tabs))
    errors.extend(check_readme_tools(readme, tools, tabs))
    roadmap = (ROOT / "ROADMAP.md").read_text(encoding="utf-8")
    errors.extend(check_roadmap_counts(roadmap, tools, tabs))
    errors.extend(check_assets(ROOT, readme))
    errors.extend(check_inline_scripts(ROOT))

    if not WORKER.is_file():
        errors.append("worker.js is missing; run python scripts/build_worker.py")
    elif WORKER.read_text(encoding="utf-8") != render_worker(html):
        errors.append("worker.js is out of sync with index.html; run python scripts/build_worker.py")

    errors.extend(scan_secrets(ROOT))

    if errors:
        print("FAIL")
        for error in errors:
            print(" -", error)
        return 1

    cats = {tool.get("cat") for tool in tools if tool.get("cat")}
    print(f"OK: {len(tools)} tools in {len(cats)} categories, {len(tabs)} category tabs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
