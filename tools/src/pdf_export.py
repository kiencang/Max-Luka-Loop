"""Headless Edge/Chrome PDF export of QA-verified HTML with an isolated profile and host allowlist."""

from __future__ import annotations

import base64
import hashlib
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from html_qa import run_html_qa_check
from output_paths import (
    clean_dir_after_outputs,
    find_next_available_index,
    get_indexed_file_path,
    prepare_sanitized_output_path,
)
from path_guards import (
    assert_local_no_unc_path,
    assert_safe_output_path,
    is_reparse_point,
    validate_clean_dir,
)
from reader_shell import extract_trusted_shell_scripts

MAX_INPUT_HTML_BYTES = 256 * 1024 * 1024  # 256 MB sanity ceiling for raw input HTML
_HEADLESS_ALLOWED_HOSTS_RULE = (
    "MAP * ~NOTFOUND, "
    "EXCLUDE cdn.jsdelivr.net, "
    "EXCLUDE cdnjs.cloudflare.com, "
    "EXCLUDE fonts.googleapis.com, "
    "EXCLUDE fonts.gstatic.com"
)
# Windows app-compatibility layer variable. When the parent process carries it (seen as
# `__COMPAT_LAYER=DetectorsAppHealth` under some desktop apps, and passed on by PowerShell 7 but not by Windows
# PowerShell 5.1), Edge relaunches itself and the launched process exits 0 before the PDF is written, so the export
# was reported as failed. It is not a security control; only the copy of the environment given to the browser drops it.
_BROWSER_ENV_DROP = frozenset({"__COMPAT_LAYER"})


def _browser_env() -> dict[str, str]:
    """Environment for the headless browser: the current one minus variables that make it relaunch itself."""
    return {k: v for k, v in os.environ.items() if k.upper() not in _BROWSER_ENV_DROP}


# Virtual-time budget (ms) for headless print: network fetches do not consume it, but MathJax typesetting does.
# Once the page is idle the virtual clock jumps to the end of the budget, so a fast page does not wait it out.
HEADLESS_VIRTUAL_TIME_BUDGET_MS = 30000

# Page-sized PDF for layout HTML: every <section class="pdf-page"> becomes one PDF page of exactly its on-screen
# size (screen look, no A4). The browser prints a temporary copy that measures each page after load, web fonts and
# MathJax, then writes one named @page per section; the delivered HTML is never changed.
FIT_WINDOW_SIZE = "1600,1200"  # wider than any layout page (.page-landscape is 1300px)
FIT_PAGE_SLACK_PX = 4  # sub-pixel rounding headroom: an unbreakable block that fits on screen must fit the page
_TAG_ATTRS = r"""(?:[^>"']++|"[^"]*"|'[^']*')*+"""
_TAG_ATTRS_LAZY = r"""(?:[^>"']|"[^"]*"|'[^']*')*?"""
_LAYOUT_PAGE_RX = re.compile(rf"""(?is)<section\b{_TAG_ATTRS_LAZY}\bclass\s*=\s*["'][^"']*\bpdf-page\b""")
_STYLE_BLOCK_RX = re.compile(rf"(?is)(<style\b{_TAG_ATTRS}>)(.*?)(</style\s*>)")
_MEDIA_PRELUDE_RX = re.compile(r"(?i)@media\b([^{;]*)\{")
_CSP_META_RX = re.compile(rf"""(?is)<meta\b{_TAG_ATTRS_LAZY}\bhttp-equiv\s*=\s*["']?Content-Security-Policy["']?{_TAG_ATTRS}>""")
_CSP_SCRIPT_SRC_RX = re.compile(r"(?i)(script-src\s+)([^;\"]*)")
_BASE_TAG_RX = re.compile(r"(?i)<base\b")
_HEAD_OPEN_RX = re.compile(rf"(?i)<head\b{_TAG_ATTRS}>")
_FIT_STYLE = (
    "html, body { margin: 0 !important; padding: 0 !important; }\n"
    ".pdf-page { margin: 0 !important; border: none; border-radius: 0 !important; box-shadow: none !important; }\n"
    "* { -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }\n"
)
_FIT_SCRIPT = (
    "(function () {\n"
    "  function fit() {\n"
    "    var css = \"\";\n"
    "    document.querySelectorAll(\"section.pdf-page\").forEach(function (s, i) {\n"
    "      var r = s.getBoundingClientRect(), name = \"luka-fit-\" + (i + 1);\n"
    "      css += \"@page \" + name + \" { size: \" + Math.ceil(r.width) + \"px \" + "
    f"(Math.ceil(r.height) + {FIT_PAGE_SLACK_PX}) + \"px; margin: 0; }}\\n\";\n"
    "      s.style.setProperty(\"page\", name);\n"
    "      s.style.setProperty(\"break-after\", \"page\");\n"
    "    });\n"
    "    var st = document.getElementById(\"luka-fit-pages\") || document.createElement(\"style\");\n"
    "    st.id = \"luka-fit-pages\";\n"
    "    st.textContent = css;\n"
    "    document.head.appendChild(st);\n"
    "  }\n"
    "  function fonts() { return document.fonts ? document.fonts.ready : null; }\n"
    "  function refit() { return Promise.resolve(fonts()).then(fit, fit); }\n"
    "  function later(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }\n"
    "  window.addEventListener(\"load\", function () {\n"
    "    var mj = window.MathJax && window.MathJax.startup && window.MathJax.startup.promise;\n"
    "    Promise.resolve(mj).then(refit, refit)\n"
    "      .then(function () { return later(1000); }).then(refit)\n"
    "      .then(function () { return later(3000); }).then(refit);\n"
    "  });\n"
    "})();\n"
)
# Chromium prints pages with no usable @page size at its default paper: US Letter, or A4 on some locales (pt).
_DEFAULT_PAPERS_PT = ((612.0, 792.0), (595.28, 841.89))


