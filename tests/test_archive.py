#!/usr/bin/env python3
"""Security checks for Pages artifact extraction and packaging."""

import importlib.util
import io
import pathlib
import sys
import tempfile
import tarfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location("archive_pages", ROOT / "scripts/archive-pages.py")
archive_pages = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(archive_pages)


def zip_with_tar(destination: pathlib.Path, members: list[tarfile.TarInfo]) -> None:
    inner = io.BytesIO()
    with tarfile.open(fileobj=inner, mode="w") as tar:
        for member in members:
            tar.addfile(member, io.BytesIO(b"data") if member.isreg() else None)
    with zipfile.ZipFile(destination, "w") as zipped:
        zipped.writestr("artifact.tar", inner.getvalue())


def regular(name: str, data: bytes = b"data") -> tarfile.TarInfo:
    member = tarfile.TarInfo(name)
    member.size = len(data)
    member.mode = 0o644
    return member


class ArchiveTests(unittest.TestCase):
    def test_extracts_regular_files_and_directories(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            archive = root / "pages.zip"
            inner = io.BytesIO()
            with tarfile.open(fileobj=inner, mode="w") as tar:
                for name, data in (("./", b""), ("./index.html", b"home"), ("./docs/", b""), ("./docs/a.txt", b"docs")):
                    item = tarfile.TarInfo(name)
                    if name.endswith("/"):
                        item.type = tarfile.DIRTYPE
                        tar.addfile(item)
                    else:
                        item.size = len(data)
                        tar.addfile(item, io.BytesIO(data))
            with zipfile.ZipFile(archive, "w") as zipped:
                zipped.writestr("artifact.tar", inner.getvalue())
            site = root / "site"
            archive_pages.extract(archive, site)
            self.assertEqual((site / "index.html").read_bytes(), b"home")
            self.assertEqual((site / "docs/a.txt").read_bytes(), b"docs")

    def test_rejects_symlink_hardlink_and_special_tar_members(self) -> None:
        for kind in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE, tarfile.CHRTYPE):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                info = tarfile.TarInfo("bad")
                info.type = kind
                info.linkname = "../../outside"
                artifact = root / "pages.zip"
                zip_with_tar(artifact, [info])
                with self.assertRaises(SystemExit):
                    archive_pages.extract(artifact, root / "site")

    def test_rejects_unsafe_and_conflicting_paths(self) -> None:
        for entries in ((regular("../outside"),), (regular("/outside"),), (regular("root"), regular("root/child"))):
            with self.subTest(entries=entries), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                artifact = root / "pages.zip"
                zip_with_tar(artifact, list(entries))
                with self.assertRaises(SystemExit):
                    archive_pages.extract(artifact, root / "site")

    def test_rejects_zip_slip_and_extra_zip_entries(self) -> None:
        for names in (("../escape",), ("artifact.tar", "extra")):
            with self.subTest(names=names), tempfile.TemporaryDirectory() as temp:
                root = pathlib.Path(temp)
                artifact = root / "pages.zip"
                with zipfile.ZipFile(artifact, "w") as zipped:
                    for name in names:
                        zipped.writestr(name, b"x")
                with self.assertRaises(SystemExit):
                    archive_pages.extract(artifact, root / "site")

    def test_package_rejects_symlinks_and_hardlinks(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            site = root / "site"
            site.mkdir()
            (site / "index.html").write_text("home")
            (site / "link").symlink_to("index.html")
            with self.assertRaises(SystemExit):
                archive_pages.package(site, root / "artifact.tar")
            (site / "link").unlink()
            (site / "second.html").hardlink_to(site / "index.html")
            with self.assertRaises(SystemExit):
                archive_pages.package(site, root / "artifact.tar")


if __name__ == "__main__":
    unittest.main(verbosity=2)
