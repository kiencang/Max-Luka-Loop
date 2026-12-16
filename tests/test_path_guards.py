"""Branches of `path_guards.py` that other tests do not reach: NTFS streams behind PowerShell provider
prefixes, file:// URIs, frozen-exe path layout, output/crop/image path rejections and `work\\` cleanup
when a junction or a locked file is in the way. Standard library only; junction cases need Windows.
"""

from __future__ import annotations

import contextlib
import io
import os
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

import path_guards as pg  # noqa: E402


def _same(a: str | Path, b: str | Path) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


class _TmpCase(unittest.TestCase):
    def setUp(self) -> None:
        self._ctx = tempfile.TemporaryDirectory()
        self.tmp = Path(self._ctx.name)
        self._prev = os.getcwd()
        os.chdir(self.tmp)

    def tearDown(self) -> None:
        os.chdir(self._prev)
        self._ctx.cleanup()

    def junction(self, link: Path, target: Path) -> None:
        """Create a directory junction or skip: junctions need no admin rights, unlike symlinks."""
        if sys.platform != "win32":
            self.skipTest("Windows junction test requires win32")
        target.mkdir(parents=True, exist_ok=True)
        link.parent.mkdir(parents=True, exist_ok=True)
        res = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, text=True, check=False)
        if res.returncode != 0:
            self.skipTest(f"mklink /J unavailable: {res.stderr}")


class TestPathStrings(unittest.TestCase):
    def test_ntfs_streams_are_refused_behind_provider_prefixes_and_file_uris(self) -> None:
        for bad in (
            r"FileSystem::C:\work\a.html:hidden",
            r"Microsoft.PowerShell.Core\FileSystem::C:\work\a.html:hidden",
            "file:///C:/work/a.html:hidden",
            r"work\a.html:Zone.Identifier",
        ):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "Alternate Data Stream"):
                pg.assert_local_no_unc_path(bad, "-OutHtmlPath")

    def test_drive_letters_web_urls_and_empty_values_pass(self) -> None:
        for ok in (None, "", "   ", r"C:\work\a.html", "https://example.com/a:b", r"FileSystem::C:\work\a.html", "file:///C:/work/a.html"):
            with self.subTest(ok=ok):
                pg.assert_local_no_unc_path(ok, "-PdfPath")

    def test_network_locations_are_refused(self) -> None:
        for bad in (r"\\server\share\a.pdf", "//server/share/a.pdf", "file://server/share/a.pdf", r"FileSystem::\\server\share\a.pdf"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "UNC/network"):
                pg.assert_local_no_unc_path(bad, "-PdfPath")

    def test_file_uri_to_local_path(self) -> None:
        if sys.platform == "win32":
            self.assertEqual(pg.file_uri_to_local_path("file:///C:/Users/T%C3%AAn%20A/a.png"), r"C:\Users\Tên A\a.png")
        self.assertEqual(pg.file_uri_to_local_path(r"C:\plain\path.png"), r"C:\plain\path.png")
        with self.assertRaisesRegex(ValueError, "UNC/network"):
            pg.file_uri_to_local_path("file://evil-host/share/a.png")

    def test_non_filesystem_providers_are_refused(self) -> None:
        for bad in (r"Registry::HKEY_CURRENT_USER\Software", "Env:PATH", r"Cert:\CurrentUser"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "non-filesystem"):
                pg.assert_safe_output_path(bad, "OutDir", is_directory=True)
        with self.assertRaisesRegex(ValueError, "Missing page_png"):
            pg.resolve_safe_crop_input_file("  ", [])


class TestFrozenExeLayout(unittest.TestCase):
    """The shipped tool is `tools\\extract_assets\\extract_assets.exe` (PyInstaller): roots come from sys.executable."""

    def test_repo_and_tools_dirs_from_frozen_executable(self) -> None:
        fake_exe = Path(tempfile.gettempdir()) / "Max" / "tools" / "extract_assets" / "extract_assets.exe"
        with mock.patch.object(pg.sys, "frozen", True, create=True), mock.patch.object(pg.sys, "executable", str(fake_exe)):
            # The code resolves sys.executable; resolve the expectation too, so an 8.3 short TEMP
            # (e.g. C:\Users\RUNNER~1 on GitHub's Windows runners) compares equal.
            exe = fake_exe.resolve()
            self.assertTrue(_same(pg.get_repo_root(), exe.parent.parent.parent))
            self.assertTrue(_same(pg.get_tools_dir(), exe.parent.parent))

    def test_script_layout_when_not_frozen(self) -> None:
        self.assertTrue(_same(pg.get_repo_root(), REPO_ROOT))
        self.assertTrue(_same(pg.get_tools_dir(), REPO_ROOT / "tools"))


