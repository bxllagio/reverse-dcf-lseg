"""
STEG 17: Gör PDF:er av texterna och resultatrapporten.

  teknik/text/LÄS_MIG_FÖRST.md      ->  LÄS_MIG_FÖRST.pdf (projektroten)
  teknik/text/metod_underlag.md     ->  5_uppsats/metod_underlag.pdf
  teknik/text/begransningar.md      ->  5_uppsats/begransningar.pdf
  teknik/text/ekvationer.md         ->  5_uppsats/ekvationer.pdf
  5_uppsats/RESULTATRAPPORT.html    ->  3_resultat/RESULTATRAPPORT.pdf

Texterna redigeras i teknik/text/*.md och görs om till PDF här. Utskriften görs med
Google Chrome utan fönster, så samma typsnitt och diagram som på webbsidan används.

Kör:  python 2_kod/17_pdf.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import shutil
import subprocess
import tempfile
from datetime import date

import markdown

import config

CHROME_CANDIDATES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                     "/Applications/Chromium.app/Contents/MacOS/Chromium"]

DOCS = [
    ("LÄS_MIG_FÖRST.md", config.BASE_DIR / "LÄS_MIG_FÖRST.pdf", "Läs mig först"),
    ("metod_underlag.md", config.BASE_DIR / "5_uppsats" / "metod_underlag.pdf", "Underlag till metodkapitlet"),
    ("begransningar.md", config.BASE_DIR / "5_uppsats" / "begransningar.pdf", "Kända begränsningar"),
    ("ekvationer.md", config.BASE_DIR / "5_uppsats" / "ekvationer.pdf", "Modellens ekvationer"),
]

CSS = """
@page{size:A4;margin:15mm 16mm 15mm}
*{box-sizing:border-box}
body{padding-bottom:6mm;font:10pt/1.48 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Helvetica,Arial,sans-serif;color:#141413;margin:0}
.top{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid #2a78d6;padding-bottom:6px;margin-bottom:14px}
.top span{font-size:8.5pt;color:#7a7974}
h1{font-size:20pt;line-height:1.2;margin:0 0 4px;letter-spacing:-.01em}
h2{font-size:12.5pt;margin:16px 0 5px;color:#141413;break-after:avoid}
h3{font-size:11pt;margin:14px 0 4px;break-after:avoid}
p{margin:0 0 8px}ul,ol{margin:0 0 8px;padding-left:20px}li{margin:2px 0}
table{border-collapse:collapse;width:100%;margin:6px 0 12px;font-size:9.5pt;break-inside:avoid}
th{text-align:left;background:#e8eef5;-webkit-print-color-adjust:exact;print-color-adjust:exact;padding:5px 8px;border-bottom:1px solid #c9d6e6}
td{padding:5px 8px;border-bottom:1px solid #e4e3df;vertical-align:top}
code{font:9pt/1.4 "SF Mono",Menlo,Consolas,monospace;background:#f4f3ef;padding:1px 4px;border-radius:3px;
-webkit-print-color-adjust:exact;print-color-adjust:exact}
pre{background:#f4f3ef;padding:8px 10px;border-radius:6px;-webkit-print-color-adjust:exact;print-color-adjust:exact}
pre code{padding:0;background:none}
strong{font-weight:650}em{color:#3a3936}
.titlebox{margin:0 0 14px;padding:10px 12px;background:#f4f7fb;border-left:3px solid #2a78d6;
-webkit-print-color-adjust:exact;print-color-adjust:exact}
.titlebox .t{font-weight:700;font-size:11pt}.titlebox .s{font-size:9.5pt;color:#3a3936}
.titlebox .a{font-size:8.5pt;color:#52514e;margin-top:3px}
.foot{position:fixed;bottom:0;left:0;right:0;text-align:center;font-size:7.5pt;color:#7a7974;background:#fff}
"""


def chrome():
    for c in CHROME_CANDIDATES:
        if pathlib.Path(c).exists():
            return c
    found = shutil.which("google-chrome") or shutil.which("chromium")
    if not found:
        sys.exit("Hittar inte Google Chrome, som behövs för att skapa PDF:erna.")
    return found


def print_pdf(html_path: pathlib.Path, pdf_path: pathlib.Path):
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [chrome(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf-no-header",
           f"--print-to-pdf={pdf_path}", html_path.as_uri()]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if not pdf_path.exists():
        sys.exit(f"Kunde inte skapa {pdf_path}:\n{r.stderr[-2000:]}")
    print(f"Sparat: {pdf_path}")


def fix_lists(text):
    """Markdown kräver en tom rad före en lista. Lägg in den där den saknas."""
    import re
    out, prev = [], ""
    for line in text.splitlines():
        is_item = bool(re.match(r"^\s*(-|\*|\d+\.)\s", line))
        prev_item = bool(re.match(r"^\s*(-|\*|\d+\.)\s", prev))
        if is_item and prev.strip() and not prev_item and not prev.startswith("|"):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def md_doc(src_name, out, label):
    text = fix_lists((config.TEXT_DIR / src_name).read_text(encoding="utf-8"))
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    page = (f'<!doctype html><html lang="sv"><head><meta charset="utf-8"><title>{label}</title><style>{CSS}</style></head>'
            f'<meta name="author" content="{config.AUTHORS_TEXT}">'
            f'<body><div class="top"><span>{config.THESIS_TITLE} · {config.AUTHORS_TEXT}</span>'
            f'<span>{label} · {date.today().isoformat()}</span></div>'
            f'<div class="titlebox"><div class="t">{config.THESIS_TITLE}</div><div class="s">{config.THESIS_SUBTITLE}</div>'
            f'<div class="a">{config.AUTHORS_TEXT} · {config.THESIS_INSTITUTION}</div></div>'
            f'{body}<div class="foot">{config.COPYRIGHT}</div></body></html>')
    with tempfile.TemporaryDirectory() as tmp:
        h = pathlib.Path(tmp) / "doc.html"
        h.write_text(page, encoding="utf-8")
        print_pdf(h, out)


def main():
    for src, out, label in DOCS:
        md_doc(src, out, label)
    print_pdf(config.BASE_DIR / "5_uppsats" / "RESULTATRAPPORT.html", config.SUMMARY_DIR / "RESULTATRAPPORT.pdf")


if __name__ == "__main__":
    main()
