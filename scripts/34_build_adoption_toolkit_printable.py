"""Render the PawDividend Adoption Toolkit into one printable HTML sheet and a local PDF."""

from __future__ import annotations

import html
import re
from pathlib import Path

from pawdividend.config import PARENT_BRAND, PROJECT_ROOT

TOOLKIT = PROJECT_ROOT / "doc" / "adoption-toolkit"
DOCS = [
    ("README.md", "Adoption Toolkit — overview"),
    ("01-marketing-playbook.md", "01 — Marketing playbook"),
    ("02-sponsor-pitch-sheet.md", "02 — Sponsor pitch sheet"),
    ("03-operating-economics-guide.md", "03 — Illustrative operating economics guide"),
    ("04-launch-readiness-checklist.md", "04 — Launch readiness checklist"),
    ("05-campaign-starter-kit.md", "05 — Campaign starter kit"),
    ("06-one-page-marketing-guide.md", "06 — One-page marketing guide"),
    ("07-sponsor-outreach-suggestions.md", "07 — Sponsor outreach suggestions"),
    ("08-operator-implementation-guide.md", "08 — Operator implementation guide"),
]
CSS = """
@page { size: A4; margin: 16mm; }
body { font-family: -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color: #16211e;
  font-size: 10.5pt; line-height: 1.45; }
h1 { color: #0e4d45; font-size: 20pt; margin: 18pt 0 6pt; }
h2 { color: #0e4d45; font-size: 14pt; margin: 12pt 0 4pt; border-bottom: 1px solid #d5ddd7; }
h3 { font-size: 12pt; margin: 10pt 0 3pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 9.5pt; }
th, td { border: 1px solid #c9d3cd; padding: 3pt 5pt; text-align: left; vertical-align: top; }
th { background: #eef2ee; }
blockquote { border-left: 3px solid #c25e00; margin: 6pt 0; padding: 3pt 8pt; background: #fef3c7; }
code { background: #eef2ee; padding: 0 2pt; }
.page-break { page-break-before: always; }
.toolkit-footer { margin-top: 14pt; border-top: 1px solid #d5ddd7; font-size: 8.5pt; color: #4b5d57; }
"""


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(?!\s)(.+?)(?<!\s)\*", r"<em>\1</em>", text)
    text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", text)
    return text


def markdown_to_html(markdown_text: str) -> str:
    out: list[str] = []
    lines = markdown_text.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("|") and index + 1 < len(lines) and set(lines[index + 1].replace("|", "").strip()) <= set("-: "):
            rows = [line]
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                rows.append(lines[index])
                index += 1
            cells = [[c.strip() for c in row.strip().strip("|").split("|")] for row in rows]
            out.append("<table>")
            for row_index, row in enumerate(cells):
                tag = "th" if row_index == 0 else "td"
                out.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in row) + "</tr>")
            out.append("</table>")
            continue
        if line.startswith("### "):
            out.append(f"<h3>{inline(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("> "):
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif line.startswith("- [ ] "):
            out.append(f"<div>☐ {inline(line[6:])}</div>")
        elif line.startswith("- ") or re.match(r"^\d+\. ", line):
            out.append(f"<div>• {inline(re.sub(r'^\d+\. ', '', line)[2:] if line.startswith('- ') else re.sub(r'^\d+\. ', '', line))}</div>")
        elif line.strip() == "---":
            out.append("<hr>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
        index += 1
    return "\n".join(out)


def build_html() -> str:
    sections = []
    for index, (name, title) in enumerate(DOCS):
        body = markdown_to_html((TOOLKIT / name).read_text(encoding="utf-8"))
        breaker = ' class="page-break"' if index else ""
        sections.append(f'<section{breaker}><p><small>{title}</small></p>{body}</section>')
    footer = (
        f'<div class="toolkit-footer">PawDividend Adoption Toolkit — {PARENT_BRAND}. '
        "Licensed CC BY 4.0. Advisory resources only: not legal, tax or regulatory advice, and "
        "not empirically validated outcomes. PawDividend is simulation-only software; live "
        "fundraising requires the separate approval checklist.</div>"
    )
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>PawDividend Adoption Toolkit</title>"
        f"<style>{CSS}</style></head><body>"
        + "\n".join(sections) + footer + "</body></html>"
    )


def main() -> None:
    printable_dir = TOOLKIT / "printable"
    printable_dir.mkdir(exist_ok=True)
    html_path = printable_dir / "adoption-toolkit-print.html"
    html_path.write_text(build_html(), encoding="utf-8")
    pdf_path = TOOLKIT / "adoption-toolkit.pdf"
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.pdf(path=str(pdf_path), format="A4", print_background=True,
                     margin={"top": "16mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
            browser.close()
    except Exception as exc:  # local PDF is optional tooling; the HTML sheet always builds
        print(f"PDF generation skipped: {type(exc).__name__}: {exc}")
    print(f"printable html: {html_path.relative_to(PROJECT_ROOT)} ({html_path.stat().st_size} bytes)")
    if pdf_path.exists():
        print(f"pdf: {pdf_path.relative_to(PROJECT_ROOT)} ({pdf_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