class TestSanitizeOutputFilename(unittest.TestCase):
    def test_edge_names(self) -> None:
        base = Path(tempfile.gettempdir())
        cases = {
            "$$$.html": "document.html",
            "  ...  .html": "document.html",
            "LPT1.final.html": "doc_LPT1.final.html",
            ("x" * 149) + " ." + "y" * 10 + ".html": None,  # stays <= 150-char stem
        }
        for name, expected in cases.items():
            with self.subTest(name=name):
                out, changed = pg.sanitize_output_filename(base / name)
                self.assertEqual(out.parent, base)
                if expected is not None:
                    self.assertEqual(out.name, expected)
                    self.assertTrue(changed)
                self.assertLessEqual(len(out.stem), 150)
                self.assertFalse(out.stem.endswith((" ", ".")))
        same, changed = pg.sanitize_output_filename(base / "bao_cao_vi.html")
        self.assertFalse(changed)
        self.assertEqual(same.name, "bao_cao_vi.html")

    def test_long_reserved_stem_is_trimmed_after_prefix(self) -> None:
        out, changed = pg.sanitize_output_filename(Path("CON." + "a" * 160 + ".html"))
        self.assertTrue(changed)
        self.assertTrue(out.name.startswith("doc_CON."))
        self.assertLessEqual(len(out.stem), 150)


class TestOutputPaths(_TmpCase):
    def test_empty_reserved_and_type_mismatch(self) -> None:
        self.assertIsNone(pg.assert_safe_output_path(None))
        self.assertIsNone(pg.assert_safe_output_path("   "))
        for bad in (r"work\NUL\out.html", r"work\out.", r"work\COM3.txt"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "reserved/invalid Windows filename"):
                pg.assert_safe_output_path(bad, "-OutHtmlPath")
        (self.tmp / "file.html").write_text("x", encoding="utf-8")
        (self.tmp / "folder").mkdir()
        with self.assertRaisesRegex(ValueError, "Expected directory path"):
            pg.assert_safe_output_path(self.tmp / "file.html", "-OutDir", is_directory=True)
        with self.assertRaisesRegex(ValueError, "Expected file path"):
            pg.assert_safe_output_path(self.tmp / "folder", "-OutHtmlPath", is_directory=False)

    def test_out_directory_creation_and_junction_entries(self) -> None:
        with self.assertRaisesRegex(ValueError, "-OutDir cannot be empty"):
            pg.resolve_safe_out_directory("  ")
        created = pg.resolve_safe_out_directory(self.tmp / "out" / "assets", create=True)
        self.assertTrue(created.is_dir())
        not_created = pg.resolve_safe_out_directory(self.tmp / "later", create=False)
        self.assertFalse(not_created.exists())
        self.junction(created / "link", self.tmp / "elsewhere")
        with self.assertRaisesRegex(ValueError, "containing symlink/junction"):
            pg.resolve_safe_out_directory(created)

    def test_reparse_point_detection(self) -> None:
        self.assertFalse(pg.is_reparse_point(self.tmp / "missing"))
        (self.tmp / "plain.txt").write_text("x", encoding="utf-8")
        self.assertFalse(pg.is_reparse_point(self.tmp / "plain.txt"))
        self.assertFalse(pg.is_reparse_point(self.tmp))
        self.junction(self.tmp / "j", self.tmp / "t")
        self.assertTrue(pg.is_reparse_point(self.tmp / "j"))


