#!/usr/bin/env bash
# PDF builder for Neural Graphics
# 2-pass build: Asciidoctor (HTML5 + MathJax AMS eqnums + KoPubWorldDotum_Pro)
# + Headless Chrome Print-to-PDF with printed TOC page numbers, @page headers/footers,
# native PDF bookmarks, and strict publication linting.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/6] Building HTML with strict AsciiDoc checks..."
asciidoctor --failure-level=WARN -a docinfo=shared index.adoc -o index.html

echo "[2/6] Shortening long UTF-8 HTML anchor IDs for PDF 1.7 name-token compliance..."
python3 -c '
import re
from pathlib import Path
from urllib.parse import quote

p = Path("index.html")
html = p.read_text(encoding="utf-8")
long_ids = []
for m in re.finditer(r"id=\"([^\"]+)\"", html):
    val = m.group(1)
    if len(quote(val, safe="").encode("ascii")) > 80 and val not in long_ids:
        long_ids.append(val)
mapping = {old: f"sec-{idx:03d}" for idx, old in enumerate(long_ids, 1)}
for old, new in mapping.items():
    html = html.replace(f"id=\"{old}\"", f"id=\"{new}\"")
    html = html.replace(f"href=\"#{old}\"", f"href=\"#{new}\"")
p.write_text(html, encoding="utf-8")
print(f"Normalized {len(mapping)} long anchor IDs.")
'

echo "[3/6] Running manuscript, HTML, and Python listing publication lint..."
python3 examples/test_book_listings.py --lint-html index.html

CHROME_BIN=""
for candidate in \
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  "google-chrome" \
  "chromium" \
  "chromium-browser"; do
  if command -v "$candidate" >/dev/null 2>&1 || [ -x "$candidate" ]; then
    CHROME_BIN="$candidate"
    break
  fi
done

if [ -z "$CHROME_BIN" ]; then
  echo "ERROR: Chrome/Chromium not found." >&2
  exit 1
fi

echo "[4/6] Pass 1: Rendering PDF via Headless Chrome to collect exact section page numbers..."
"$CHROME_BIN" \
  --headless=new \
  --disable-gpu \
  --no-sandbox \
  --virtual-time-budget=30000 \
  --generate-pdf-document-outline \
  --print-to-pdf="$ROOT_DIR/book.pdf" \
  --no-pdf-header-footer \
  "file://$ROOT_DIR/index.html"

echo "[5/6] Injecting exact page numbers into printed TOC & Pass 2 PDF render..."
python3 -c '
import html as html_mod
import re
import subprocess
from pathlib import Path

raw_pdf = subprocess.check_output(["pdftotext", "book.pdf", "-"], text=True)
pages = [re.sub(r"\s+", " ", p) for p in raw_pdf.split("\x0c")]

# Find first body page (after TOC: where 머리말 appears as main heading, page >= 4)
body_start = 4
for idx in range(3, min(10, len(pages))):
    if "커리큘럼 참고 안내" in pages[idx]:
        body_start = idx
        break

p = Path("index.html")
doc = p.read_text(encoding="utf-8")
toc_m = re.search(r"(<div id=\"toc\"[^>]*>.*?</div>\s*</div>)", doc, flags=re.S)
if toc_m:
    toc_html = toc_m.group(1)
    cursor = body_start
    matched = 0
    total = 0

    def add_pg(m: re.Match) -> str:
        nonlocal cursor, matched, total
        total += 1
        prefix, label, suffix = m.group(1), m.group(2), m.group(3)
        clean = re.sub(r"<[^>]+>", "", html_mod.unescape(label))
        clean = re.sub(r"\s+", " ", clean).strip()
        # Match heading sequentially from current cursor (or fallback scan from body_start)
        found = None
        for probe in (clean, clean[:28]):
            if not probe:
                continue
            for pi in range(cursor, len(pages)):
                if probe in pages[pi]:
                    found = pi + 1
                    cursor = pi
                    break
            if found is not None:
                break
        if found is None:
            for pi in range(body_start, len(pages)):
                if clean[:24] in pages[pi]:
                    found = pi + 1
                    break
        if found is not None:
            matched += 1
            return f"{prefix}<span>{label}</span><span class=\"toc-dots\"></span><span class=\"toc-pg\">{found}</span>{suffix}"
        return m.group(0)

    new_toc = re.sub(r"(<a href=\"#[^\"]+\">)(.*?)(</a>)", add_pg, toc_html, flags=re.S)
    doc = doc[:toc_m.start(1)] + new_toc + doc[toc_m.end(1):]
    p.write_text(doc, encoding="utf-8")
    print(f"Injected TOC page numbers for {matched}/{total} entries (body starts p.{body_start+1}).")
'

"$CHROME_BIN" \
  --headless=new \
  --disable-gpu \
  --no-sandbox \
  --virtual-time-budget=30000 \
  --generate-pdf-document-outline \
  --print-to-pdf="$ROOT_DIR/book.pdf" \
  --no-pdf-header-footer \
  "file://$ROOT_DIR/index.html"

echo "[6/6] Verifying PDF output with publication lint..."
python3 examples/test_book_listings.py --lint-pdf "$ROOT_DIR/book.pdf"
if command -v pdfinfo >/dev/null 2>&1; then
  pdfinfo "$ROOT_DIR/book.pdf" | grep -E "Title|Pages|File size" || true
fi
echo "Done! Generated: $ROOT_DIR/book.pdf"
