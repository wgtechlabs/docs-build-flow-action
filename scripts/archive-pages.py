#!/usr/bin/env python3
"""Safely unpack a Pages artifact or package a static site as artifact.tar."""

from __future__ import annotations

import os
import pathlib
import stat
import sys
import tempfile
import tarfile
import zipfile


def fail(message: str) -> "NoReturn":
    raise SystemExit(f"❌ {message}")


def safe_name(raw: str) -> pathlib.PurePosixPath:
    name = raw.removeprefix("./").rstrip("/")
    if raw in (".", "./"):
        return pathlib.PurePosixPath(".")
    path = pathlib.PurePosixPath(name)
    if not name or name.startswith("/") or "\\" in name or any(p in ("", ".", "..") for p in name.split("/")):
        fail(f"Pages artifact contains an unsafe path: {raw}")
    if path.is_absolute() or path.parts[0] == "..":
        fail(f"Pages artifact contains an unsafe path: {raw}")
    return path


def extract(zip_path: pathlib.Path, site: pathlib.Path) -> None:
    site.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="docs-pages-", dir=site.parent) as work:
        _extract_contents(zip_path, site, pathlib.Path(work) / "artifact.tar")


def _extract_contents(zip_path: pathlib.Path, site: pathlib.Path, inner: pathlib.Path) -> None:
    with zipfile.ZipFile(zip_path) as zipped:
        members = zipped.infolist()
        if len(members) != 1 or safe_name(members[0].filename).as_posix() != "artifact.tar":
            fail("The github-pages artifact must contain only artifact.tar.")
        kind = (members[0].external_attr >> 16) & 0o170000
        if kind not in (0, stat.S_IFREG):
            fail("The github-pages ZIP contains a non-regular artifact.tar entry.")
        with zipped.open(members[0]) as src, inner.open("xb") as dst:
            while block := src.read(1024 * 1024):
                dst.write(block)

    entries: list[tuple[tarfile.TarInfo, pathlib.PurePosixPath]] = []
    seen: dict[str, str] = {}
    with tarfile.open(inner, mode="r:*") as archive:
        for member in archive.getmembers():
            path = safe_name(member.name)
            name = path.as_posix()
            if name in seen:
                fail(f"Pages artifact contains a duplicate path: {member.name}")
            if not (member.isdir() or member.isreg()):
                fail(f"Pages artifact contains a link or special file: {member.name}")
            if member.isreg() and member.size < 0:
                fail(f"Pages artifact contains an invalid file size: {member.name}")
            seen[name] = "dir" if member.isdir() else "file"
            entries.append((member, path))

        for member, path in entries:
            for parent in path.parents:
                parent_name = parent.as_posix()
                if parent_name != "." and seen.get(parent_name) == "file":
                    fail(f"Pages artifact path conflicts with a file: {member.name}")
        site.mkdir(parents=True, exist_ok=True)
        for member, path in entries:
            target = site.joinpath(*path.parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            source = archive.extractfile(member)
            if source is None:
                fail(f"Unable to read Pages artifact file: {member.name}")
            with source, target.open("xb") as output:
                while block := source.read(1024 * 1024):
                    output.write(block)
            os.chmod(target, member.mode & 0o777)


def package(site: pathlib.Path, output: pathlib.Path) -> None:
    if not (site / "index.html").is_file():
        fail("The Pages site has no index.html.")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.unlink(missing_ok=True)
    records: list[tuple[pathlib.Path, str, os.stat_result]] = []
    for current, dirs, files in os.walk(site, topdown=True, followlinks=False):
        current_path = pathlib.Path(current)
        dirs[:] = sorted(d for d in dirs if d not in (".git", ".github"))
        for name in list(dirs):
            path = current_path / name
            st = path.lstat()
            if not stat.S_ISDIR(st.st_mode):
                fail(f"Refusing to package a link or special file: {path.relative_to(site)}")
            records.append((path, path.relative_to(site).as_posix() + "/", st))
        for name in sorted(files):
            if name in (".git", ".github"):
                continue
            path = current_path / name
            st = path.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                fail(f"Refusing to package a link, hard link, or special file: {path.relative_to(site)}")
            records.append((path, path.relative_to(site).as_posix(), st))
    with tarfile.open(output, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for path, arcname, st in sorted(records, key=lambda item: item[1]):
            info = tarfile.TarInfo(arcname)
            info.mode = stat.S_IMODE(st.st_mode)
            info.mtime = int(st.st_mtime)
            if stat.S_ISDIR(st.st_mode):
                info.type = tarfile.DIRTYPE
                archive.addfile(info)
            else:
                info.size = st.st_size
                with path.open("rb") as source:
                    archive.addfile(info, source)


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "extract":
        extract(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
    elif len(sys.argv) == 4 and sys.argv[1] == "package":
        package(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
    else:
        fail("Usage: archive-pages.py extract ZIP SITE | package SITE TAR")
