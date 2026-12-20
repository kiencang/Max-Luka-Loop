"""Page-sized PDF export: the temporary print copy, and a real headless Edge/Chrome print when one is installed."""

from __future__ import annotations

import base64
import hashlib
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "tools" / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import pdf_export as pdfx  # noqa: E402

try:
    import pymupdf
except ImportError:  # pragma: no cover - PyMuPDF is in tools/src/requirements-build.txt
    pymupdf = None

_CSP = (
    '<meta http-equiv="Content-Security-Policy" data-luka-csp="1" content="default-src \'none\'; img-src data:; '
    "style-src 'unsafe-inline'; script-src 'none'; connect-src 'none'; base-uri 'none';\">"
)


def _doc(head: str = "", body: str = "", style: str = "") -> str:
    return (
        f"<!DOCTYPE html><html lang='vi'><head><meta charset='UTF-8'>{head}<title>T</title>"
        f"<style>{style}</style></head><body>{body}</body></html>"
    )


class TestPageFitCopy(unittest.TestCase):
    def test_counts_only_pdf_page_sections(self) -> None:
        html = _doc(
            body="<section class='pdf-page'></section><section class=\"x pdf-page page-wide\"></section>"
            "<section class='pdf-pages'></section><div class='pdf-page'></div><section></section>"
        )
        self.assertEqual(pdfx.count_layout_pages(html), 2)
        self.assertEqual(pdfx.count_layout_pages(_doc(body="<main><p>Reader</p></main>")), 0)

    def test_media_queries_are_evaluated_as_a_wide_screen(self) -> None:
        css = (
            "@media print { a { color: red } }\n"
            "@media screen { b { color: red } }\n"
            "@media screen and (max-width: 760px) { c { color: red } }\n"
            "@media (min-width: 900px) { d { color: red } }\n"
            "@media only screen and (max-device-width: 480px) { e { color: red } }\n"
            "@media print, screen { f { color: red } }\n"
        )
        out = pdfx.build_page_fit_html(_doc(style=css, body="<section class='pdf-page'></section>"))
        style = out[out.index("<style>") : out.index("</style>")]
        self.assertNotIn("print", style.replace("print-color-adjust", ""))
        self.assertNotIn("screen", style)
        self.assertEqual(style.count("@media not all {"), 3)
        self.assertEqual(style.count("@media all {"), 3)
        self.assertIn("@media not all { a", style)
        self.assertIn("@media all { b", style)
        self.assertIn("@media not all { c", style)

    def test_csp_allows_only_the_measuring_script_by_hash(self) -> None:
        out = pdfx.build_page_fit_html(_doc(head=_CSP, body="<section class='pdf-page'></section>"))
        digest = base64.b64encode(hashlib.sha256(pdfx._FIT_SCRIPT.encode("utf-8")).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{digest}' ;", out)
        self.assertNotIn("script-src 'none'", out)
        for kept in ("default-src 'none'", "img-src data:", "connect-src 'none'", "base-uri 'none'"):
            self.assertIn(kept, out)
        self.assertIn(f"<script>{pdfx._FIT_SCRIPT}</script>\n</body>", out)
        self.assertNotIn("<base", out, "a CSP document embeds its images and forbids <base>")

    def test_existing_script_sources_are_kept(self) -> None:
        csp = _CSP.replace("script-src 'none'", "script-src 'sha256-abc=' https://cdn.jsdelivr.net")
        out = pdfx.build_page_fit_html(_doc(head=csp, body="<section class='pdf-page'></section>"))
        self.assertRegex(out, r"script-src 'sha256-abc=' https://cdn\.jsdelivr\.net 'sha256-[A-Za-z0-9+/=]+' ;")

    def test_base_href_keeps_relative_links_without_csp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "a b&c"
            out = pdfx.build_page_fit_html(_doc(body="<section class='pdf-page'></section>"), folder)
        href = folder.as_uri().replace("&", "&amp;") + "/"
        self.assertIn(f'<head><base href="{href}">', out.replace("\n", ""))
        self.assertEqual(out.count("<base"), 1)
        existing = pdfx.build_page_fit_html(_doc(head="<base href='x/'>"), Path(tempfile.gettempdir()))
        self.assertEqual(existing.count("<base"), 1, "an author <base> is left alone")

    def test_quoted_gt_in_head_style_meta_and_section_attributes(self) -> None:
        csp = (
            '<meta data-note="m>1" http-equiv="Content-Security-Policy" data-max-luka-csp="1" '
            "content=\"default-src 'none'; script-src 'none';\">"
        )
        html = (
            '<!DOCTYPE html><html><head data-note="h>1">'
            f'{csp}<style data-note="s>1">@media print {{ .x {{ color: red; }} }}</style></head>'
            '<body><section data-note="p>1" class="pdf-page"><p>ok</p></section></body></html>'
        )
        self.assertEqual(pdfx.count_layout_pages(html), 1)
        out = pdfx.build_page_fit_html(html)
        self.assertIn("@media not all { .x { color: red; } }", out)
        self.assertNotIn("script-src 'none'", out)
        self.assertIn('<style data-note="s>1">', out)


def _browser() -> str | None:
    return pdfx.find_headless_browser() if sys.platform == "win32" else None


@unittest.skipIf(pymupdf is None, "PyMuPDF not installed")
@unittest.skipIf(_browser() is None, "Microsoft Edge/Chrome not installed")
class TestPageFitRealBrowser(unittest.TestCase):
    """Mixed page widths, a phone media query, a CSP and a print block, printed by the real browser."""

    _CSS = (
        ":root { --page-width: 780px; --page-min-height: 800px; }\n"
        "body { margin: 0; background: #eef2f6; }\n"
        ".pdf-page { width: var(--page-width); margin: 24px auto; padding: 40px; box-sizing: border-box;"
        " background: #fff; box-shadow: 0 2px 8px rgba(0,0,0,.2); border-radius: 6px; }\n"
        ".pdf-page.page-landscape { --page-width: 1300px; --page-min-height: 600px; }\n"
        "@media screen { .pdf-page { min-height: var(--page-min-height); } }\n"
        "@media screen and (max-width: 760px) { .pdf-page { width: auto; } }\n"
        "@media print { .pdf-page { width: auto; margin: 0; } .tall { height: 50px !important; } }\n"
        ".tall { height: 1500px; background: #cfe; }\n"
    )

    def test_each_html_page_becomes_one_pdf_page_of_its_size(self) -> None:
        body = (
            "<section id='pdf-page-1' class='pdf-page'><h1>Trang dọc ít chữ</h1></section>"
            "<section id='pdf-page-2' class='pdf-page'><div class='tall'>Khối cao</div></section>"
            "<section id='pdf-page-3' class='pdf-page page-landscape'><p>Trang ngang</p></section>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            prev = os.getcwd()
            os.chdir(tmp)
            try:
                src = Path("doc_vi.html")
                src.write_text(_doc(head=_CSP, style=self._CSS, body=body), encoding="utf-8")
                before = src.read_bytes()
                buf = StringIO()
                with redirect_stdout(buf):
                    pdf = pdfx.html_to_pdf(src, timeout_seconds=120, _qa_verified=True)
                self.assertIsNotNone(pdf)
                assert pdf is not None
                self.assertEqual(src.read_bytes(), before, "the delivered HTML is never changed")
                with pymupdf.open(pdf) as doc:
                    sizes = [(round(p.rect.width / 0.75), round(p.rect.height / 0.75)) for p in doc]
            finally:
                os.chdir(prev)
        slack = pdfx.FIT_PAGE_SLACK_PX
        self.assertIn("PDF pages sized to the HTML pages: 3 page(s)", buf.getvalue())
        self.assertEqual(
            sizes,
            [(780, 800 + slack), (780, 1500 + 80 + slack), (1300, 600 + slack)],
            "screen sizes: min-height floor, the tall block and the landscape width, not A4",
        )


if __name__ == "__main__":
    unittest.main()