class TestImageSrc(_TmpCase):
    def test_unsafe_src_values(self) -> None:
        cases = {
            "": "Empty local image src",
            "   ": "Empty local image src",
            "/etc/a.png": "unsafe image src",
            r"\assets\a.png": "unsafe image src",
            "C:a.png": "unsafe image src",
            "a.png:stream": "unsafe image src",
            "../outside.png": "escapes base directory",
            r"assets\..\..\outside.png": "escapes base directory",
        }
        for src, pattern in cases.items():
            with self.subTest(src=src), self.assertRaisesRegex(ValueError, pattern):
                pg.resolve_safe_sub_image_path(self.tmp, src)

    def test_missing_directory_and_real_files(self) -> None:
        (self.tmp / "assets" / "sub").mkdir(parents=True)
        (self.tmp / "assets" / "a.png").write_bytes(b"png")
        self.assertIsNone(pg.resolve_safe_sub_image_path(self.tmp, "assets/missing.png"))
        self.assertIsNone(pg.resolve_safe_sub_image_path(self.tmp, "nodir/a.png"))
        with self.assertRaisesRegex(ValueError, "Expected image file, found directory"):
            pg.resolve_safe_sub_image_path(self.tmp, "assets/sub")
        found = pg.resolve_safe_sub_image_path(self.tmp, "assets/a.png")
        self.assertTrue(found is not None and _same(found, self.tmp / "assets" / "a.png"))

    def test_base_directory_junction_is_refused(self) -> None:
        self.junction(self.tmp / "base_link", self.tmp / "real_base")
        (self.tmp / "real_base" / "a.png").write_bytes(b"png")
        with self.assertRaisesRegex(ValueError, "at image base directory"):
            pg.resolve_safe_sub_image_path(self.tmp / "base_link", "a.png")


class TestCropPaths(_TmpCase):
    def test_allowed_roots_skip_drive_roots_system_folders_and_duplicates(self) -> None:
        home = self.tmp / "home"
        out = self.tmp / "out"
        with mock.patch.dict(os.environ, {"USERPROFILE": str(home)}):
            roots = pg.get_allowed_crop_input_roots(home, out, repo_root=Path(self.tmp.anchor))
            again = pg.get_allowed_crop_input_roots(out, out, repo_root=out)
        self.assertEqual([os.path.normcase(r) for r in roots], [os.path.normcase(str(out)), os.path.normcase(str(self.tmp))])
        self.assertEqual(len(again), 2)

    def test_input_file_rejections(self) -> None:
        root = self.tmp / "ws"
        (root / "pages").mkdir(parents=True)
        roots = [str(root)]
        with self.assertRaisesRegex(FileNotFoundError, "Source page PNG not found"):
            pg.resolve_safe_crop_input_file(str(root / "nodir" / "p1.png"), roots)
        with self.assertRaisesRegex(FileNotFoundError, "Source page PNG not found"):
            pg.resolve_safe_crop_input_file(str(root / "pages"), roots)
        with self.assertRaisesRegex(ValueError, "UNC/network"):
            pg.resolve_safe_crop_input_file(r"\\server\share\p1.png", roots)

    def test_input_junctions_are_refused(self) -> None:
        root = self.tmp / "ws"
        (root / "real_pages").mkdir(parents=True)
        (root / "real_pages" / "p1.png").write_bytes(b"png")
        self.junction(root / "pages", root / "real_pages")
        with self.assertRaisesRegex(ValueError, "in page_png path"):
            pg.resolve_safe_crop_input_file(str(root / "pages" / "p1.png"), [str(root)])
        root_link = self.tmp / "ws_link"
        self.junction(root_link, root)
        with self.assertRaisesRegex(ValueError, "at input root"):
            pg.resolve_safe_crop_input_file(str(root_link / "real_pages" / "p1.png"), [str(root_link)])

    def test_out_name_rejections(self) -> None:
        dest = self.tmp / "assets"
        dest.mkdir()
        with self.assertRaisesRegex(ValueError, "Missing out_name"):
            pg.resolve_safe_crop_out_file(dest, " ")
        for bad in ("..", ".", "sub/a.png", r"C:\a.png", "a\x01.png", "a?.png", 'a".png'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "invalid out_name"):
                pg.resolve_safe_crop_out_file(dest, bad)
        for reserved in ("AUX.png", "com1.png", "figure."):
            with self.subTest(reserved=reserved), self.assertRaisesRegex(ValueError, "reserved/invalid Windows filename"):
                pg.resolve_safe_crop_out_file(dest, reserved)
        (dest / "taken.png").mkdir()
        with self.assertRaisesRegex(ValueError, "Refusing to overwrite directory"):
            pg.resolve_safe_crop_out_file(dest, "taken.png")
        custom = pg.resolve_safe_crop_out_file(dest, "a?.png", invalid_chars=set())
        self.assertEqual(custom.name, "a?.png")

    def test_out_junctions_are_refused(self) -> None:
        dest = self.tmp / "assets"
        dest.mkdir()
        self.junction(dest / "fig_p1_1.png", self.tmp / "elsewhere")
        with self.assertRaisesRegex(ValueError, "Refusing to overwrite symlink/reparse point"):
            pg.resolve_safe_crop_out_file(dest, "fig_p1_1.png")
        self.junction(self.tmp / "dest_link", dest)
        with self.assertRaisesRegex(ValueError, "at OutDir"):
            pg.resolve_safe_crop_out_file(self.tmp / "dest_link", "new.png")


