#!/usr/bin/env python3
"""AsciiDoc Python Listing & HTML Lint Verifier for Neural Graphics."""

from __future__ import annotations
import argparse
import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_ADOC = ROOT / "index.adoc"
PYTHON_BLOCK_RE = re.compile(r"\[source,\s*python[^\]]*\]\s*\n----\n(.*?)\n----", re.DOTALL)


def get_ordered_adoc_files() -> list[Path]:
    if INDEX_ADOC.exists():
        includes = re.findall(r"^include::([^\[]+)\[\]", INDEX_ADOC.read_text(encoding="utf-8"), flags=re.M)
        files = [ROOT / inc for inc in includes if (ROOT / inc).exists()]
        if files:
            return files
    return sorted(p for p in ROOT.glob("*.adoc") if p.name != "index.adoc")


def extract_listings() -> list[tuple[str, int, str]]:
    out = []
    for path in get_ordered_adoc_files():
        text = path.read_text(encoding="utf-8")
        for idx, m in enumerate(PYTHON_BLOCK_RE.finditer(text), start=1):
            out.append((path.name, idx, m.group(1)))
    return out


def lint_html(html_path: Path) -> list[str]:
    if not html_path.exists():
        return [f"HTML file not found: {html_path}"]
    html = html_path.read_text(encoding="utf-8")
    errors: list[str] = []

    raw_lm = re.findall(r"latexmath:\[", html)
    if raw_lm:
        errors.append(f"Found {len(raw_lm)} unprocessed 'latexmath:[' tokens in {html_path.name}")

    prose = re.sub(r"<(pre|code|script|style)[^>]*>.*?</\1>", "", html, flags=re.S)
    if prose.count("`"):
        errors.append(f"Found {prose.count('`')} leaked backtick(s) in HTML prose")

    toc_m = re.search(r'<div id="toc".*?</div>\s*</div>', html, flags=re.S)
    if toc_m:
        raw_toc = re.findall(r"\\[a-zA-Z]+", toc_m.group(0))
        if raw_toc:
            errors.append(f"Found raw LaTeX command(s) in TOC: {raw_toc[:5]}")

    for img_m in re.finditer(r'<img\s+[^>]*>', html):
        tag = img_m.group(0)
        if re.search(r'height="[^0-9"]', tag):
            errors.append(f"Malformed height attribute: {tag[:100]}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--lint-html", type=Path, default=None)
    args = parser.parse_args()

    listings = extract_listings()
    print(f"Found {len(listings)} Python code listings across AsciiDoc chapters.")

    syntax_errors = 0
    for fname, idx, code in listings:
        try:
            ast.parse(code)
        except SyntaxError as exc:
            print(f"[SYNTAX ERROR] {fname} #{idx}: {exc}")
            syntax_errors += 1
    if syntax_errors:
        return 1
    print(f"Syntax check PASSED ({len(listings)}/{len(listings)}).")

    if args.lint_html is not None:
        errs = lint_html(args.lint_html)
        if errs:
            for e in errs:
                print(f"[HTML LINT ERROR] {e}")
            return 1
        print(f"HTML lint PASSED ({args.lint_html}).")

    if args.run:
        passed = skipped = failed = 0
        with tempfile.TemporaryDirectory() as tmpdir:
            for fname, idx, code in listings:
                if any(pkg in code for pkg in ("slangpy", "pytorch3d", "nvdiffrast", "triton")):
                    print(f"[SKIP-OPTIONAL-SDK] {fname} #{idx}")
                    skipped += 1
                    continue
                script = Path(tmpdir) / f"{fname.replace('.', '_')}_{idx}.py"
                script.write_text(code, encoding="utf-8")
                proc = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, timeout=args.timeout)
                if proc.returncode != 0:
                    print(f"[RUN FAIL] {fname} #{idx}:\n{proc.stderr.strip()}")
                    failed += 1
                else:
                    passed += 1
        print(f"Execution summary: {passed} passed, {skipped} skipped (optional SDK), {failed} failed.")
        if failed:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
