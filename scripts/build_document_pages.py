#!/usr/bin/env python3
"""Render the project's two Markdown documents as standalone HTML, using stdlib."""

from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "dashboard/static"


def inline(text):
    """Render the inline Markdown forms used by the project documents."""
    tokens = re.split(r"(`[^`]+`|\[[^\]]+\]\([^)]+\)|\*\*.+?\*\*)", text)
    result = []
    for token in tokens:
        if token.startswith('`') and token.endswith('`'):
            result.append('<code>' + escape(token[1:-1]) + '</code>')
        elif token.startswith('**') and token.endswith('**'):
            result.append('<strong>' + inline(token[2:-2]) + '</strong>')
        elif match := re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", token):
            href = match[2].replace('../dashboard/static/', '').replace('/static/test-cases.html', 'test-cases.html')
            result.append(f'<a href="{escape(href, quote=True)}">{inline(match[1])}</a>')
        else:
            result.append(escape(token))
    return ''.join(result)


def diagram(text):
    """Replace source placeholders with accessible diagrams based on the code/workflow."""
    if 'mission state machine' in text:
        states = ['Idle', 'Preparing', 'Flying', 'DestinationReached', 'PayloadReleased']
        return '<figure class="diagram"><ol class="flow">' + ''.join(f'<li>{state}</li>' for state in states) + '</ol><p class="failure"><strong>Failed</strong> ← preparation fails, invalid position/destination while flying, flight tick limit, or deployment readiness fails.</p><figcaption>Mission progression. Flying repeats until both coordinates match the destination. PayloadReleased and Failed are terminal states.</figcaption></figure>'
    if 'technical stack' in text:
        return '<figure class="diagram"><ol class="flow"><li>Browser<br><small>HTML · CSS · JavaScript</small></li><li>Flask dashboard<br><small>Build and run commands</small></li><li>Drone executable<br><small>C++ mission simulation</small></li><li>SQLite<br><small>Coordinate telemetry</small></li></ol><figcaption>The dashboard also reads SQLite telemetry directly and runs CTest and pytest.</figcaption></figure>'
    if 'CI pipeline' in text:
        return '<figure class="diagram"><p><strong>Push or pull request → two parallel GitHub Actions jobs</strong></p><div class="ci-jobs"><div><strong>C++ job</strong><ol><li>Install dependencies</li><li>Configure and build</li><li>Run CTest</li><li>General static analysis</li><li>Partial MISRA-addon check</li></ol></div><div><strong>Python job</strong><ol><li>Build Drone independently</li><li>Set up Python and dependencies</li><li>Install Chromium</li><li>Run pytest, including browser tests</li></ol></div></div><figcaption>Both jobs must pass. The MISRA-addon check does not establish MISRA C++ compliance.</figcaption></figure>'
    raise ValueError(f'Unrecognized embedded content: {text}')