def count_layout_pages(html_text: str) -> int:
    """Number of layout page frames (<section class="pdf-page">) in the HTML."""
    return len(_LAYOUT_PAGE_RX.findall(html_text))


def _desktop_screen_media(m: re.Match[str]) -> str:
    """Evaluate one @media prelude as a wide desktop screen, identically in the measuring window and in print.

    Print media queries see the browser's default paper (~739px wide), not the named page sizes, so a phone rule
    such as `@media screen and (max-width: 760px)` would fire while printing but not while measuring.
    """
    q = m.group(1).lower()
    if ("print" in q and "screen" not in q) or "max-width" in q or "max-device-width" in q:
        return "@media not all {"
    return "@media all {"


def _allow_fit_script(csp_meta: str) -> str:
    """Add the hash of the measuring script to script-src (dropping 'none'); every other directive is kept."""
    digest = base64.b64encode(hashlib.sha256(_FIT_SCRIPT.encode("utf-8")).digest()).decode("ascii")
    token = f"'sha256-{digest}'"

    def repl(m: re.Match[str]) -> str:
        tokens = [t for t in m.group(2).split() if t.lower() != "'none'"]
        return m.group(1) + " ".join([*tokens, token]) + " "

    return _CSP_SCRIPT_SRC_RX.sub(repl, csp_meta, count=1)


def build_page_fit_html(html_text: str, base_dir: Path | None = None) -> str:
    """Temporary print copy of layout HTML: screen styles for print plus the page-measuring script.

    The copy lives in a temporary folder; without a CSP (packaged HTML embeds every image), a <base> pointing at
    `base_dir` keeps relative image and stylesheet links working.
    """

    def restyle(m: re.Match[str]) -> str:
        return m.group(1) + _MEDIA_PRELUDE_RX.sub(_desktop_screen_media, m.group(2)) + m.group(3)

    out = _STYLE_BLOCK_RX.sub(restyle, html_text)
    out, csp_count = _CSP_META_RX.subn(lambda m: _allow_fit_script(m.group(0)), out)
    if base_dir is not None and csp_count == 0 and not _BASE_TAG_RX.search(out):
        base_tag = f'<base href="{html.escape(base_dir.as_uri().rstrip("/") + "/", quote=True)}">'
        out, n = _HEAD_OPEN_RX.subn(lambda m: f"{m.group(0)}\n{base_tag}", out, count=1)
        if n == 0:
            out = base_tag + "\n" + out
    inject = f'<style id="luka-fit-pdf">\n{_FIT_STYLE}</style>\n<script>{_FIT_SCRIPT}</script>\n'
    idx = out.lower().rfind("</body>")
    return out[:idx] + inject + out[idx:] if idx >= 0 else out + inject


def _page_fit_result(pdf_path: Path, expected_pages: int) -> tuple[str, int]:
    """('ok' | 'mismatch' | 'not-applied' | 'unknown', page count) of a page-sized export."""
    try:
        import pymupdf
    except ImportError:
        return "unknown", 0
    try:
        with pymupdf.open(pdf_path) as doc:
            sizes = [(page.rect.width, page.rect.height) for page in doc]
    except Exception:  # noqa: BLE001 - an unreadable PDF is reported by the caller as "cannot verify"
        return "unknown", 0
    if not sizes:
        return "unknown", 0
    if all(any(abs(w - pw) < 0.5 and abs(h - ph) < 0.5 for pw, ph in _DEFAULT_PAPERS_PT) for w, h in sizes):
        return "not-applied", len(sizes)
    return ("ok" if len(sizes) == expected_pages else "mismatch"), len(sizes)


