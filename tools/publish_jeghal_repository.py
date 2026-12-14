"""Build Jeghal's Kodi catalog from the current manual downloads."""

import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import quote


ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://jeghal.github.io/addons/"
REPO_ID = "repository.jeghal.myskin"
REPO_VERSION = "1.1.0"
CURRENT_FILE = ROOT / "tools" / "current.json"
REPO_ZIP = ROOT / "repositories" / f"{REPO_ID}-{REPO_VERSION}.zip"
# Versioned packages kept per add-on (current one included), in addons/ and kodi/<id>/.
KEEP_VERSIONS = 3
SKIN_ID = "skin.myskin"
ADDON_DOWNLOADS = {
    SKIN_ID: ("skins", "MySkin_IPTV_v26_Lite.zip"),
    "plugin.video.movietv": ("addons", "plugin.video.movietv-*.zip"),
    "plugin.video.my.xtream": ("addons", "plugin.video.my.xtream-*.zip"),
    "service.subtitles.myopensubtitles": ("subtitles", "service.subtitles.myopensubtitles-*.zip"),
}
# Version 1.0.0 reads skins/addons.xml. That feed offers the repository update.
CATALOGS = {"kodi": (REPO_ID, *ADDON_DOWNLOADS), "skins": (REPO_ID, SKIN_ID)}
FILE_SOURCE_FOLDERS = {
    "addons": "Extensions vidéo et IPTV",
    "repositories": "Dépôts Kodi",
    "skins": "Thèmes",
    "subtitles": "Sous-titres",
    "modules": "Modules",
}


class Hrefs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.values.extend(value for name, value in attrs if name == "href" and value)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def same_text(old, new):
    """Text equality that ignores CRLF/LF differences (git may normalize them)."""
    return old.replace(b"\r\n", b"\n") == new.replace(b"\r\n", b"\n")


def write_if_changed(target, data, text=False):
    """Leave unchanged files untouched so their bytes and checksums stay stable."""
    if target.is_file():
        old = target.read_bytes()
        if old == data or (text and same_text(old, data)):
            return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return True


def version_key(version):
    """Numeric ordering for versions such as 0.4.59 or 3.0.10."""
    return tuple(int(part) if part.isdigit() else -1 for part in re.split(r"[.\-+~]", version))


def prune_versions(folder, addon_id, keep, protected):
    """Delete older versioned ZIPs (and kodi changelogs) beyond the newest ``keep``."""
    pattern = re.compile(re.escape(addon_id) + r"-([0-9][0-9A-Za-z.+~-]*)\.zip")
    packages = sorted(
        ((version_key(match.group(1)), path, match.group(1))
         for path in folder.glob(f"{addon_id}-*.zip")
         if (match := pattern.fullmatch(path.name))),
        key=lambda row: row[0], reverse=True,
    )
    kept = {version for _, _, version in packages[:keep]}
    removed = []
    for _, path, version in packages[keep:]:
        if path in protected:
            kept.add(version)
            continue
        path.unlink()
        removed.append(path)
    for changelog in folder.glob("changelog-*.txt"):
        version = changelog.name[len("changelog-"):-len(".txt")]
        if version not in kept:
            changelog.unlink()
            removed.append(changelog)
    return removed


def current_packages():
    """Read the current ZIP for each add-on from tools/current.json."""
    data = json.loads(CURRENT_FILE.read_text(encoding="utf-8"))
    packages = {}
    for addon_id, (folder, pattern) in ADDON_DOWNLOADS.items():
        relative = PurePosixPath(str(data.get(addon_id, "")))
        if (len(relative.parts) != 2 or relative.parts[0] != folder
                or not PurePosixPath(relative.name).match(pattern)):
            raise ValueError(f"Expected one current ZIP for {addon_id} in tools/current.json ({folder}/{pattern})")
        path = ROOT / folder / relative.name
        if not path.is_file():
            raise ValueError(f"Missing current ZIP for {addon_id}: {relative}")
        packages[addon_id] = path
    return packages


def file_source_packages(packages):
    sources = {folder: [] for folder in FILE_SOURCE_FOLDERS}
    for path in packages.values():
        sources[path.parent.name].append(path)
    sources["modules"].extend((ROOT / "modules").glob("*.zip"))
    sources["repositories"].extend(
        path for path in (ROOT / "repositories").glob("*.zip")
        if not path.name.startswith(f"{REPO_ID}-")
    )
    return {folder: sorted(paths) for folder, paths in sources.items()}


def write_file_source_indexes(packages):
    for folder, paths in file_source_packages(packages).items():
        title = FILE_SOURCE_FOLDERS[folder]
        # Kodi compares anchor text to the decoded relative href.
        rows = "\n".join(
            f'  <tr><td><a href="{quote(path.name)}">{escape(path.name)}</a></td></tr>'
            for path in paths
        )
        page = f'''<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow, noarchive">
  <title>{title} · Jeghal Kodi Add-ons</title>
</head>
<body>
<h1>{title}</h1>
<p><a href="../">Retour au dépôt</a></p>
<table aria-label="Fichiers ZIP">
{rows}
</table>
</body>
</html>
'''
        write_if_changed(ROOT / folder / "index.html", page.encode("utf-8"), text=True)


