"""Rebuild paper/compaction-eval.pdf from PAPER.md.

Needs the `markdown` package (pip install markdown) and Google Chrome.
Usage: python3 paper/build.py
"""
import pathlib
import re
import subprocess
import sys
import tempfile

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = (
    "body{font-family:Georgia,serif;font-size:10.5pt;line-height:1.4;max-width:7in;margin:auto}"
    "h1{font-size:17pt}h2{font-size:12.5pt;margin-top:1.2em}"
    "table{border-collapse:collapse;font-size:9pt}"
    "td,th{border:1px solid #999;padding:3px 5px;vertical-align:top}code{font-size:9pt}"
)


def main() -> int:
    src = (ROOT / "PAPER.md").read_text()
    src = re.sub(r"\A---\n.*?\n---\n", "", src, flags=re.S)  # status header is repo-only
    body = markdown.markdown(src, extensions=["tables", "fenced_code"])
    out = ROOT / "paper" / "compaction-eval.pdf"
    with tempfile.TemporaryDirectory() as d:
        html = pathlib.Path(d) / "paper.html"
        html.write_text(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>")
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={out}", str(html)], check=True, capture_output=True)
    print(f"{out.relative_to(ROOT)}: {out.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
