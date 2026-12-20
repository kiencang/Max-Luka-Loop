"""Tests for long-document chunk planning, Markdown verification, HTML assembly and PowerShell wrappers."""

from __future__ import annotations

import contextlib
import io
import json
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
SRC_DIR = TOOLS_DIR / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import chunk_ops  # noqa: E402


def _make_tiny_png(width: int = 8, height: int = 8, rgb: tuple[int, int, int] = (30, 100, 200)) -> bytes:
    """Build a valid tiny RGB PNG using stdlib zlib only."""
    raw_row = b"\x00" + bytes(rgb) * width
    idat = zlib.compress(raw_row * height)

    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def _base_theme_head(with_mathjax: bool = False) -> str:
    mj = (
        '\n  <script id="MathJax-script" async '
        'src="https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-mml-chtml.js"></script>'
        if with_mathjax
        else ""
    )
    return (
        "<!DOCTYPE html>\n"
        '<html lang="vi">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        "  <title>Test Long Document</title>\n"
        "  <style>\n"
        "    :root { --font-sans: 'Inter', 'Segoe UI', Arial, sans-serif; --page-width: 780px; --page-pad-x: 52px; }\n"
        "    html { font-size: 18px; }\n"
        "    body { font-family: var(--font-sans); font-size: 1rem; }\n"
        "    .pdf-page { max-width: var(--page-width); padding: 40px var(--page-pad-x); height: auto; }\n"
        "  </style>"
        f"{mj}\n"
        "</head>\n"
    )


def _write_manifest(
    root: Path,
    total_pages: int,
    figures: list[dict] | None = None,
    scanned: list[int] | None = None,
) -> Path:
    manifest_path = root / "work" / "assets" / "manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "pdf": str(root / "input" / "book.pdf"),
        "dpi": 180,
        "total_pages": total_pages,
        "scanned_pages": scanned or [],
        "figures": figures or [],
    }
    manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest_path