def _discard_partial_pdf(pdf_path: Path) -> None:
    """Best-effort removal of an empty/partial PDF left behind by a failed headless export."""
    for attempt in range(3):
        try:
            if not os.path.lexists(pdf_path) or is_reparse_point(pdf_path) or not os.path.isfile(pdf_path):
                return
            os.remove(pdf_path)
            print(f"Removed incomplete PDF -> {pdf_path}")
            return
        except OSError:
            if attempt < 2:
                time.sleep(0.4)
    print(f"WARNING: Could not remove incomplete PDF (file locked?): {pdf_path}", file=sys.stderr)


def find_headless_browser() -> str | None:
    """Locate Microsoft Edge (preferred) or Google Chrome executable on Windows."""
    roots_and_subpaths = [
        (os.environ.get("ProgramFiles(x86)", ""), os.path.join("Microsoft", "Edge", "Application", "msedge.exe")),
        (os.environ.get("ProgramFiles", ""), os.path.join("Microsoft", "Edge", "Application", "msedge.exe")),
        (os.environ.get("LocalAppData", ""), os.path.join("Microsoft", "Edge", "Application", "msedge.exe")),
        (os.environ.get("ProgramFiles", ""), os.path.join("Google", "Chrome", "Application", "chrome.exe")),
        (os.environ.get("ProgramFiles(x86)", ""), os.path.join("Google", "Chrome", "Application", "chrome.exe")),
        (os.environ.get("LocalAppData", ""), os.path.join("Google", "Chrome", "Application", "chrome.exe")),
    ]
    for base, sub in roots_and_subpaths:
        if not base or not base.strip():
            continue
        candidate = os.path.join(base, sub)
        if os.path.isfile(candidate):
            return candidate
    return None


def _print_with_browser(
    browser: str,
    uri: str,
    dest_pdf: Path,
    tmp_profile: Path,
    timeout_seconds: int,
    *,
    page_fit: bool = False,
) -> None:
    """Run one hardened headless print of `uri` into `dest_pdf`; raise TimeoutError/RuntimeError on failure."""
    err_log = tmp_profile / "edge_err.log"
    out_log = tmp_profile / "edge_out.log"
    cmd = [
        browser,
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        "--log-level=3",
        "--disable-extensions",
        "--disable-sync",
        "--no-first-run",
        "--disable-default-apps",
        "--disable-background-networking",
        "--disable-component-update",
        "--disable-translate",
        f"--host-resolver-rules={_HEADLESS_ALLOWED_HOSTS_RULE}",
        "--run-all-compositor-stages-before-draw",
        f"--virtual-time-budget={HEADLESS_VIRTUAL_TIME_BUDGET_MS}",
        *([f"--window-size={FIT_WINDOW_SIZE}"] if page_fit else []),
        f"--user-data-dir={tmp_profile}",
        f"--print-to-pdf={dest_pdf}",
        uri,
    ]
    with open(out_log, "wb") as fout, open(err_log, "wb") as ferr:
        proc = subprocess.Popen(cmd, stdout=fout, stderr=ferr, env=_browser_env())
        try:
            proc.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired as exc:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            try:
                proc.kill()
                proc.wait(timeout=5)
            except OSError:
                pass
            _discard_partial_pdf(dest_pdf)
            raise TimeoutError(
                f"Headless browser timed out after {timeout_seconds} s while exporting PDF: {dest_pdf}"
            ) from exc

    if not dest_pdf.is_file() or dest_pdf.stat().st_size == 0:
        err_detail = ""
        for lf in (err_log, out_log):
            if lf.is_file():
                raw_log = lf.read_text(encoding="utf-8", errors="replace").strip()
                if raw_log:
                    err_detail = ("..." + raw_log[-600:]) if len(raw_log) > 600 else raw_log
                    break
        msg = f"Headless browser failed to export PDF (exit={proc.returncode}): {dest_pdf}"
        if err_detail:
            msg += f" | Browser log: {err_detail}"
        _discard_partial_pdf(dest_pdf)
        raise RuntimeError(msg)


