#!/usr/bin/env bash
# PDF builder for Neural Graphics
# Uses Asciidoctor (HTML5 + MathJax + Noto Sans KR) + Headless Chrome Print-to-PDF
# with printed TOC, @page running header & page numbers, and native PDF bookmarks.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/4] Building HTML with strict AsciiDoc checks..."
asciidoctor --failure-level=WARN -a docinfo=shared index.adoc -o index.html

echo "[2/4] Running HTML lint & Python listing syntax checks..."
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

echo "[3/4] Rendering PDF via Headless Chrome (Noto Sans KR + MathJax + Outline)..."
"$CHROME_BIN" \
  --headless=new \
  --disable-gpu \
  --no-sandbox \
  --virtual-time-budget=25000 \
  --generate-pdf-document-outline \
  --print-to-pdf="$ROOT_DIR/book.pdf" \
  --no-pdf-header-footer \
  "file://$ROOT_DIR/index.html"

echo "[4/4] Verifying PDF output..."
if command -v pdfinfo >/dev/null 2>&1; then
  pdfinfo "$ROOT_DIR/book.pdf" | grep -E "Title|Pages|File size" || true
fi
echo "Done! Generated: $ROOT_DIR/book.pdf"
