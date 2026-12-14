"""Check local package links and checksums in the Kodi download repository."""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

from publish_jeghal_repository import (
    CATALOGS, FILE_SOURCE_FOLDERS, REPO_ID, REPO_ZIP, Hrefs, current_packages, file_source_packages,
)

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIRS = ("addons", "skins", "subtitles", "modules", "repositories", "kodi")


def local_target(page: Path, link: str) -> Path | None:
    parsed = urlsplit(link)
    if parsed.scheme or parsed.netloc or not parsed.path.lower().endswith(".zip"):
        return None
    return (page.parent / unquote(parsed.path)).resolve()


def main() -> int:
    errors: list[str] = []
    sums_path = ROOT / "SHA256SUMS.txt"
    entries: dict[str, str] = {}
    for number, line in enumerate(sums_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64})\s+(.+)", line)
        if not match:
            errors.append(f"{sums_path.name}:{number}: invalid checksum row")
            continue
        digest, relative = match.groups()
        if relative in entries:
            errors.append(f"duplicate checksum entry: {relative}")
            continue
        entries[relative] = digest.lower()
        target = (ROOT / relative).resolve()
        if ROOT.resolve() not in target.parents:
            errors.append(f"checksum path escapes repository: {relative}")
        elif not target.is_file():
            errors.append(f"missing package: {relative}")
        elif hashlib.sha256(target.read_bytes()).hexdigest() != digest.lower():
            errors.append(f"checksum mismatch: {relative}")

    packaged = {
        path.relative_to(ROOT).as_posix()
        for folder in PACKAGE_DIRS
        for path in (ROOT / folder).rglob("*.zip")
    }
    for relative in sorted(packaged - entries.keys()):
        errors.append(f"package has no SHA-256 entry: {relative}")

    sources = current_packages()
    sources[REPO_ID] = REPO_ZIP
    for folder, ids in CATALOGS.items():
        index = ROOT / folder / "addons.xml"
        index_checksum = index.with_suffix(".xml.sha256")
        if not index.is_file() or not index_checksum.is_file():
            errors.append(f"missing repository index or checksum in {folder}/")
            continue
        if hashlib.sha256(index.read_bytes()).hexdigest() != index_checksum.read_text(encoding="ascii").strip():
            errors.append(f"repository index checksum mismatch in {folder}/")
            continue
        addons = ET.parse(index).findall("addon")
        if sorted(addon.get("id", "") for addon in addons) != sorted(ids):
            errors.append(f"unexpected add-on list in {folder}/addons.xml")
            continue
        for addon in addons:
            addon_id = addon.attrib["id"]
            version = addon.get("version")
            package = f"{folder}/{addon_id}/{addon_id}-{version}.zip"
            source_checksum = entries.get(sources[addon_id].relative_to(ROOT).as_posix())
            if not version or not source_checksum or entries.get(package) != source_checksum:
                errors.append(f"{package} differs from the current ZIP. Run tools/publish_jeghal_repository.py")

    # The landing page and Kodi file-source listings may link to verified downloads.
    landing = ROOT / "index.html"
    downloads = {ROOT / relative for relative in packaged & entries.keys()}
    listings = {ROOT / folder / "index.html": set(paths) for folder, paths in file_source_packages(sources).items()}
    for page in {landing, *listings}:
        if not page.is_file():
            errors.append(f"missing file-source page: {page.relative_to(ROOT).as_posix()}")
    for page in ROOT.rglob("*.html"):
        if ".git" in page.parts:
            continue
        markup = page.read_text(encoding="utf-8")
        parser = Hrefs()
        parser.feed(markup)
        if page == landing and not {f"{folder}/" for folder in FILE_SOURCE_FOLDERS}.issubset(parser.values):
            errors.append("index.html is missing Kodi folder links")
        allowed = downloads if page == landing else listings.get(page, set()) & downloads
        linked = set()
        for link in parser.values:
            suffix = Path(unquote(urlsplit(link).path)).suffix.lower()
            if suffix == ".xml":
                errors.append(f"unexpected package link in {page.relative_to(ROOT).as_posix()}: {link}")
            if suffix == ".zip":
                target = local_target(page, link)
                if target not in allowed or (page in listings and unquote(link) != target.name):
                    errors.append(f"unexpected package link in {page.relative_to(ROOT).as_posix()}: {link}")
                else:
                    linked.add(target)
        if page in listings and linked != listings[page]:
            errors.append(f"file-source packages differ in {page.relative_to(ROOT).as_posix()}")
        if 'name="robots"' not in markup:
            errors.append(f"page without robots noindex: {page.relative_to(ROOT).as_posix()}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8-sig")
    for link in re.findall(r"\]\(([^)]+\.zip)(?:#[^)]*)?\)", readme):
        target = local_target(ROOT / "README.md", link)
        if target is not None and (ROOT.resolve() not in target.parents or not target.is_file()):
            errors.append(f"broken ZIP link in README.md: {link}")

    if errors:
        print("Distribution check failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"Distribution check passed: {len(entries)} checksums and {len(packaged)} ZIP packages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
