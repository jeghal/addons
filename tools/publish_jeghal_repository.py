"""Build Jeghal's Kodi catalog from the current manual downloads."""

import hashlib
import shutil
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://jeghal.github.io/addons/"
REPO_ID = "repository.jeghal.myskin"
REPO_VERSION = "1.1.0"
REPO_ZIP = ROOT / "repositories" / f"{REPO_ID}-{REPO_VERSION}.zip"
SKIN_ID = "skin.myskin"
ADDON_DOWNLOADS = {
    SKIN_ID: ("skins", "MySkin_IPTV_v26_Lite.zip"),
    "plugin.video.movietv": ("addons", "plugin.video.movietv-*.zip"),
    "plugin.video.my.xtream": ("addons", "plugin.video.my.xtream-*.zip"),
    "service.subtitles.myopensubtitles": ("subtitles", "service.subtitles.myopensubtitles-*.zip"),
}
# Version 1.0.0 reads skins/addons.xml. That feed offers the repository update.
CATALOGS = {"kodi": (REPO_ID, *ADDON_DOWNLOADS), "skins": (REPO_ID, SKIN_ID)}


class Hrefs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.values = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.values.extend(value for name, value in attrs if name == "href" and value)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current_packages():
    packages = {}
    for addon_id, (folder, pattern) in ADDON_DOWNLOADS.items():
        directory = ROOT / folder
        parser = Hrefs()
        parser.feed((directory / "index.html").read_text(encoding="utf-8"))
        names = {link for link in parser.values if PurePosixPath(link).name == link and PurePosixPath(link).match(pattern)}
        if len(names) != 1:
            raise ValueError(f"Expected one current ZIP for {addon_id} in {folder}/index.html")
        packages[addon_id] = directory / names.pop()
    return packages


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
    entry = zipfile.ZipInfo(f"{REPO_ID}/addon.xml")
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

    for destination in destinations:
        folder = destination / addon_id
        folder.mkdir(parents=True, exist_ok=True)
        package = folder / f"{addon_id}-{version}.zip"
        shutil.copyfile(archive_path, package)
        copies.append(package)
        for relative, data in assets.items():
            target = folder / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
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

    sums_path = ROOT / "SHA256SUMS.txt"
    sums = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            checksum, relative = line.split(maxsplit=1)
            sums[relative] = checksum
    for path in tracked:
        sums[path.relative_to(ROOT).as_posix()] = digest(path)
    sums_path.write_text("".join(f"{sums[name]}  {name}\n" for name in sorted(sums)), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
