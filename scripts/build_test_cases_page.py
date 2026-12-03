#!/usr/bin/env python3
"""Build the standalone test-case catalog from docs/test_plan.md using only stdlib."""

import ast
import json
from collections import Counter
from html import escape
from pathlib import Path
import re
import textwrap

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "docs/test_plan.md"
OUTPUT = ROOT / "dashboard/static/test-cases.html"


def source_details():
    """Read test comments/docstrings without importing or executing test code."""
    result = {}
    cpp = ROOT / "tests/tests.cpp"
    text = cpp.read_text()
    for match in re.finditer(r"((?://[^\n]*\n)+)TEST\((\w+),\s*(\w+)\)", text):
        description = "\n".join(line.removeprefix("// ") for line in match[1].splitlines())
        result[f"{match[2]}.{match[3]}"] = ("tests/tests.cpp", text[:match.start()].count("\n") + 1, description)
    for path in sorted((ROOT / "python_tests").glob("test_*.py")):
        tree = ast.parse(path.read_text())
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                result[node.name] = (str(path.relative_to(ROOT)), node.lineno, ast.get_docstring(node) or "")
    return result


def read_cases():
    details = source_details()
    cases = []
    for line in PLAN.read_text().splitlines():
        if not line.startswith("| TC-"):
            continue
        case_id, name, suite, category, priority, story = [part.strip().strip("`") for part in line.strip("|").split("|")]
        base = name.split("[", 1)[0]
        if base not in details:
            raise ValueError(f"{case_id}: no test source found for {name}")
        path, number, description = details[base]
        cases.append(dict(id=case_id, name=name, suite=suite, category=category, priority=priority,
                          story=story, source=f"{path}:{number}", description=description))
    if len({case['id'] for case in cases}) != len(cases):
        raise ValueError("Duplicate test case IDs")
    return cases


def scenario_description(name):
    base, separator, parameter = name.partition("[")
    parameter = parameter.removesuffix("]") if separator else ""
    if base == "test_reaches_coordinate_destination":
        destinations = ["(0, 0)", "(-3, 4)", "(3, -4)", "(-3, -4)", "(0.2, 0.3)", "(0, 5)", "(5, 0)"]
        return f"Destination {destinations[int(parameter.removeprefix('destination'))]} meters. The mission must finish at exactly these coordinates."
    if base == "test_invalid_destination_blocks_flight":
        return "Invalid configuration: " + (parameter.replace("\\n", "; ").rstrip("; ") or "both destination coordinates are missing") + ". Reject before liftoff."
    if base in {"test_negative_check_returns_real_failure_without_changing_mission", "test_negative_buttons_show_expected_real_failure"}:
        faults = {"fuel": "empty fuel", "diagnostics": "failed X-BAT diagnostics", "power": "offline power", "navigation": "lost navigation lock", "communications": "communications down", "preparation": "diagnostics failure during preparation", "deployment": "power failure at deployment readiness", "flight": "invalid destination rejected before liftoff", "full": "communications failure aborts the full mission during preparation"}
        return f"Scenario: {faults[parameter]}. Expect process exit code 1 and the matching failure output."
    if parameter:
        return f"Scenario: {parameter}."
    return ""


def build():
    cases = read_cases()
    counts = Counter(case['suite'] for case in cases)
    coverage = json.loads((ROOT / "dashboard/static/test-coverage.json").read_text())
    known_ids = {case['id'] for case in cases}
    for key, scope in coverage.items():
        unknown = set(scope['cases']) - known_ids
        if unknown or not scope['cases']:
            raise ValueError(f"Invalid coverage mapping for {key}: {unknown}")
    cards = []
    for case in cases:
        e = {key: escape(value, quote=True) for key, value in case.items()}
        paragraphs = [f"<p>{escape(' '.join(part.split()))}</p>" for part in re.split(r"\n\s*\n", textwrap.dedent(case['description']).strip()) if part.strip()]
        scenario = scenario_description(case['name'])
        scenario_html = f'<p class="scenario">{escape(scenario)}</p>' if scenario else ''
        scopes = [key for key, scope in coverage.items() if case['id'] in scope['cases']]
        if not scopes:
            raise ValueError(f"No dashboard mapping for {case['id']}")
        dashboard_links = ' · '.join(f'<a href="/#{escape(coverage[key]["anchor"])}">{escape(coverage[key]["label"])}</a>' for key in scopes)
        cards.append(f'''<article class="case" id="{e['id']}" data-suite="{e['suite']}" data-category="{e['category']}" data-priority="{e['priority']}" data-controls="{' '.join(scopes)}">
  <div class="case-top"><a class="case-id" href="#{e['id']}">{e['id']}</a><span class="priority {e['priority']}">{e['priority']}</span></div>
  <h3><code>{e['name']}</code></h3>
  <p class="metadata">{e['suite']} · {e['category']} · User story: {e['story']}</p>
  {scenario_html}
  <p class="dashboard-links">Dashboard: {dashboard_links}</p>
  <details><summary>Purpose and verification criteria</summary>{''.join(paragraphs)}<p class="source">Source: <code>{e['source']}</code></p></details>
</article>''')
    categories = list(dict.fromkeys(case['category'] for case in cases))
    options = ''.join(f'<option>{escape(category)}</option>' for category in categories)
    control_options = ''.join(f'<option value="{escape(key)}">{escape(scope["label"])}</option>' for key, scope in coverage.items())
    html = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>X-BAT Drone Test Cases</title>