def write_repository_addon():
    manifest = f'''<?xml version="1.0" encoding="UTF-8"?>
<addon id="{REPO_ID}" name="Jeghal" version="{REPO_VERSION}" provider-name="Jeghal">
    <extension point="xbmc.addon.repository">
        <dir>
            <info>{BASE_URL}kodi/addons.xml</info>
            <checksum>{BASE_URL}kodi/addons.xml.sha256</checksum>
            <datadir zip="true">{BASE_URL}kodi/</datadir>
        </dir>
    </extension>
    <extension point="xbmc.addon.metadata">
        <summary lang="en_GB">Kodi add-ons by Jeghal</summary>
        <summary lang="fr_FR">Extensions Kodi de Jeghal</summary>
        <description lang="en_GB">Install MySkin, MovieTV, Codes IPTV and MyOpenSubtitles.</description>
        <platform>all</platform>
    </extension>
</addon>
'''
    entry_name = f"{REPO_ID}/addon.xml"
    if REPO_ZIP.is_file():
        # Recompressing identical content changes bytes with another zlib build.
        try:
            with zipfile.ZipFile(REPO_ZIP) as archive:
                if archive.namelist() == [entry_name] and archive.read(entry_name).decode("utf-8") == manifest:
                    return
        except (zipfile.BadZipFile, KeyError, UnicodeError):
            pass
    entry = zipfile.ZipInfo(entry_name)
    with zipfile.ZipFile(REPO_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(entry, manifest, compress_type=zipfile.ZIP_DEFLATED)


def publish_addon(archive_path, addon_id, destinations):
    copies = []
    with zipfile.ZipFile(archive_path) as archive:
        addon = ET.fromstring(archive.read(f"{addon_id}/addon.xml"))
        version = addon.get("version", "")
        if addon.get("id") != addon_id or not version or any(char in version for char in "/\\:"):
            raise ValueError(f"Invalid add-on identity in {archive_path.name}")
        assets = {}
        for node in addon.findall("extension[@point='xbmc.addon.metadata']/assets/*"):
            relative = PurePosixPath(node.text or "")
            if not relative.parts or relative.is_absolute() or ".." in relative.parts or any(char in str(relative) for char in "\\:"):
                raise ValueError(f"Invalid asset path in {archive_path.name}")
            assets[relative] = archive.read(f"{addon_id}/{relative}")
        changelog = f"{addon_id}/changelog.txt"
        if changelog in archive.namelist():
            assets[PurePosixPath(f"changelog-{version}.txt")] = archive.read(changelog)

    package_bytes = archive_path.read_bytes()
    for destination in destinations:
        folder = destination / addon_id
        package = folder / f"{addon_id}-{version}.zip"
        if package.resolve() != archive_path.resolve():
            write_if_changed(package, package_bytes)
        copies.append(package)
        for relative, data in assets.items():
            write_if_changed(folder / relative, data, text=relative.suffix.lower() in (".txt", ".md", ".xml"))
    return addon, copies


def main():
    packages = current_packages()
    write_repository_addon()
    packages[REPO_ID] = REPO_ZIP
    tracked = list(packages.values())
    manifests = {}
    for addon_id, path in packages.items():
        destinations = [ROOT / folder for folder, ids in CATALOGS.items() if addon_id in ids]
        manifests[addon_id], copies = publish_addon(path, addon_id, destinations)
        tracked.extend(copies)

    for folder, ids in CATALOGS.items():
        index = ET.Element("addons")
        index.extend(manifests[addon_id] for addon_id in ids)
        ET.indent(index, space="    ")
        path = ROOT / folder / "addons.xml"
        path.write_bytes(ET.tostring(index, encoding="utf-8", xml_declaration=True) + b"\n")
        path.with_suffix(".xml.sha256").write_text(digest(path) + "\n", encoding="ascii", newline="\n")

    removed = []
    for addon_id, path in packages.items():
        if addon_id == REPO_ID:
            continue
        folders = {path.parent} | {ROOT / folder / addon_id for folder, ids in CATALOGS.items() if addon_id in ids}
        for folder in folders:
            removed.extend(prune_versions(folder, addon_id, KEEP_VERSIONS, set(tracked)))

    sums_path = ROOT / "SHA256SUMS.txt"
    sums = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            checksum, relative = line.split(maxsplit=1)
            sums[relative] = checksum
    for path in removed:
        sums.pop(path.relative_to(ROOT).as_posix(), None)
    for path in tracked:
        sums[path.relative_to(ROOT).as_posix()] = digest(path)
    for relative in [name for name in sums if not (ROOT / name).is_file()]:
        del sums[relative]
    sums_path.write_text("".join(f"{sums[name]}  {name}\n" for name in sorted(sums)), encoding="utf-8", newline="\n")
    write_file_source_indexes(packages)


if __name__ == "__main__":
    main()
