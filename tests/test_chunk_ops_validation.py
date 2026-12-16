"""Error paths of long-document mode (`chunk_ops.py`): bad manifest/plan.json, broken page markers,
CSS sample selection edge cases, theme_head.html rules, chunk HTML integrity and workspace guards.

Subagents write the chunk Markdown/HTML these checks read, so each rule must fail loudly with a clear
message instead of letting a malformed chunk reach `work\\draft.html`. Standard library only.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "tools" / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import chunk_ops  # noqa: E402

PROSE = " ".join(f"chữ{i}" for i in range(1, 95))  # 94 words: above every word-count threshold


def _write_manifest(root: Path, total_pages: int, **extra: object) -> Path:
    path = root / "work" / "assets" / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, object] = {"pdf": "input/book.pdf", "dpi": 180, "total_pages": total_pages, "figures": []}
    data.update(extra)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8", newline="\n")
    return path


def _plan(root: Path, total_pages: int = 20, max_pages: int = 10) -> tuple[Path, dict]:
    manifest = _write_manifest(root, total_pages)
    with contextlib.redirect_stdout(io.StringIO()):
        plan = chunk_ops.plan_chunks(manifest, out_dir=root / "work" / "chunks", max_pages=max_pages, repo_root=root)
    return root / "work" / "chunks" / "plan.json", plan


def _md(pages: range | list[int], body: str = PROSE) -> str:
    return "\n".join(f"<!-- p:{p} -->\n{body}\n<!-- /p:{p} -->" for p in pages)


def _sections(pages: range | list[int], body: str = PROSE) -> str:
    return "\n".join(f'<section id="pdf-page-{p}" class="pdf-page"><p>{body}</p></section>' for p in pages)


def _theme_head() -> str:
    return (
        '<!DOCTYPE html>\n<html lang="vi">\n<head>\n  <meta charset="utf-8">\n  <title>T</title>\n'
        "  <style>html { font-size: 18px; }</style>\n</head>\n"
    )


def _make_junction(link: Path, target: Path) -> bool:
    if sys.platform != "win32":
        return False
    res = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, text=True, check=False)
    return res.returncode == 0


class TestManifestValidation(unittest.TestCase):
    def test_invalid_json_and_non_object_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = _write_manifest(root, 10)
            manifest.write_text("{not json", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid JSON in -ManifestPath"):
                chunk_ops.plan_chunks(manifest, repo_root=root)
            manifest.write_text("[1, 2, 3]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must contain a JSON object"):
                chunk_ops.plan_chunks(manifest, repo_root=root)

    def test_list_fields_must_be_json_lists(self) -> None:
        cases = {
            "figures": {"page": 1},
            "scanned_pages": "5",
            "manual_crop_pages": 3,
        }
        for field, bad in cases.items():
            with self.subTest(field=field), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                manifest = _write_manifest(root, 10, **{field: bad})
                with self.assertRaisesRegex(ValueError, f"'{field}' must be a JSON list"):
                    chunk_ops.plan_chunks(manifest, repo_root=root)

    def test_empty_missing_directory_and_oversized_manifest_paths(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = _write_manifest(root, 10)
            with self.assertRaisesRegex(ValueError, "-ManifestPath cannot be empty"):
                chunk_ops.plan_chunks("   ", repo_root=root)
            with self.assertRaisesRegex(FileNotFoundError, "File not found for -ManifestPath"):
                chunk_ops.plan_chunks("work/assets/missing.json", repo_root=root)
            with self.assertRaisesRegex(FileNotFoundError, "not found or is directory"):
                chunk_ops.plan_chunks("work/assets", repo_root=root)
            with mock.patch.object(chunk_ops, "MAX_CHUNK_JSON_BYTES", 16):
                with self.assertRaisesRegex(ValueError, "Refusing oversized file for -ManifestPath"):
                    chunk_ops.plan_chunks(manifest, repo_root=root)

    def test_manual_crop_pages_are_split_per_chunk_and_reported(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = _write_manifest(root, 20, manual_crop_pages=[3, 15, 99, "x"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                plan = chunk_ops.plan_chunks(manifest, out_dir=root / "work" / "chunks", max_pages=10, repo_root=root)
            self.assertEqual([c["manual_crop_pages"] for c in plan["chunks"]], [[3], [15]])
            chunk2 = json.loads((root / "work" / "chunks" / "chunk_02_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(chunk2["manual_crop_pages"], [15])
            self.assertIn("manual_crop=[3]", buf.getvalue())
            self.assertIn("manual_crop=[15]", buf.getvalue())

    def test_draft_html_stays_inside_workspace_when_manifest_is_not_in_assets(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"total_pages": 10, "figures": []}), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                nested = chunk_ops.plan_chunks(manifest, out_dir=root / "work" / "chunks", repo_root=root)
                top = chunk_ops.plan_chunks(manifest, out_dir=root / "chunks", repo_root=root)
            # Next to the chunk folder when that stays inside the workspace...
            self.assertEqual(nested["draft_html"], "work/draft.html")
            # ...otherwise inside the chunk folder itself, never at or above the workspace root.
            self.assertEqual(top["draft_html"], "chunks/draft.html")


class TestPlanJsonValidation(unittest.TestCase):
    """A subagent or coordinator may rewrite plan.json by hand; every structural slip must be rejected."""

    def _check(self, mutate) -> str:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, plan = _plan(root, total_pages=20, max_pages=10)
            mutate(plan)
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaises(ValueError) as cm:
                chunk_ops.check_md_chunks(plan_path, glossary_path="", repo_root=root)
            return str(cm.exception)

    def test_each_plan_defect_has_its_own_message(self) -> None:
        def set_key(idx: int, key: str, value: object):
            return lambda p: p["chunks"][idx].__setitem__(key, value)

        cases = [
            ("total_pages zero", lambda p: p.__setitem__("total_pages", 0), "invalid total_pages"),
            ("total_pages too big", lambda p: p.__setitem__("total_pages", 301), "invalid total_pages"),
            ("no chunks", lambda p: p.__setitem__("chunks", []), "non-empty 'chunks' list"),
            ("chunk not object", lambda p: p["chunks"].__setitem__(0, "chunk_01"), r"chunks\[0\] must be an object"),
            ("blank id", set_key(1, "id", "  "), r"chunks\[1\] missing valid 'id'"),
            ("duplicate id", set_key(1, "id", "chunk_01"), "duplicate chunk id 'chunk_01'"),
            ("end before start", set_key(0, "end_page", 0), "invalid page range 1-0"),
            ("end past total", set_key(1, "end_page", 21), "invalid page range 11-21"),
            ("gap between chunks", set_key(1, "start_page", 12), "starts at page 12, expected contiguous page 11"),
            ("missing md_file", set_key(0, "md_file", ""), "missing valid 'md_file'"),
            ("missing html_file", set_key(1, "html_file", None), "missing valid 'html_file'"),
            ("pages not covered", set_key(1, "end_page", 19), "chunks end at page 19, expected total_pages=20"),
        ]
        for name, mutate, pattern in cases:
            with self.subTest(name):
                self.assertRegex(self._check(mutate), pattern)


class TestMarkdownPageMarkers(unittest.TestCase):
    def _errors(self, text: str, start: int = 1, end: int = 3) -> list[str]:
        _, errors = chunk_ops._parse_md_pages(text, "chunk_01", start, end)
        return errors

    def test_structural_marker_errors(self) -> None:
        cases = [
            ("stray close", "<!-- /p:1 -->\n" + _md(range(1, 4)), "stray closing tag <!-- /p:1 -->"),
            ("mismatched close", "<!-- p:1 -->\nA\n<!-- /p:2 -->\n" + _md(range(2, 4)), r"mismatched page close <!-- /p:2 --> for open <!-- p:1 -->"),
            ("duplicate block", _md([1, 2, 2, 3]), "duplicate page block <!-- p:2 -->"),
            ("unclosed before next", "<!-- p:1 -->\nA\n" + _md(range(2, 4)), r"unclosed <!-- p:1 --> before <!-- p:2 -->"),
            ("missing final close", _md(range(1, 3)) + "\n<!-- p:3 -->\nA", r"missing closing tag <!-- /p:3 -->"),
            ("page outside chunk", _md([1, 2, 3, 9]), r"unexpected page markers outside 1-3: \[9\]"),
            ("out of order", _md([2, 1, 3]), r"out of order \(got \[2, 1, 3\], expected \[1, 2, 3\]\)"),
        ]
        for name, text, pattern in cases:
            with self.subTest(name):
                errors = self._errors(text)
                self.assertTrue(any(re.search(pattern, e) for e in errors), errors)

    def test_marker_spacing_and_case_are_tolerated(self) -> None:
        text = "<!--P: 1-->\nA\n<!-- /p:1 -->\n<!--  p:2  -->\nB\n<!--/P:2-->\n<!-- p:3 -->\nC\n<!-- /p:3 -->"
        pages, errors = chunk_ops._parse_md_pages(text, "chunk_01", 1, 3)
        self.assertEqual(errors, [])
        self.assertEqual(sorted(pages), [1, 2, 3])

    def test_check_reports_every_chunk_in_one_failure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, plan = _plan(root, total_pages=20, max_pages=10)
            # chunk_01 has an out-of-order pair; chunk_02 was never written.
            (root / plan["chunks"][0]["md_file"]).write_text(_md([2, 1, *range(3, 11)]), encoding="utf-8")
            with self.assertRaises(ValueError) as cm:
                chunk_ops.check_md_chunks(plan_path, glossary_path="", repo_root=root)
            msg = str(cm.exception)
            self.assertIn("Chunk Markdown check FAILED (2 issue(s))", msg)
            self.assertIn("out of order", msg)
            self.assertRegex(msg, r"chunk_02 \(work/chunks/chunk_02\.md\): File not found")


class TestMarkdownCheckExtras(unittest.TestCase):
    def test_latex_inside_code_is_ignored_but_real_latex_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path, plan = _plan(root, total_pages=10, max_pages=10)
            md = root / plan["chunks"][0]["md_file"]
            md.write_text(_md(range(1, 11), "Mã `\\( x \\)` và\n```\n\\[ y \\]\n```"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(chunk_ops.check_md_chunks(plan_path, glossary_path="", repo_root=root)["has_latex"])
            md.write_text(_md(range(1, 11), "Công thức \\( x^2 \\)."), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(chunk_ops.check_md_chunks(plan_path, glossary_path="", repo_root=root)["has_latex"])

    def test_glossary_missing_outside_or_oversized(self) -> None:
        with tempfile.TemporaryDirectory() as outer:
            root = Path(outer) / "ws"
            root.mkdir()
            plan_path, plan = _plan(root, total_pages=10, max_pages=10)
            (root / plan["chunks"][0]["md_file"]).write_text(_md(range(1, 11), "Trang"), encoding="utf-8")

            with contextlib.redirect_stdout(io.StringIO()):
                res = chunk_ops.check_md_chunks(plan_path, glossary_path="work/glossary.md", repo_root=root)
            self.assertEqual(res["glossary_entries"], 0, "a glossary that does not exist yet is not an error")

            outside = Path(outer) / "glossary.md"
            outside.write_text("- a → b\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "-GlossaryPath.*outside workspace"):
                chunk_ops.check_md_chunks(plan_path, glossary_path=str(outside), repo_root=root)

            glossary = root / "work" / "glossary.md"
            glossary.write_text("- term → thuật ngữ\n" * 200, encoding="utf-8")
            with mock.patch.object(chunk_ops, "MAX_CHUNK_TEXT_BYTES", 2000):
                with self.assertRaisesRegex(ValueError, "Refusing oversized -GlossaryPath"):
                    chunk_ops.check_md_chunks(plan_path, glossary_path="work/glossary.md", repo_root=root)


class TestCssSamplePages(unittest.TestCase):
    def test_empty_document_has_no_samples(self) -> None:
        self.assertEqual(chunk_ops._select_css_sample_pages({}, 0), [])

    def test_body_falls_back_to_the_wordiest_page_when_none_reaches_80_words(self) -> None:
        pages = {1: "Bìa", 2: "hai từ", 3: "bốn từ ở đây", 4: ""}
        picked = dict(chunk_ops._select_css_sample_pages(pages, 4, min_samples=2))
        self.assertEqual(picked[3], "body")

    def test_every_page_is_sampled_when_document_is_shorter_than_target(self) -> None:
        pages = {p: PROSE for p in range(1, 7)}
        picked = chunk_ops._select_css_sample_pages(pages, 6)
        self.assertEqual([p for p, _ in picked], [1, 2, 3, 4, 5, 6])

    def test_gap_without_pages_falls_back_to_any_unused_page(self) -> None:
        # Pages 2-4 absent: the widest gap (1..5) has nothing to pick, so the leftover page 6 is used.
        pages = {1: "Bìa", 5: PROSE, 6: PROSE, 7: PROSE}
        picked = dict(chunk_ops._select_css_sample_pages(pages, 7))
        self.assertEqual(picked, {1: "first", 5: "body", 6: "spread", 7: "end"})


class TestThemeHeadRules(unittest.TestCase):
    def test_head_block_is_required(self) -> None:
        for bad in ("<html><body></body></html>", "</head><head>", "<head><title>x</title>"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, r"valid <head>\.\.\.</head> block"):
                chunk_ops._split_theme_head(bad, "theme_head.html")

    def test_only_closing_tags_and_comments_may_follow_head(self) -> None:
        head = _theme_head()
        for ok_tail in ("", "</html>\n", "<!-- ghi chú -->\n</html>", "<body>\n<!-- x -->\n</body></html>"):
            with self.subTest(ok_tail=ok_tail):
                prefix = chunk_ops._split_theme_head(head + ok_tail, "theme_head.html")
                self.assertTrue(prefix.endswith("</style>"))
        with self.assertRaisesRegex(ValueError, "unexpected content after </head>"):
            chunk_ops._split_theme_head(head + "<p>lạc</p>", "theme_head.html")
        with self.assertRaisesRegex(ValueError, "contains body content after </head>"):
            chunk_ops._split_theme_head(head + "<body><p>lạc</p></body>", "theme_head.html")

    def test_crlf_theme_head_is_normalized(self) -> None:
        prefix = chunk_ops._split_theme_head(_theme_head().replace("\n", "\r\n"), "theme_head.html")
        self.assertNotIn("\r", prefix)


class TestChunkHtmlIntegrity(unittest.TestCase):
    def _fixture(self, root: Path) -> tuple[Path, Path, Path]:
        plan_path, plan = _plan(root, total_pages=6, max_pages=10)
        (root / plan["chunks"][0]["md_file"]).write_text(_md(range(1, 7)), encoding="utf-8")
        head = root / "work" / "theme_head.html"
        head.write_text(_theme_head(), encoding="utf-8")
        return head, plan_path, root / plan["chunks"][0]["html_file"]

    def test_each_fragment_defect_is_reported(self) -> None:
        good = [f'<section id="pdf-page-{p}" class="pdf-page"><p>{PROSE}</p></section>' for p in range(1, 7)]
        cases = [
            ("wrapper tags", "<!DOCTYPE html><html><body>" + "".join(good) + "</body></html>", r"wrapper tags: <!DOCTYPE>, body, html"),
            ("unclosed style", "<style>.a{color:red}" + "".join(good), r"unclosed <style> tag"),
            ("nested page", good[0][: -len("</section>")] + good[1] + "</section>" + "".join(good[2:]), r"pdf-page-2 inside pdf-page-1"),
            ("unclosed section", "".join(good[:5]) + good[5][: -len("</section>")], r"unclosed <section> for page\(s\) \[6\]"),
            ("duplicate page", "".join(good) + good[2], r"duplicate pdf-page sections: \[3\]"),
            ("missing page", "".join(good[:3] + good[4:]), r"missing <section id=\"pdf-page-N\"> for page\(s\) \[4\]"),
            ("page outside chunk", "".join(good) + _sections([9]), r"unexpected pdf-page sections outside 1-6: \[9\]"),
            ("out of order", "".join([good[1], good[0], *good[2:]]), r"out of order \(got \[2, 1, 3, 4, 5, 6\]"),
        ]
        for name, html, pattern in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as td:
                head, plan_path, html_file = self._fixture(Path(td))
                html_file.write_text(html, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, pattern):
                    chunk_ops.assemble_html_from_chunks(head, plan_path, repo_root=Path(td))

    def test_missing_html_fragment_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            head, plan_path, _ = self._fixture(Path(td))
            with self.assertRaisesRegex(ValueError, r"chunk_01 \(work/chunks/chunk_01_sections\.html\): File not found"):
                chunk_ops.assemble_html_from_chunks(head, plan_path, repo_root=Path(td))

    def test_script_text_does_not_count_as_page_content(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            head, plan_path, html_file = self._fixture(Path(td))
            frags = _sections(range(1, 7)).replace(
                f'<section id="pdf-page-3" class="pdf-page"><p>{PROSE}</p></section>',
                f'<section id="pdf-page-3" class="pdf-page"><script>var t = "{PROSE}";</script><p>Ba từ thôi</p></section>',
            )
            html_file.write_text(frags, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"pdf-page-3\): severe content drop"):
                chunk_ops.assemble_html_from_chunks(head, plan_path, repo_root=Path(td))

    def test_assembles_without_markdown_and_keeps_svg_style_in_place(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            head, plan_path, html_file = self._fixture(root)
            (root / "work" / "chunks" / "chunk_01.md").unlink()  # drop check is skipped, not an error
            html_file.write_text(
                '<section id="pdf-page-1" class="pdf-page"><svg><style>rect{fill:red}</style></svg></section>\n'
                + _sections(range(2, 7), "Ngắn"),
                encoding="utf-8",
            )
            with contextlib.redirect_stdout(io.StringIO()):
                draft = chunk_ops.assemble_html_from_chunks(head, plan_path, "work/out/custom.html", repo_root=root)
            # samefile, not ==: TEMP may be an 8.3 short path on CI while resolve() expands it.
            self.assertTrue(os.path.samefile(draft, root / "work" / "out" / "custom.html"))
            text = draft.read_text(encoding="utf-8")
            self.assertIn("<svg><style>rect{fill:red}</style></svg>", text.split("<body>", 1)[1])
            self.assertTrue(text.rstrip().endswith("</html>"))


class TestChunkWorkspaceGuards(unittest.TestCase):
    def test_workspace_root_follows_temp_cwd_and_otherwise_repo_root(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            prev = os.getcwd()
            os.chdir(td)
            try:
                self.assertEqual(os.path.normcase(str(chunk_ops._workspace_root(None))), os.path.normcase(os.path.abspath(td)))
                manifest = _write_manifest(Path(td), 10)
                with contextlib.redirect_stdout(io.StringIO()):
                    plan = chunk_ops.plan_chunks(os.path.relpath(manifest, td))
                self.assertEqual(plan["manifest"], "work/assets/manifest.json")
                with mock.patch.object(chunk_ops, "_is_within_system_temp", return_value=False):
                    self.assertEqual(
                        os.path.normcase(str(chunk_ops._workspace_root(None))),
                        os.path.normcase(os.path.abspath(chunk_ops.get_repo_root())),
                    )
            finally:
                os.chdir(prev)

    def test_unc_and_ads_paths_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for bad in (r"\\server\share\manifest.json", "work/assets/manifest.json:hidden"):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    chunk_ops.plan_chunks(bad, repo_root=root)

    def test_junctions_in_workspace_paths_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            outer = Path(td)
            real = outer / "real_ws"
            plan_path, plan = _plan(real, total_pages=10, max_pages=10)
            (real / plan["chunks"][0]["md_file"]).write_text(_md(range(1, 11)), encoding="utf-8")

            ws_link = outer / "ws_link"
            if not _make_junction(ws_link, real):
                self.skipTest("Windows junctions (mklink /J) unavailable")
            with self.assertRaisesRegex(ValueError, "symlink/junction\\) at workspace root"):
                chunk_ops.check_md_chunks(ws_link / "work" / "chunks" / "plan.json", glossary_path="", repo_root=ws_link)

            # A junction inside the workspace pointing at another chunk folder must not be followed.
            os.rename(real / "work" / "chunks", real / "work" / "chunks_real")
            if not _make_junction(real / "work" / "chunks", real / "work" / "chunks_real"):
                self.skipTest("Windows junctions (mklink /J) unavailable")
            with self.assertRaisesRegex(ValueError, "Blocked reparse point \\(symlink/junction\\) for -PlanPath"):
                chunk_ops.check_md_chunks(plan_path, glossary_path="", repo_root=real)


if __name__ == "__main__":
    unittest.main()
