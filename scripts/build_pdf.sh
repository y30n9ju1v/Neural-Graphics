#!/usr/bin/env bash
# PDF builder for Neural Graphics
# Uses Asciidoctor (HTML5 + MathJax AMS eqnums + local static fonts) + Headless Chrome Print-to-PDF
# with printed TOC, @page running header & page numbers, native PDF bookmarks, and strict publication linting.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/5] Building HTML with strict AsciiDoc checks..."
asciidoctor --failure-level=WARN -a docinfo=shared index.adoc -o index.html

echo "[2/5] Shortening long UTF-8 HTML anchor IDs for PDF 1.7 name-token compliance..."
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

echo "[3/5] Running manuscript, HTML, and Python listing publication lint..."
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

echo "[4/5] Rendering PDF via Headless Chrome (Local Fonts + MathJax AMS + Outline)..."
"$CHROME_BIN" \
  --headless=new \
  --disable-gpu \
  --no-sandbox \
  --virtual-time-budget=30000 \
  --generate-pdf-document-outline \
  --print-to-pdf="$ROOT_DIR/book.pdf" \
  --no-pdf-header-footer \
  "file://$ROOT_DIR/index.html"

echo "[5/5] Verifying PDF output with publication lint..."
python3 examples/test_book_listings.py --lint-pdf "$ROOT_DIR/book.pdf"
if command -v pdfinfo >/dev/null 2>&1; then
  pdfinfo "$ROOT_DIR/book.pdf" | grep -E "Title|Pages|File size" || true
fi
echo "Done! Generated: $ROOT_DIR/book.pdf"