def html_to_pdf(
    html_path: str | Path,
    out_pdf_path: str | Path = "",
    clean_dir: str = "",
    timeout_seconds: int = 60,
    *,
    _qa_verified: bool = False,
    shell_path: Path | None = None,
) -> Path | None:
    """Convert HTML to printable PDF via hardened headless Edge/Chrome after security Auto-QA."""
    if timeout_seconds < 5 or timeout_seconds > 600:
        raise ValueError(f"PdfTimeoutSeconds out of range (5..600): {timeout_seconds}")
    assert_local_no_unc_path(html_path, "-HtmlPath")
    assert_local_no_unc_path(out_pdf_path, "-OutPdfPath")
    assert_local_no_unc_path(clean_dir, "-CleanDir")

    raw_html = str(html_path or "").strip()
    if raw_html and is_reparse_point(raw_html):
        raise ValueError(f"Refusing -HtmlPath that is a symlink/junction (ReparsePoint): {html_path}")
    if not raw_html or not os.path.isfile(raw_html):
        raise FileNotFoundError(f"HTML file not found: {html_path}")
    abs_html = Path(os.path.abspath(raw_html))
    assert_local_no_unc_path(abs_html, "-HtmlPath")
    html_sz = abs_html.stat().st_size
    if html_sz > MAX_INPUT_HTML_BYTES:
        raise ValueError(f"Refusing oversized HTML input ({html_sz:,} bytes > {MAX_INPUT_HTML_BYTES:,} byte limit): {abs_html}")

    if not _qa_verified:
        html_text = abs_html.read_text(encoding="utf-8-sig")
        trusted_scripts = extract_trusted_shell_scripts(shell_path=shell_path)
        run_html_qa_check(
            html_text,
            skip_table_wrapper_check=True,
            allowed_inline_scripts=trusted_scripts,
            shell_path=shell_path,
        )

    raw_pdf = str(out_pdf_path or "").strip()
    dest_pdf = prepare_sanitized_output_path(
        raw_pdf if raw_pdf else str(abs_html.with_suffix(".pdf")),
        label="-OutPdfPath",
        expected_ext=".pdf",
    )

    pdf_idx = find_next_available_index([dest_pdf])
    if pdf_idx > 1:
        dest_pdf = assert_safe_output_path(get_indexed_file_path(dest_pdf, pdf_idx), label="-OutPdfPath", is_directory=False)
        assert dest_pdf is not None
        print(f"Output collision avoided; auto-numbered -> {dest_pdf}")

    has_clean_dir = bool(clean_dir and clean_dir.strip())
    if has_clean_dir:
        validate_clean_dir(clean_dir, protected_paths=[dest_pdf])

    dest_pdf.parent.mkdir(parents=True, exist_ok=True)

    browser = find_headless_browser()
    if not browser:
        # stdout, not stderr: this line replaces "Exported PDF" and agents must see it in order (see SKILL.md Step 4).
        print(f"WARNING: Microsoft Edge/Chrome not found; skipped automatic PDF export for {abs_html}")
        return None

    tmp_profile = Path(tempfile.gettempdir()) / f"edge_pdf_{uuid.uuid4().hex}"
    tmp_profile.mkdir(parents=True, exist_ok=True)
    try:
        html_text = abs_html.read_text(encoding="utf-8-sig")
        layout_pages = count_layout_pages(html_text)
        if layout_pages:
            fit_html = tmp_profile / "page_fit.html"
            fit_html.write_text(build_page_fit_html(html_text, abs_html.parent), encoding="utf-8", newline="\n")
            try:
                _print_with_browser(browser, fit_html.as_uri(), dest_pdf, tmp_profile, timeout_seconds, page_fit=True)
                status, pages = _page_fit_result(dest_pdf, layout_pages)
            except RuntimeError as exc:  # a timeout is not retried: the A4 print would most likely hang as well
                print(f"WARNING: page-sized PDF export failed ({' '.join(str(exc).split())[:300]})")
                status, pages = "not-applied", 0
            if status == "not-applied":
                print("WARNING: page-sized PDF layout did not apply; exporting a standard A4 PDF instead")
                _print_with_browser(browser, abs_html.as_uri(), dest_pdf, tmp_profile, timeout_seconds)
            elif status == "ok":
                print(f"PDF pages sized to the HTML pages: {pages} page(s)")
            elif status == "mismatch":
                print(
                    f"PDF pages sized to the HTML pages: {pages} PDF page(s) for {layout_pages} HTML page(s) "
                    "(a page that did not fit continues on the next PDF page)"
                )
        else:
            _print_with_browser(browser, abs_html.as_uri(), dest_pdf, tmp_profile, timeout_seconds)

        pdf_sz = dest_pdf.stat().st_size
        print(f"Exported PDF -> {dest_pdf} ({pdf_sz:,} bytes)")
        if has_clean_dir:
            clean_dir_after_outputs(clean_dir, protected_paths=[dest_pdf])
        return dest_pdf
    finally:
        time.sleep(0.2)
        shutil.rmtree(tmp_profile, ignore_errors=True)
