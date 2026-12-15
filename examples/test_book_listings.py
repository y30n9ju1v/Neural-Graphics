#!/usr/bin/env python3
"""AsciiDoc Python Listing, Manuscript, HTML, and PDF Publication Linter for Neural Graphics."""

from __future__ import annotations

import argparse
import ast
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_ADOC = ROOT / "index.adoc"
PYTHON_BLOCK_RE = re.compile(r"\[source,\s*python[^\]]*\]\s*\n----\n(.*?)\n----", re.DOTALL)

RAW_LATEX_PROSE_RE = re.compile(
    r"\\(texttt|textbf|emph|chapter|markboth|small|setlength|renewcommand|arraybackslash|setstretch|ref|cite)\b"
    r"|label=\{|\*\*Table/Figure:\*\*|\*\*Listing:"
)
STRAY_LATEX_RE = re.compile(r"llX@\{\}|\(\(app:[^)]+\)\)")
VAGUE_CITE_RE = re.compile(r"\((Team|Inc|Adlr),?\s*\d{4}[a-z]?\)")
ORPHAN_START_RE = re.compile(r"^(은|는|을|를|의|에서|에서는|에는|에도|처럼|대로|로|으로|와|과)\s")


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


def _strip_inline_code_and_math(line: str) -> str:
    """Remove latexmath:[...] and backtick inline code spans before prose-only checks."""
    # Remove latexmath:[...] (handling simple nested brackets once)
    s = re.sub(r"latexmath:\[(?:[^\[\]]|\[[^\]]*\])*\]", "", line)
    s = re.sub(r"``[^`]*``", "", s)
    s = re.sub(r"`[^`]*`", "", s)
    return s


def lint_manuscript() -> list[str]:
    errors: list[str] = []
    all_labels: set[str] = set()
    all_eqrefs: list[tuple[str, int, str]] = []

    bib_path = ROOT / "references.bib"
    if not bib_path.exists():
        errors.append("Missing bibliography file: references.bib")

    for path in get_ordered_adoc_files():
        raw = path.read_bytes()
        if b"\x00" in raw:
            errors.append(f"{path.name}: contains {raw.count(b'\\x00')} NUL byte(s)")
        text = raw.decode("utf-8", errors="replace")
        for m in re.finditer(r"\\label\{([^}]+)\}", text):
            all_labels.add(m.group(1))

        in_code = False
        in_stem = False
        in_sidebar = False
        in_table = False
        just_closed_table = False
        list_depth = 0  # Tracks current unordered list nesting depth (* = 1, ** = 2, ...)

        for lineno, line in enumerate(text.splitlines(), start=1):
            s_strip = line.strip()

            if s_strip == "----":
                in_code = not in_code
                list_depth = 0
                just_closed_table = False
                continue
            if s_strip == "++++":
                in_stem = not in_stem
                list_depth = 0
                just_closed_table = False
                continue
            if in_code:
                continue
            if in_stem:
                if "^__" in line or "**" in line:
                    errors.append(f"{path.name}:{lineno}: corrupted math markup inside [stem] block: {s_strip[:80]}")
                continue

            if s_strip == "****":
                in_sidebar = not in_sidebar
                list_depth = 0
                just_closed_table = False
                continue

            if s_strip == "|===":
                if in_table:
                    in_table = False
                    just_closed_table = True
                else:
                    in_table = True
                    just_closed_table = False
                list_depth = 0
                continue

            # Detect broken |=== tables followed by LaTeX '&' rows
            if not in_table:
                if just_closed_table:
                    if s_strip != "":
                        if " & " in line or (line.rstrip().endswith(r"\\") and "&" in line):
                            errors.append(
                                f"{path.name}:{lineno}: broken table (LaTeX '&' row after |===): {s_strip[:80]}"
                            )
                        just_closed_table = False
                elif line.count(" & ") >= 2 or (line.rstrip().endswith(r"\\") and " & " in line):
                    errors.append(
                        f"{path.name}:{lineno}: stray LaTeX table row ('&') outside |=== table: {s_strip[:80]}"
                    )

            # Detect top-level '*** ' (or deeper) bullets outside nested lists
            bullet_m = re.match(r"^(\*+)\s+", line)
            if bullet_m:
                depth = len(bullet_m.group(1))
                if depth >= 3 and list_depth < depth - 1:
                    errors.append(
                        f"{path.name}:{lineno}: top-level '{bullet_m.group(1)} ' bullet outside nested list: {s_strip[:80]}"
                    )
                list_depth = depth
            elif s_strip == "" or s_strip.startswith("=") or s_strip.startswith("["):
                list_depth = 0

            # Stray LaTeX fragments: llX@{}, ((app:...)), \[ inside sidebars (outside latexmath/code)
            prose_only = _strip_inline_code_and_math(line)
            if STRAY_LATEX_RE.search(line):
                errors.append(f"{path.name}:{lineno}: stray LaTeX fragment: {s_strip[:80]}")
            if in_sidebar and (r"\[" in prose_only or r"\]" in prose_only):
                errors.append(f"{path.name}:{lineno}: raw '\\[' or '\\]' display math inside sidebar: {s_strip[:80]}")

            # Raw '^T' outside stem/latexmath/inline code
            if re.search(r"\^T\b", prose_only):
                errors.append(f"{path.name}:{lineno}: raw '^T' outside stem/code: {s_strip[:80]}")

            for m in re.finditer(r"\\eqref\{([^}]+)\}", line):
                all_eqrefs.append((path.name, lineno, m.group(1)))
            if re.search(r"\beq:[a-zA-Z0-9_]+\b", line) and "\\eqref" not in line:
                errors.append(f"{path.name}:{lineno}: raw equation ID leaked in prose: {s_strip[:80]}")
            if RAW_LATEX_PROSE_RE.search(line):
                errors.append(f"{path.name}:{lineno}: raw LaTeX/legacy markup in prose: {s_strip[:80]}")
            for m in re.finditer(r"latexmath:\[([^\]]*)\]", line):
                if "**" in m.group(1):
                    errors.append(f"{path.name}:{lineno}: broken '**' inside latexmath:[...]: {m.group(0)[:80]}")
            if VAGUE_CITE_RE.search(line):
                errors.append(f"{path.name}:{lineno}: vague citation found: {VAGUE_CITE_RE.search(line).group(0)}")
            if "See references.bib" in line:
                errors.append(f"{path.name}:{lineno}: placeholder 'See references.bib' still present")

            stripped = re.sub(r"^\*+\s+", "", line).strip()
            if stripped and ORPHAN_START_RE.match(stripped):
                errors.append(f"{path.name}:{lineno}: orphan reference at start of sentence: {stripped[:80]}")

        if in_sidebar:
            errors.append(f"{path.name}: unclosed sidebar block ('****')")
        if in_table:
            errors.append(f"{path.name}: unclosed table block ('|===')")

    for fname, lineno, eq_id in all_eqrefs:
        if eq_id not in all_labels:
            errors.append(f"{fname}:{lineno}: unresolved \\eqref{{{eq_id}}} (no matching \\label)")

    return errors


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
    if "(???)" in prose:
        errors.append(f"Found {prose.count('(???)')} unresolved '(???)' reference(s) in HTML")

    toc_m = re.search(r'<div id="toc".*?</div>\s*</div>', html, flags=re.S)
    if toc_m:
        raw_toc = re.findall(r"\\[a-zA-Z]+", toc_m.group(0))
        if raw_toc:
            errors.append(f"Found raw LaTeX command(s) in TOC: {raw_toc[:5]}")

    for img_m in re.finditer(r"<img\s+[^>]*>", html):
        tag = img_m.group(0)
        if re.search(r'height="[^0-9"]', tag):
            errors.append(f"Malformed height attribute: {tag[:100]}")

    # Dead internal #anchor link detection
    defined_ids = set(re.findall(r'\bid="([^"]+)"', html))
    # Exclude script/style blocks when scanning href="#..."
    body_html = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", html, flags=re.S)
    dead_anchors: list[str] = []
    for m in re.finditer(r'href="#([^"]+)"', body_html):
        anchor = m.group(1)
        if anchor not in defined_ids and anchor not in dead_anchors:
            dead_anchors.append(anchor)
    if dead_anchors:
        errors.append(f"Found {len(dead_anchors)} dead #anchor link(s) in {html_path.name}: {dead_anchors[:10]}")

    return errors


