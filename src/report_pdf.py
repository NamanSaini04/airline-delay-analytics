"""Render reports/full_report.md to a print-styled PDF via headless Chrome.

Run from the project root:
    python -m src.report_pdf

The markdown is the single source of truth; the PDF is always regenerated
from it, so the two can never drift apart.
"""

import subprocess
from pathlib import Path

import markdown

from src.config import PROJECT_ROOT

REPORTS = PROJECT_ROOT / "reports"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS = """
@page { size: A4; margin: 18mm 16mm; }
* { box-sizing: border-box; }
body {
  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 10.5pt; line-height: 1.55; color: #1a1a2e; margin: 0;
}
h1 { font-size: 15.5pt; line-height: 1.25; margin: 0 0 4pt; color: #0f1f3d;
     white-space: nowrap; text-align: center; }
body > h3:first-of-type { text-align: center; }
h2 { font-size: 15pt; margin: 22pt 0 8pt; color: #0f1f3d;
     border-bottom: 2px solid #4C72B0; padding-bottom: 3pt;
     page-break-after: avoid; }
h3 { font-size: 12pt; margin: 14pt 0 6pt; color: #23395d; page-break-after: avoid; }
p, li { text-align: justify; }
img { max-width: 100%; height: auto; display: block; margin: 10pt auto;
      page-break-inside: avoid; border: 1px solid #e3e6ec; }
table { border-collapse: collapse; width: 100%; margin: 10pt 0; font-size: 9pt; }
tr { page-break-inside: avoid; }          /* long tables may split, rows never do */
thead { display: table-header-group; }    /* repeat header row on a new page */
th, td { border: 1px solid #c9d1de; padding: 4pt 6pt; text-align: left; }
th { background: #eef2f8; color: #0f1f3d; }
tr:nth-child(even) td { background: #f7f9fc; }
code { font-family: Menlo, monospace; font-size: 9pt; background: #f0f2f6;
       padding: 1pt 3pt; border-radius: 3px; }
hr { border: none; border-top: 1px solid #c9d1de; margin: 16pt 0; }
a { color: #2b5aa0; text-decoration: none; }
"""


def build(name: str = "full_report") -> Path:
    md_text = (REPORTS / f"{name}.md").read_text()
    body = markdown.markdown(md_text, extensions=["tables", "smarty"])
    html_path = REPORTS / f".{name}.build.html"  # hidden temp file next to figures/
    html_path.write_text(
        f'<!DOCTYPE html><html><head><meta charset="utf-8">'
        f"<style>{CSS}</style></head><body>{body}</body></html>"
    )
    pdf_path = REPORTS / f"{name}.pdf"
    try:
        subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={pdf_path}", html_path.as_uri()],
            check=True, capture_output=True,
        )
    finally:
        html_path.unlink(missing_ok=True)
    return pdf_path


if __name__ == "__main__":
    out = build()
    print(f"written: {out} ({out.stat().st_size / 1e6:.1f} MB)")
