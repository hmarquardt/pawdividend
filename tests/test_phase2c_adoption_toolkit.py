"""Adoption Toolkit presence, licence, linking and honest-labelling regressions."""

from __future__ import annotations

import re

from pawdividend.config import PROJECT_ROOT

TOOLKIT = PROJECT_ROOT / "doc" / "adoption-toolkit"
DOCS = (
    "README.md", "01-marketing-playbook.md", "02-sponsor-pitch-sheet.md",
    "03-operating-economics-guide.md", "04-launch-readiness-checklist.md",
    "05-campaign-starter-kit.md",
    "06-one-page-marketing-guide.md",
    "07-sponsor-outreach-suggestions.md",
    "08-operator-implementation-guide.md",
)


def test_toolkit_documents_exist():
    for name in DOCS:
        path = TOOLKIT / name
        assert path.is_file(), name
        assert path.stat().st_size > 1200, name


def test_toolkit_readme_links_resolve():
    readme = (TOOLKIT / "README.md").read_text()
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", readme)
    assert links
    for link in links:
        target = (TOOLKIT / link).resolve()
        assert target.exists(), link


def test_toolkit_states_limits_and_licence():
    readme = (TOOLKIT / "README.md").read_text()
    assert "CC BY 4.0" in readme and "LICENSE-DOCS" in readme
    assert "not legal, tax, accounting or regulatory advice" in readme
    assert "not validated" in readme.lower()
    assert "simulation-only" in readme.lower() or "simulation first" in readme.lower()
    economics = (TOOLKIT / "03-operating-economics-guide.md").read_text()
    assert "hypothetical" in economics.lower() and "illustrative" in economics.lower()
    playbook = (TOOLKIT / "01-marketing-playbook.md").read_text()
    assert "suggestion" in playbook.lower() and "how you would know" in playbook.lower()


def test_printable_html_and_pdf_exist():
    html_path = TOOLKIT / "printable" / "adoption-toolkit-print.html"
    assert html_path.is_file()
    html_text = html_path.read_text()
    assert "@page" in html_text and "Adoption Toolkit" in html_text
    assert "not legal, tax or regulatory advice" in html_text
    pdf = TOOLKIT / "adoption-toolkit.pdf"
    assert pdf.is_file(), "run scripts/34_build_adoption_toolkit_printable.py"
    assert pdf.read_bytes()[:4] == b"%PDF"
    assert pdf.stat().st_size > 20_000


def test_toolkit_does_not_add_application_routes():
    app_source = (PROJECT_ROOT / "src/pawdividend/app.py").read_text()
    assert "adoption-toolkit" not in app_source
