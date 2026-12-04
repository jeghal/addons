"""Refresh the MySkin Kodi repository from the current manual ZIP."""

import hashlib
import shutil
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://jeghal.github.io/addons/skins/'
SKIN_ID = 'skin.myskin'
REPO_ID = 'repository.jeghal.myskin'
REPO_VERSION = '1.0.0'
SKIN_ZIP = ROOT / 'skins' / 'MySkin_IPTV_v26_Lite.zip'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_repository_addon(path):
    manifest = f'''<?xml version="1.0" encoding="UTF-8"?>
<addon id="{REPO_ID}" name="Jeghal - MySkin" version="{REPO_VERSION}" provider-name="Jeghal">
    <extension point="xbmc.addon.repository">
        <dir>
            <info>{BASE_URL}addons.xml</info>
            <checksum>{BASE_URL}addons.xml.sha256</checksum>
            <datadir zip="true">{BASE_URL}</datadir>
        </dir>
    </extension>
    <extension point="xbmc.addon.metadata">
        <summary lang="en_GB">Install MySkin IPTV from GitHub Pages</summary>
        <summary lang="fr_FR">Installer MySkin IPTV depuis GitHub Pages</summary>
        <description lang="en_GB">Kodi repository for MySkin IPTV v26 Lite.</description>
        <platform>all</platform>
    </extension>
</addon>
'''
    entry = zipfile.ZipInfo(f'{REPO_ID}/addon.xml', (2026, 12, 4, 0, 0, 0))
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(entry, manifest, compress_type=zipfile.ZIP_DEFLATED)


def main():
    datadir = ROOT / 'skins'
    skin_dir = datadir / SKIN_ID
    with zipfile.ZipFile(SKIN_ZIP) as archive:
        addon = ET.fromstring(archive.read(f'{SKIN_ID}/addon.xml'))
        assert addon.get('id') == SKIN_ID
        version = addon.attrib['version']
        assets = addon.find("extension[@point='xbmc.addon.metadata']/assets")
        for asset in assets:
            target = skin_dir / asset.text
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(f'{SKIN_ID}/{asset.text}'))
        (skin_dir / f'changelog-{version}.txt').write_bytes(archive.read(f'{SKIN_ID}/changelog.txt'))

    app_zip = skin_dir / f'{SKIN_ID}-{version}.zip'
    shutil.copyfile(SKIN_ZIP, app_zip)
    repo_zip = ROOT / 'repositories' / f'{REPO_ID}-{REPO_VERSION}.zip'
    write_repository_addon(repo_zip)

    index = ET.Element('addons')
    index.append(addon)
    ET.indent(index, space='    ')
    index_path = datadir / 'addons.xml'
    index_path.write_bytes(ET.tostring(index, encoding='utf-8', xml_declaration=True) + b'\n')
    index_path.with_suffix('.xml.sha256').write_text(digest(index_path) + '\n', encoding='ascii', newline='\n')

    sums_path = ROOT / 'SHA256SUMS.txt'
    sums = {}
    for line in sums_path.read_text(encoding='utf-8').splitlines():
        if line.strip():
            checksum, relative = line.split(maxsplit=1)
            sums[relative] = checksum
    for path in (SKIN_ZIP, app_zip, repo_zip):
        sums[path.relative_to(ROOT).as_posix()] = digest(path)
    sums_path.write_text(''.join(f'{sums[name]}  {name}\n' for name in sorted(sums)), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