def render_markdown(text):
    """Render headings, paragraphs, lists, tables, and code blocks used in these files."""
    lines = text.splitlines()
    output, toc, headings = [], [], set()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        if line.startswith('# '):
            index += 1
            continue
        if match := re.match(r'^(#{2,6}) (.+)$', line):
            level, title = len(match[1]), match[2]
            identifier = 'section-' + re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
            if identifier in headings:
                raise ValueError(f'Duplicate heading: {title}')
            headings.add(identifier)
            output.append(f'<h{level} id="{identifier}">{inline(title)}</h{level}>')
            if level == 2:
                toc.append((identifier, title))
            index += 1
        elif line.startswith('[embedded content:'):
            output.append(diagram(line))
            index += 1
        elif line.startswith('```'):
            index += 1
            code = []
            while index < len(lines) and not lines[index].startswith('```'):
                code.append(lines[index])
                index += 1
            output.append('<pre><code>' + escape('\n'.join(code)) + '</code></pre>')
            index += 1
        elif line.startswith('|'):
            rows = []
            while index < len(lines) and lines[index].strip().startswith('|'):
                cells = [cell.strip() for cell in lines[index].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', cell) for cell in cells):
                    rows.append(cells)
                index += 1
            header = '<thead><tr>' + ''.join(f'<th scope="col">{inline(cell)}</th>' for cell in rows[0]) + '</tr></thead>'
            body = '<tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(cell)}</td>' for cell in row) + '</tr>' for row in rows[1:]) + '</tbody>'
            output.append('<div class="table-wrap" tabindex="0" role="region" aria-label="Document table; scroll horizontally for all columns"><table>' + header + body + '</table></div>')
        elif line.startswith('- '):
            items = []
            while index < len(lines) and lines[index].strip().startswith('- '):
                items.append('<li>' + inline(lines[index].strip()[2:]) + '</li>')
                index += 1
            output.append('<ul>' + ''.join(items) + '</ul>')
        else:
            paragraph = [line]
            index += 1
            while index < len(lines) and lines[index].strip() and not re.match(r'^(#|\||- |\[embedded content:|```)', lines[index].strip()):
                paragraph.append(lines[index].strip())
                index += 1
            output.append('<p>' + inline(' '.join(paragraph)) + '</p>')
    return '\n'.join(output), toc


STYLE = '''
:root{color-scheme:light;--ink:#1a1d29;--muted:#596273;--line:#dde1e8;--accent:#305fc1}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f6f7f9;color:var(--ink);font:15px/1.75 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
a{color:var(--accent);text-underline-offset:3px}.shell{max-width:1360px;margin:auto;padding:32px 28px 64px}.logo{display:block;width:190px;height:auto;margin-bottom:22px}
.document-nav{display:flex;flex-wrap:wrap;gap:10px 24px;font-size:13px}.document-nav a[aria-current=page]{font-weight:700;color:var(--ink)}
header{padding-bottom:28px}h1{font-size:clamp(27px,4vw,40px);line-height:1.2;letter-spacing:-.035em;margin:24px 0 14px}.subtitle{color:var(--muted);max-width:850px;margin:0}
.layout{display:grid;grid-template-columns:230px minmax(0,1fr);gap:28px;align-items:start}.contents{position:sticky;top:20px;background:white;border:1px solid var(--line);border-radius:10px;padding:18px;font-size:12px;max-height:90vh;overflow:auto}.contents h2{font-size:14px;margin:0 0 12px}.contents ol{list-style:none;padding-left:0;margin:0}.contents li{margin:8px 0}.contents a{text-decoration:none}
article{min-width:0;background:white;border:1px solid var(--line);border-radius:10px;padding:32px 36px}article>p:first-child{color:var(--muted);font-size:13px}h2{font-size:23px;line-height:1.4;margin:36px 0 14px;padding-top:8px;border-top:1px solid var(--line);scroll-margin-top:20px}h3{font-size:18px;line-height:1.5;margin:28px 0 12px;scroll-margin-top:20px}p,li{overflow-wrap:anywhere}p{margin:12px 0}li{margin:6px 0}ul{padding-left:23px}
code{font:0.87em/1.6 ui-monospace,SFMono-Regular,Consolas,monospace;background:#f1f3f7;padding:1px 4px;border-radius:3px;overflow-wrap:anywhere}pre{overflow:auto;background:#f1f3f7;padding:16px;border-radius:6px}pre code{padding:0}
.table-wrap{max-width:100%;overflow:auto;border:1px solid var(--line);border-radius:6px;margin:20px 0}table{border-collapse:collapse;width:100%;font-size:12px;line-height:1.6}th,td{text-align:left;vertical-align:top;padding:10px 12px;border-bottom:1px solid var(--line);min-width:100px}th{background:#f3f5f8;font-weight:650}tbody tr:last-child td{border-bottom:0}td code{background:none;padding:0;word-break:normal}td{overflow-wrap:anywhere}
.diagram{margin:24px 0;padding:22px;background:#f6f8fc;border:1px solid var(--line);border-radius:8px}.flow{display:flex;flex-wrap:wrap;gap:12px 22px;list-style:none;padding:0;margin:0}.flow>li{position:relative;padding:10px 12px;border:1px solid #bdccea;background:white;border-radius:6px;font-size:12px;font-weight:600}.flow>li:not(:last-child)::after{content:'→';position:absolute;right:-19px;top:10px;color:var(--accent)}small,figcaption{font-size:12px;color:var(--muted);font-weight:400}figcaption{margin-top:14px}.failure{font-size:13px;color:#a23724}.ci-jobs{display:grid;grid-template-columns:1fr 1fr;gap:18px}.ci-jobs>div{padding:16px;background:white;border:1px solid var(--line);border-radius:6px;font-size:13px}.ci-jobs ol{padding-left:20px}
footer{color:var(--muted);font-size:12px;margin-top:24px}:focus-visible{outline:3px solid #5b8ff4;outline-offset:3px}.skip{position:absolute;left:-10000px}.skip:focus{position:static}
@media(max-width:850px){.layout{grid-template-columns:1fr}.contents{position:static;max-height:none}.contents ol{columns:2}.shell{padding:24px 16px}article{padding:20px}table{min-width:660px}}
@media(max-width:480px){.contents ol{columns:1}.ci-jobs{grid-template-columns:1fr}.diagram{padding:14px}h2{font-size:21px}article{padding:16px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{body{background:white}.shell{max-width:none;padding:0}.contents,.document-nav,.skip{display:none}.layout{display:block}article{border:0;padding:0}.table-wrap{overflow:visible}table{font-size:9px}h2,h3{break-after:avoid}.diagram,tr{break-inside:avoid}}
'''


