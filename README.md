# Personal Kodi repository

Private-use Kodi repository. Packages are not listed on any public page.

## Publishing

1. Copy the new add-on ZIP into its folder (`addons/`, `skins/` or `subtitles/`).
2. Set its path in `tools/current.json`.
3. Run `python tools/publish_jeghal_repository.py`, then `python tools/validate_distribution.py`.

The publish script refreshes the Kodi catalog in `kodi/`, keeps the three most recent
versions of each add-on, removes older ones, and leaves unchanged files untouched.
SHA-256 values for every ZIP are in `SHA256SUMS.txt`.

## Third-party packages

ResolveURL (`modules/`, `repositories/repository.movietv.resolveurl-*.zip`) is redistributed
unchanged under the GPL; see `licenses/` and the upstream source at
https://github.com/Gujal00/ResolveURL.