<style>
:root { color-scheme: light; --ink:#1a1d29; --muted:#596273; --line:#dde1e8; --accent:#305fc1; }
* { box-sizing: border-box; }
body { margin:0; background:#f6f7f9; color:var(--ink); font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
main { max-width:1120px; margin:0 auto; padding:36px 24px 64px; }
a { color:var(--accent); text-underline-offset:3px; }
.logo { width:190px; height:auto; display:block; margin-bottom:24px; }
h1 { font-size:clamp(26px,4vw,38px); letter-spacing:-.035em; margin:8px 0; line-height:1.2; }
h2 { font-size:20px; margin:28px 0 12px; }
.intro { max-width:780px; color:var(--muted); }
.stats { display:grid; grid-template-columns:repeat(3,1fr); gap:16px; margin:24px 0; }
.stat { padding:18px 22px; background:white; border:1px solid var(--line); border-radius:10px; }
.stat strong { display:block; font-size:30px; line-height:1.2; }.stat span { color:var(--muted); font-size:13px; }
.controls { display:grid; grid-template-columns:2fr repeat(4,1fr); gap:12px; margin:20px 0 12px; }
label { display:block; color:var(--muted); font-size:13px; }
input,select { display:block; width:100%; padding:10px; margin-top:5px; border:1px solid #bcc5d2; border-radius:6px; background:white; color:var(--ink); font:inherit; }
:focus-visible { outline:3px solid #5b8ff4; outline-offset:3px; }
.note,#result-count { color:var(--muted); font-size:13px; }.legend { margin:14px 0; }
.case { background:white; border:1px solid var(--line); border-radius:10px; padding:20px 24px; margin:12px 0; scroll-margin-top:20px; }
.case:target { border-color:var(--accent); box-shadow:0 0 0 2px #305fc122; }
.case-top { display:flex; justify-content:space-between; align-items:center; gap:12px; }
.case-id { font-size:12px; font-weight:650; letter-spacing:.05em; }.priority { padding:2px 10px; font-size:12px; font-weight:650; border-radius:20px; background:#edf0f5; }
.P0 { background:#fff0ed; color:#a23724; }.P1 { background:#eaf0fd; color:#305496; }.P2 { background:#eef1f5; color:#536174; }
h3 { font-size:15px; line-height:1.5; margin:12px 0 6px; overflow-wrap:anywhere; }code { font-family:ui-monospace,SFMono-Regular,Consolas,monospace; font-size:.9em; }
.dashboard-links { font-size:12px; line-height:1.8; }
.metadata,.source { color:var(--muted); font-size:12px; overflow-wrap:anywhere; }.scenario { font-size:14px; overflow-wrap:anywhere; }
summary { cursor:pointer; color:var(--accent); font-size:13px; }details p { font-size:14px; max-width:900px; }
footer { margin-top:32px; border-top:1px solid var(--line); padding-top:18px; color:var(--muted); font-size:13px; }
[hidden] { display:none; }
@media(max-width:650px) { main { padding:24px 16px; }.controls { grid-template-columns:1fr 1fr; }.controls label:first-child { grid-column:1/-1; }.case { padding:16px; }.stats { gap:8px; }.stat { padding:12px; }.stat strong { font-size:25px; } }
@media print { body { background:white; }main { max-width:none; padding:0; }.controls,.back,.print-hint { display:none; }.case[hidden] { display:block; }.case { break-inside:avoid; }details { display:block; } }
</style>
</head>
<body><main>
<header>
<img class="logo" src="images/ShieldLogo.png" alt="Shield" width="895" height="187">
<nav class="back" aria-label="Documentation" style="display:flex;flex-wrap:wrap;gap:10px 24px">
<a href="/">← Back to dashboard</a>
<a href="pdd.html">Program Design Document</a>
<a href="test-case-document.html">Test Case Document</a>
</nav>
<h1>X-BAT Drone Test Cases</h1>
<p class="intro">The complete test-case inventory from the Drone Flight Software test plan: checks, mission phases, coordinate travel, telemetry, and dashboard behavior.</p>
<p class="note">Static documentation snapshot. These are test definitions, not live pass/fail results. Expand a case to read its source comments and verification criteria.</p>
</header>
<div class="stats" aria-label="Test inventory totals">
<div class="stat"><strong>__TOTAL__</strong><span>Total test cases</span></div>
<div class="stat"><strong>__CPP__</strong><span>C++ · GoogleTest</span></div>
<div class="stat"><strong>__PYTHON__</strong><span>Python · pytest / Playwright</span></div>
</div>
<p class="legend note"><strong>P0</strong> Core mission or safety gate · <strong>P1</strong> Important functionality · <strong>P2</strong> Lower-impact edge case</p>
<h2>Test-case inventory</h2>
<div class="controls" role="search" aria-label="Filter test cases">
<label>Search<input id="search" type="search" placeholder="Search ID, name, scenario, or user story…"></label>
<label>Dashboard control<select id="control"><option value="">All controls</option>__CONTROLS__</select></label>
<label>Suite<select id="suite"><option value="">All suites</option><option>C++</option><option>Python</option></select></label>
<label>Test type<select id="category"><option value="">All types</option>__OPTIONS__</select></label>
<label>Priority<select id="priority"><option value="">All priorities</option><option>P0</option><option>P1</option><option>P2</option></select></label>
</div>
<p id="result-count" role="status">Showing __TOTAL__ of __TOTAL__ test cases</p>
<noscript><p>All cases are available below. Search and filters require JavaScript.</p></noscript>
<section id="cases" aria-label="Test cases">__CARDS__</section>
<p id="empty" hidden>No test cases match these filters.</p>
<footer>Source: <code>docs/test_plan.md</code>, with verification comments from the C++ and Python suites. Parameterized scenarios are listed individually; browser cases use Chromium. CI checks and static analysis are described separately in the test plan and are not counted as automated test cases.<br>Regenerate with <code>python3 scripts/build_test_cases_page.py</code>.</footer>
</main>
<script>
const cases = [...document.querySelectorAll('.case')];
const search = document.getElementById('search');
const suite = document.getElementById('suite');
const category = document.getElementById('category');
const priority = document.getElementById('priority');
const control = document.getElementById('control');
const initial = new URLSearchParams(window.location.search);
for (const [key, element] of [['q', search], ['suite', suite], ['type', category], ['priority', priority], ['control', control]]) {
    element.value = initial.get(key) || '';
}
function filterCases() {
    const query = search.value.trim().toLowerCase();
    let shown = 0;
    for (const item of cases) {
        item.hidden = !((!query || item.textContent.toLowerCase().includes(query))
            && (!control.value || item.dataset.controls.split(' ').includes(control.value))
            && (!suite.value || item.dataset.suite === suite.value)
            && (!category.value || item.dataset.category === category.value)
            && (!priority.value || item.dataset.priority === priority.value));
        if (!item.hidden) shown++;
    }
    document.getElementById('result-count').textContent = `Showing ${shown} of ${cases.length} test cases`;
    document.getElementById('empty').hidden = shown !== 0;
    const url = new URL(window.location.href);
    for (const [key, element] of [['q', search], ['suite', suite], ['type', category], ['priority', priority], ['control', control]]) {
        if (element.value) url.searchParams.set(key, element.value);
        else url.searchParams.delete(key);
    }
    window.history.replaceState(null, '', url);
}
for (const element of [search, suite, category, priority, control]) element.addEventListener('input', filterCases);
filterCases();
</script>
</body></html>
'''
    for token, value in {'__TOTAL__': str(len(cases)), '__CPP__': str(counts['C++']), '__PYTHON__': str(counts['Python']), '__OPTIONS__': options, '__CARDS__': '\n'.join(cards), '__CONTROLS__': control_options}.items():
        html = html.replace(token, value)
    OUTPUT.write_text(html)
    print(f"Built {OUTPUT.relative_to(ROOT)}: {len(cases)} test cases ({counts['C++']} C++, {counts['Python']} Python)")


if __name__ == '__main__':
    build()