class TestPlanChunks(unittest.TestCase):
    def test_balanced_chunk_splitting_and_manifest_filtering(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            figs = [
                {"file": "fig_p2_1.png", "page": 2, "source": "raster"},
                {"file": "fig_p14_1.png", "page": 14, "source": "vector"},
                {"file": "fig_p38_1.png", "page": 38, "source": "hybrid"},
                {"file": "fig_p50_1.png", "page": 50, "source": "raster"},
            ]
            manifest = _write_manifest(root, total_pages=50, figures=figs, scanned=[5, 42])

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                plan = chunk_ops.plan_chunks(manifest, out_dir=root / "work" / "chunks", max_pages=15, repo_root=root)

            self.assertEqual(plan["total_pages"], 50)
            self.assertEqual(
                [(c["start_page"], c["end_page"]) for c in plan["chunks"]],
                [(1, 13), (14, 26), (27, 38), (39, 50)],
            )
            self.assertEqual([c["figure_count"] for c in plan["chunks"]], [1, 1, 1, 1])
            self.assertEqual(plan["chunks"][0]["scanned_pages"], [5])
            self.assertEqual(plan["chunks"][3]["scanned_pages"], [42])
            self.assertNotIn(b"\r\n", (root / "work" / "chunks" / "plan.json").read_bytes())
            self.assertIn("Planned 4 chunks for 50 pages", buf.getvalue())

    def test_plan_chunks_validation_rejects_bad_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = _write_manifest(root, total_pages=25)
            with self.assertRaisesRegex(ValueError, "-MaxPages"):
                chunk_ops.plan_chunks(manifest, max_pages=4, repo_root=root)
            with self.assertRaisesRegex(ValueError, "-MaxPages"):
                chunk_ops.plan_chunks(manifest, max_pages=51, repo_root=root)

            bad = _write_manifest(root, total_pages=301)
            with self.assertRaisesRegex(ValueError, "total_pages"):
                chunk_ops.plan_chunks(bad, repo_root=root)

    def test_plan_chunks_default_max_pages_is_25(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = _write_manifest(root, total_pages=60)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                plan = chunk_ops.plan_chunks(manifest, out_dir=root / "work" / "chunks", repo_root=root)

            self.assertEqual(plan["max_pages_per_chunk"], 25)
            self.assertEqual(
                [(c["start_page"], c["end_page"]) for c in plan["chunks"]],
                [(1, 20), (21, 40), (41, 60)],
            )
            self.assertIn("Planned 3 chunks for 60 pages (max 25 pages/chunk)", buf.getvalue())


class TestCheckMdChunks(unittest.TestCase):
    def _setup_chunks(self, root: Path, total_pages: int = 24) -> Path:
        manifest = _write_manifest(root, total_pages=total_pages)
        with contextlib.redirect_stdout(io.StringIO()):
            chunk_ops.plan_chunks(manifest, out_dir=root / "work" / "chunks", max_pages=15, repo_root=root)
        return root / "work" / "chunks" / "plan.json"

    def test_check_md_chunks_pass_latex_glossary_and_10_sample_pages(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path = self._setup_chunks(root, total_pages=50)
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            prose = " ".join(f"chữ{i}" for i in range(1, 95))

            for ch in plan["chunks"]:
                blocks = []
                for p in range(ch["start_page"], ch["end_page"] + 1):
                    if p in (1, 2, 3):
                        body = f"Trang bìa/mục lục {p}."
                    elif p == 8:
                        body = f"{prose}\n\n| A | B |\n|---|---|\n| 1 | 2 |"
                    elif p == 12:
                        body = f"{prose}\n\n[FIG: fig_p12_1.png]\nHình 1\n[FIG-LABELS] X -> Y [/FIG-LABELS]\n[/FIG]"
                    elif p == 22:
                        body = f"{prose}\n\n[CALLOUT]\n**Định lý 1:** Công thức \\( x < y \\).\n[/CALLOUT]"
                    else:
                        body = prose
                    blocks.append(f"<!-- p:{p} -->\n{body}\n<!-- /p:{p} -->")
                (root / ch["md_file"]).write_text("\n\n".join(blocks) + "\n", encoding="utf-8", newline="\n")

            (root / "work" / "glossary.md").write_text("- step response → đáp ứng bậc thang\n", encoding="utf-8")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                res = chunk_ops.check_md_chunks(plan_path, glossary_path=root / "work" / "glossary.md", repo_root=root)

            self.assertEqual(res["chunks"], 4)
            self.assertEqual(res["pages"], 50)
            self.assertTrue(res["has_latex"])
            self.assertEqual(res["fig_label_blocks"], 1)
            self.assertEqual(res["glossary_entries"], 1)
            samples = res["sample_pages"]
            self.assertGreaterEqual(len(samples), 10)
            pages = [s["page"] for s in samples]
            self.assertEqual(pages, sorted(set(pages)))
            self.assertIn("[CHUNKS MD PASS]", buf.getvalue())
            self.assertIn("Sample pages for Global CSS (10 pages):", buf.getvalue())

    def test_check_md_chunks_rejects_missing_empty_and_unclosed_pages(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plan_path = self._setup_chunks(root, total_pages=12)
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            md_path = root / plan["chunks"][0]["md_file"]

            blocks = []
            for p in range(1, 13):
                if p == 6:
                    continue
                body = "   " if p == 3 else f"Trang {p}"
                blocks.append(f"<!-- p:{p} -->\n{body}\n<!-- /p:{p} -->")
            md_path.write_text("\n".join(blocks), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"missing page blocks.*\[6\]") as cm:
                chunk_ops.check_md_chunks(plan_path, repo_root=root)
            self.assertIn("page 3 block", str(cm.exception))


class TestAssembleHtmlFromChunks(unittest.TestCase):
    def _build_fixture(self, root: Path, total_pages: int = 22) -> tuple[Path, Path, dict]:
        manifest = _write_manifest(root, total_pages=total_pages)
        with contextlib.redirect_stdout(io.StringIO()):
            plan = chunk_ops.plan_chunks(manifest, out_dir=root / "work" / "chunks", max_pages=15, repo_root=root)
        head = root / "work" / "theme_head.html"
        head.write_text(_base_theme_head(), encoding="utf-8", newline="\n")
        return head, root / "work" / "chunks" / "plan.json", plan

    def test_assemble_hoists_style_and_catches_severe_content_drop(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            head, plan_path, plan = self._build_fixture(root, total_pages=22)
            long_para = " ".join(f"từ{i}" for i in range(1, 101))

            for ch in plan["chunks"]:
                md_blocks = []
                html_blocks = [f"<style>#pdf-page-{ch['start_page']} .accent {{ color: #0369a1; }}</style>"]
                for p in range(ch["start_page"], ch["end_page"] + 1):
                    md_blocks.append(f"<!-- p:{p} -->\n{long_para}\n<!-- /p:{p} -->")
                    body = "Quá ngắn." if p == 18 else long_para
                    html_blocks.append(
                        f'<section id="pdf-page-{p}" class="pdf-page" data-page="{p}"><p class="accent">{body}</p></section>'
                    )
                (root / ch["md_file"]).write_text("\n".join(md_blocks), encoding="utf-8")
                (root / ch["html_file"]).write_text("\n".join(html_blocks), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, r"pdf-page-18.*severe content drop"):
                chunk_ops.assemble_html_from_chunks(head, plan_path, repo_root=root)

            # Fix page 18 and re-assemble
            c2_html = root / plan["chunks"][1]["html_file"]
            c2_html.write_text(c2_html.read_text(encoding="utf-8").replace("Quá ngắn.", long_para), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                draft = chunk_ops.assemble_html_from_chunks(head, plan_path, repo_root=root)

            text = draft.read_text(encoding="utf-8")
            head_end = text.index("</head>")
            self.assertIn("#pdf-page-1 .accent", text[:head_end])
            self.assertIn("#pdf-page-12 .accent", text[:head_end])
            self.assertNotIn("<style>", text[text.index("<body>") :])

    def test_traversal_outside_workspace_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as outer:
            outer_path = Path(outer)
            ws = outer_path / "workspace"
            ws.mkdir()
            outside_manifest = outer_path / "secret.json"
            outside_manifest.write_text('{"total_pages": 10, "figures": []}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "outside workspace"):
                chunk_ops.plan_chunks(outside_manifest, repo_root=ws)


class TestChunkPowerShellWrappersE2E(unittest.TestCase):
    def test_e2e_powershell_plan_check_and_pack_chunks(self) -> None:
        exe = TOOLS_DIR / "extract_assets" / "extract_assets.exe"
        if not exe.is_file():
            self.skipTest("extract_assets.exe is not built yet")

        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            assets = ws / "work" / "assets"
            assets.mkdir(parents=True)
            (assets / "fig_p1_1.png").write_bytes(_make_tiny_png(16, 16, (20, 90, 180)))
            (assets / "fig_p22_1.png").write_bytes(_make_tiny_png(16, 16, (180, 90, 20)))
            _write_manifest(
                ws,
                total_pages=22,
                figures=[
                    {"file": "fig_p1_1.png", "page": 1, "source": "raster"},
                    {"file": "fig_p22_1.png", "page": 22, "source": "raster"},
                ],
            )

            ps_fallback = str(TOOLS_DIR / "pdf_fallback_tools.ps1")
            ps_packager = str(TOOLS_DIR / "html_packager.ps1")

            p1 = subprocess.run(
                [
                    "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", ps_fallback,
                    "-Action", "PlanChunks",
                    "-ManifestPath", r"work\assets\manifest.json",
                    "-OutDir", r"work\chunks",
                    "-MaxPages", "15",
                ],
                cwd=ws, capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(p1.returncode, 0, p1.stderr + p1.stdout)
            self.assertIn("Planned 2 chunks for 22 pages", p1.stdout)

            plan = json.loads((ws / "work" / "chunks" / "plan.json").read_text(encoding="utf-8"))
            for ch in plan["chunks"]:
                md_blocks = [
                    f"<!-- p:{p} -->\nNội dung tiếng Việt đầy đủ trang {p}" + (" \\( x < y \\)." if p == 18 else ".") + f"\n<!-- /p:{p} -->"
                    for p in range(ch["start_page"], ch["end_page"] + 1)
                ]
                (ws / ch["md_file"]).write_text("\n\n".join(md_blocks) + "\n", encoding="utf-8", newline="\n")
            (ws / "work" / "glossary.md").write_text("- torque → mô-men xoắn\n", encoding="utf-8")

            p2 = subprocess.run(
                [
                    "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", ps_fallback,
                    "-Action", "CheckChunks",
                    "-PlanPath", r"work\chunks\plan.json",
                    "-GlossaryPath", r"work\glossary.md",
                ],
                cwd=ws, capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(p2.returncode, 0, p2.stderr + p2.stdout)
            self.assertIn("[CHUNKS MD PASS] Chunks: 2/2 | Pages: 22/22 | Has LaTeX: yes", p2.stdout)
            self.assertIn("Sample pages for Global CSS (10 pages):", p2.stdout)

            (ws / "work" / "theme_head.html").write_text(_base_theme_head(with_mathjax=True), encoding="utf-8", newline="\n")
            for ch in plan["chunks"]:
                secs = [f"<style>#pdf-page-{ch['start_page']} .tag {{ color: #1d4ed8; }}</style>"]
                for p in range(ch["start_page"], ch["end_page"] + 1):
                    img_html = ""
                    if p == 1:
                        img_html = '<figure><img src="assets/fig_p1_1.png" alt="Hình 1"></figure>'
                    elif p == 22:
                        img_html = '<figure><img src="assets/fig_p22_1.png" alt="Hình 22"></figure>'
                    math_html = " \\( x < y \\)." if p == 18 else "."
                    secs.append(
                        f'<section id="pdf-page-{p}" class="pdf-page" data-page="{p}">'
                        f'<p class="tag">Nội dung tiếng Việt đầy đủ trang {p}{math_html}</p>{img_html}</section>'
                    )
                (ws / ch["html_file"]).write_text("\n".join(secs) + "\n", encoding="utf-8", newline="\n")

            out_rel = r"output\book_layout_vi.html"
            p3 = subprocess.run(
                [
                    "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", ps_packager,
                    "-Action", "EmbedImages",
                    "-HeadPath", r"work\theme_head.html",
                    "-PlanPath", r"work\chunks\plan.json",
                    "-OutHtmlPath", out_rel,
                    "-PreserveLayout",
                    "-CleanDir", "work",
                ],
                cwd=ws, capture_output=True, text=True, encoding="utf-8", timeout=60,
            )
            self.assertEqual(p3.returncode, 0, p3.stderr + p3.stdout)
            self.assertIn("Assembled 2 chunks (22 pages) -> work/draft.html", p3.stdout)
            self.assertIn("[QA PASS] Base64 images: 2", p3.stdout)
            self.assertIn("Cleaned temp directory", p3.stdout)

            out_file = ws / out_rel
            self.assertTrue(out_file.is_file())
            self.assertFalse((ws / "work").exists())
            html_out = out_file.read_text(encoding="utf-8")
            self.assertIn("data:image/", html_out)
            self.assertIn("#pdf-page-12 .tag", html_out.split("</head>", 1)[0])

    def test_md_table_sep_regex_matches_valid_rows_and_stays_linear(self) -> None:
        for row in (
            "| --- | --- |",
            "--- | ---",
            "  | :--- | :---: | ---: |  ",
            "\t|---|---|---|\t",
            "Header\n--- | :--- | ---:\nVal | Val | Val",
        ):
            self.assertIsNotNone(chunk_ops._MD_TABLE_SEP_RX.search(row), row)
        self.assertIsNone(chunk_ops._MD_TABLE_SEP_RX.search("Not a table separator"))

        t0 = time.perf_counter()
        self.assertIsNone(chunk_ops._MD_TABLE_SEP_RX.search(" " * 20_000 + "X"))
        self.assertIsNone(chunk_ops._MD_TABLE_SEP_RX.search("| --- " * 3_000 + "X"))
        self.assertLess(time.perf_counter() - t0, 0.5)


if __name__ == "__main__":
    unittest.main()