class TestSystemTempDetection(unittest.TestCase):
    def test_no_usable_temp_dir_means_not_in_temp(self) -> None:
        missing = os.path.join(tempfile.gettempdir(), "__definitely_missing__", "x")
        with mock.patch.object(pg.tempfile, "gettempdir", return_value=missing), mock.patch.dict(
            os.environ, {"TEMP": "", "TMP": ""}
        ):
            self.assertFalse(pg._is_within_system_temp(os.getcwd()))


class TestCleanWorkDir(_TmpCase):
    def setUp(self) -> None:
        super().setUp()
        self.work = self.tmp / "work"
        (self.work / "assets").mkdir(parents=True)

    def test_missing_target_file_target_and_empty_protected_entries(self) -> None:
        self.assertIsNone(pg.validate_clean_dir(None, repo_root=self.tmp))
        self.assertIsNone(pg.validate_clean_dir(self.work / "gone", repo_root=self.tmp))
        (self.work / "note.txt").write_text("x", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "non-directory"):
            pg.validate_clean_dir(self.work / "note.txt", repo_root=self.tmp)
        target = pg.validate_clean_dir(self.work / "assets", protected_paths=["", None, self.tmp / "out.html"], repo_root=self.tmp)
        self.assertTrue(_same(target, self.work / "assets"))
        with contextlib.redirect_stdout(io.StringIO()):
            pg.safe_clean_dir(self.work / "gone", repo_root=self.tmp)  # nothing to do, no error

    def test_junctions_anywhere_in_the_tree_block_cleanup(self) -> None:
        self.junction(self.work / "assets" / "deep" / "link", self.tmp / "precious")
        (self.tmp / "precious" / "inner").mkdir()
        (self.tmp / "precious" / "keep.txt").write_text("keep", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "entry because it is a symlink/junction"):
            pg.safe_clean_dir(self.work, repo_root=self.tmp)
        with self.assertRaisesRegex(ValueError, "Refusing to clean reparse point"):
            pg.safe_clean_dir(self.work / "assets" / "deep" / "link", repo_root=self.tmp)
        with self.assertRaisesRegex(ValueError, "Refusing to clean reparse point"):
            # A real folder reached through the junction: the walk from work\ must still stop at the link.
            pg.safe_clean_dir(self.work / "assets" / "deep" / "link" / "inner", repo_root=self.tmp)
        self.assertTrue((self.tmp / "precious" / "keep.txt").is_file())

    def test_work_root_junction_blocks_cleanup(self) -> None:
        ws = self.tmp / "ws"
        ws.mkdir()
        (self.tmp / "real_work" / "sub").mkdir(parents=True)
        self.junction(ws / "work", self.tmp / "real_work")
        with self.assertRaisesRegex(ValueError, "Refusing to clean reparse point"):
            pg.safe_clean_dir(ws / "work" / "sub", repo_root=ws)
        self.assertTrue((self.tmp / "real_work" / "sub").is_dir())

    def test_locked_files_leave_a_warning_after_three_attempts(self) -> None:
        err = io.StringIO()
        with mock.patch.object(pg.shutil, "rmtree", side_effect=PermissionError("locked")) as rm, mock.patch.object(
            pg.time, "sleep"
        ) as sleep, contextlib.redirect_stderr(err):
            pg.safe_clean_dir(self.work, repo_root=self.tmp)
        self.assertEqual(rm.call_count, 3)
        self.assertEqual(sleep.call_count, 2)
        self.assertIn("WARNING: Could not fully clean temp directory", err.getvalue())
        self.assertTrue(self.work.is_dir())

    def test_lock_released_on_retry_cleans_up(self) -> None:
        real_rmtree = pg.shutil.rmtree
        calls = {"n": 0}

        def flaky(path: str) -> None:
            calls["n"] += 1
            if calls["n"] == 1:
                raise PermissionError("busy")
            real_rmtree(path)

        out = io.StringIO()
        with mock.patch.object(pg.shutil, "rmtree", side_effect=flaky), mock.patch.object(pg.time, "sleep"), contextlib.redirect_stdout(out):
            pg.safe_clean_dir(self.work, repo_root=self.tmp)
        self.assertFalse(self.work.exists())
        self.assertIn("Cleaned temp directory", out.getvalue())


if __name__ == "__main__":
    unittest.main()