def lint_pdf(pdf_path: Path) -> list[str]:
    if not pdf_path.exists():
        return [f"PDF file not found: {pdf_path}"]
    pdftotext = shutil.which("pdftotext")
    if not pdftotext:
        return []
    proc = subprocess.run([pdftotext, str(pdf_path), "-"], capture_output=True, text=True, check=False)
    text = proc.stdout
    errors: list[str] = []
    if "(???)" in text or "???" in text:
        errors.append(f"Found unresolved '???' in rendered PDF ({text.count('???')} occurrence(s))")
    for token in ("\\texttt", "\\chapter", "\\markboth", "\\setlength", "See references.bib"):
        if token in text:
            errors.append(f"Found leaked token '{token}' in rendered PDF")
    if re.search(r"\beq:[a-zA-Z0-9_]+\b", text):
        errors.append("Found raw 'eq:...' identifier in rendered PDF")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--lint-html", type=Path, default=None)
    parser.add_argument("--lint-pdf", type=Path, default=None)
    args = parser.parse_args()

    ms_errs = lint_manuscript()
    if ms_errs:
        for e in ms_errs:
            print(f"[MANUSCRIPT LINT ERROR] {e}")
        return 1
    print(
        "Manuscript publication lint PASSED "
        "(0 NUL, 0 unresolved eqref, 0 raw/stray LaTeX, 0 top-level '***', 0 broken tables, 0 orphan refs)."
    )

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

    if args.lint_pdf is not None:
        errs = lint_pdf(args.lint_pdf)
        if errs:
            for e in errs:
                print(f"[PDF LINT ERROR] {e}")
            return 1
        print(f"PDF lint PASSED ({args.lint_pdf}).")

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