def build():
    documents = [
        ('docs/program_design_document.md', 'pdd.html', 'Program Design Document',
         'The X-BAT simulator’s purpose, user stories, requirements, architecture, data model, and operating assumptions.'),
        ('docs/test_plan.md', 'test-case-document.html', 'Test Case Document',
         'The complete test plan: strategy, acceptance criteria, priorities, coverage, all 104 case IDs, CI checks, and known limitations.'),
    ]
    for source, filename, title, subtitle in documents:
        content, headings = render_markdown((ROOT / source).read_text())
        contents = ''.join(f'<li><a href="#{identifier}">{inline(heading)}</a></li>' for identifier, heading in headings)
        nav = '<a href="/">← Dashboard</a>'
        for target, label in [('pdd.html', 'Program Design Document'), ('test-case-document.html', 'Test Case Document'), ('test-cases.html', 'Search test cases')]:
            current = ' aria-current="page"' if target == filename else ''
            nav += f'<a href="{target}"{current}>{label}</a>'
        html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>X-BAT — {escape(title)}</title><style>{STYLE}</style></head>
<body><a class="skip" href="#document">Skip to document</a><div class="shell">
<header><img class="logo" src="images/ShieldLogo.png" alt="Shield" width="895" height="187">
<nav class="document-nav" aria-label="Documentation">{nav}</nav>
<h1>X-BAT — {escape(title)}</h1><p class="subtitle">{escape(subtitle)}</p></header>
<div class="layout"><aside class="contents"><nav aria-label="Table of contents"><h2>Contents</h2><ol>{contents}</ol></nav></aside>
<article id="document" aria-label="{escape(title)}">{content}</article></div>
<footer>Static HTML edition of <code>{source}</code>. Regenerate with <code>python3 scripts/build_document_pages.py</code>.{' This page presents the full Test Plan as the Test Case Document; the searchable case catalog is linked above.' if filename == 'test-case-document.html' else ''}</footer>
</div></body></html>
'''
        (STATIC / filename).write_text(html)
        print(f'Built dashboard/static/{filename}: {len(headings)} sections')


if __name__ == '__main__':
    build()
