"""Check local package links and checksums in the Kodi download repository."""

from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from publish_myskin_repository import SKIN_ID, SKIN_ZIP

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIRS = ("addons", "skins", "subtitles", "modules", "repositories")


class Hrefs(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.values: list[str] = []

    def handle_starttag(self, tag, attrs) -> None:
        if tag == "a":
            self.values.extend(value for name, value in attrs if name == "href" and value)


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

    skins = ROOT / "skins"
    index = skins / "addons.xml"
    index_checksum = skins / "addons.xml.sha256"
    if not index.is_file() or not index_checksum.is_file():
        errors.append("missing MySkin repository index or checksum")
    elif hashlib.sha256(index.read_bytes()).hexdigest() != index_checksum.read_text(encoding="ascii").strip():
        errors.append("MySkin repository index checksum mismatch")
    else:
        addon = ET.parse(index).find(f"addon[@id='{SKIN_ID}']")
        version = addon.get("version") if addon is not None else None
        package = f"skins/{SKIN_ID}/{SKIN_ID}-{version}.zip"
        manual_checksum = entries.get(SKIN_ZIP.relative_to(ROOT).as_posix())
        if not version or not manual_checksum or entries.get(package) != manual_checksum:
            errors.append("MySkin repository index and manual ZIP differ. Run tools/publish_myskin_repository.py")

    for relative in ("index.html", "addons/index.html"):
        page = ROOT / relative
        parser = Hrefs()
        parser.feed(page.read_text(encoding="utf-8"))
        for link in parser.values:
            target = local_target(page, link)
            if target is not None and (ROOT.resolve() not in target.parents or not target.is_file()):
                errors.append(f"broken ZIP link in {relative}: {link}")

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
