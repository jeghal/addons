# Jeghal Kodi Add-ons

Kodi repository for MySkin, MovieTV, Codes IPTV and MyOpenSubtitles, plus manual downloads.

## Install from the Jeghal repository

1. In **Install from zip file**, choose [the Jeghal repository ZIP](repositories/repository.jeghal.myskin-1.1.0.zip). It is in the `repositories/` folder of the GitHub Pages file source.
2. Open **Install from repository > Jeghal** and choose the add-on.

If you already installed **Jeghal - MySkin 1.0.0**, check for updates in Kodi. Version 1.1.0 uses the same repository ID and adds the other Jeghal add-ons.

After changing the current manual ZIP linked in a category's `index.html`, run `python tools/publish_jeghal_repository.py` to refresh the Kodi catalog and checksums. The script keeps the three most recent versions of each add-on and leaves unchanged files untouched.

## Available packages

| Add-on | Version | Download | SHA-256 |
| --- | --- | --- | --- |
| MovieTV | 0.6.6 | [`plugin.video.movietv-0.6.6.zip`](addons/plugin.video.movietv-0.6.6.zip) | `19e63b8a...` |
| Codes IPTV | 3.0.7 | [`plugin.video.my.xtream-3.0.7.zip`](addons/plugin.video.my.xtream-3.0.7.zip) | `5bacc03a...` |
| MySkin IPTV v26 Lite | 4.0.0 | [`MySkin_IPTV_v26_Lite.zip`](skins/MySkin_IPTV_v26_Lite.zip) | `96db93a2...` |
| MyOpenSubtitles | 1.2.0 | [`service.subtitles.myopensubtitles-1.2.0.zip`](subtitles/service.subtitles.myopensubtitles-1.2.0.zip) | `c54e9ba4...` |
| ResolveURL | 5.1.214 | [`script.module.resolveurl-5.1.214.zip`](modules/script.module.resolveurl-5.1.214.zip) | `57134207...` |
| Dépôt ResolveURL pour MovieTV | 1.0.0 | [`repository.movietv.resolveurl-1.0.0.zip`](repositories/repository.movietv.resolveurl-1.0.0.zip) | `8de03d95...` |
| Repository vStream | 0.0.6 | [`repository.vstream-0.0.6.zip`](repositories/repository.vstream-0.0.6.zip) | `4339c88c...` |

The download pages list the current version. The three most recent versions of each add-on are kept for rollback and remain available by direct link; older ZIPs are removed when a new version is published. SHA-256 hashes for all retained packages are listed below. ZIP files are grouped in `addons/`, `skins/`, `subtitles/`, `modules/` and `repositories/`.

## Manual installation

1. Download the required ZIP without extracting it.
2. In Kodi, open **Settings > Add-ons > Install from zip file** and enable *Unknown sources* if required.
3. Select the downloaded ZIP and wait for the installation notification.
4. For Codes IPTV, configure the provider URL, username, and password in the add-on settings.
5. For MyOpenSubtitles, configure your OpenSubtitles.com credentials or SubDL token.
6. For MySkin IPTV, select the skin when Kodi prompts you after installation.

Codes IPTV requires Kodi with Python 3 support (Kodi 19 Matrix or newer). If the provider URL uses plain HTTP,
account credentials are not encrypted in transit. The optional external Arabic translation sends content descriptions
to an unofficial Google Translate endpoint and can be disabled in the settings.

## MovieTV dependencies

MovieTV includes a read-only token for the TMDB guide. You can use your own TMDB API Read Access Token in MovieTV settings.

| Component | When MovieTV uses it | Installation |
| --- | --- | --- |
| Beautiful Soup 4 | Required to read provider pages | Kodi installs the module from its official repository when needed. [Kodi add-on page](https://kodi.tv/addons/omega/script.module.beautifulsoup4/) |
| ResolveURL | Optional for supported external video hosts | Use **Install or enable ResolveURL** in MovieTV, install [ResolveURL 5.1.214](modules/script.module.resolveurl-5.1.214.zip) manually, or install the [ResolveURL repository ZIP](repositories/repository.movietv.resolveurl-1.0.0.zip) and install ResolveURL from that repository in Kodi. [Source code](https://github.com/Gujal00/ResolveURL), [GPL v2](licenses/ResolveURL-GPL-2.0.txt) and [GPL v3](licenses/ResolveURL-GPL-3.0.txt). Kodi resolves the required modules `six`, `kodi-six` and `pyqrcode` from enabled repositories. |
| InputStream Adaptive | Bilibili streams with separate video and audio outside LG webOS | Install from the Kodi repository when MovieTV prompts. Kodi selects the compatible build for the device. [Official project](https://github.com/xbmc/inputstream.adaptive) |
| yt-dlp | Bilibili playback outside LG webOS | Install the external executable and make it available on Kodi's `PATH`. [Official installation guide](https://github.com/yt-dlp/yt-dlp#installation) |

MovieTV uses Kodi's built-in Python 3 support. On LG webOS, the Bilibili playback path uses the provider's direct MP4 when available.

Install the optional [ResolveURL repository ZIP](repositories/repository.movietv.resolveurl-1.0.0.zip) to let Kodi read the official upstream ResolveURL index.

## Integrity verification

SHA-256 hashes for every ZIP are published in [`SHA256SUMS.txt`](SHA256SUMS.txt).

- **Linux / macOS**:
  ```bash
  sha256sum -c SHA256SUMS.txt
  ```

- **Windows PowerShell**:
  ```powershell
  Get-Content SHA256SUMS.txt | ForEach-Object {
      $expected, $file = $_ -split ' +', 2
      $actual = (Get-FileHash -Algorithm SHA256 $file).Hash.ToLowerInvariant()
      if ($actual -eq $expected) { "$file`: OK" } else { "$file`: MISMATCH" }
  }
  ```

## Current releases

### MovieTV 0.6.6

- Sends a browser User-Agent to provider pages and discovery manifests, reducing HTTP 403 and challenge pages.
- Follows redirects between a provider's known domains on the first request and promotes the working domain.
- Connects provider pages, discovery manifests and Bilibili only to the public addresses that were checked.
- Adds settings for background provider monitoring and for the number of automatic playback attempts (1–8).
- Locks favourites and viewing progress during updates; reads service settings every 10 seconds instead of every second.
- TMDB upcoming series now lists shows that start after today; status search checks use a title from the recent page.

### MovieTV 0.6.5 — historical notes

- Keeps the query, provider and result ranking when opening the next page from global search.
- Gives one clear message when a limited search of recent additions finds nothing.
- Opens per-provider check details from a compact status row. Details include the catalog, search, active domain and HTTP codes when available.
- Asks before clearing all playback history.

### MovieTV 0.6.4 — historical notes

- Reads up to four pages per configured discovery source, using its optional `next` field and detecting repeated pages.
- Checks candidates' home pages if their recent catalog is missing or unreadable.
- Distinguishes overall diagnostic timeouts from connection errors.
- Drops authentication headers when the video probe changes origin and connects to a validated public address.
- Serializes playback history changes so clearing the history remains effective during a concurrent save.
- When RoyalDrama's search returns HTTP 403, MovieTV also searches the public recent movies and series pages and removes duplicate results.

### MovieTV 0.4.59 — historical notes (2026-12-04)

- The public ZIP includes the TMDB read-only token.
- Provider checks distinguish possible domain changes, network errors, access limits, and unreadable pages.
- Laroza verifies and remembers permanent domain changes. Saved links keep working across verified changes.
- The RoyalDrama status displays HTTP 403 before the note about recent items.

### Codes IPTV 3.0.7 — 2026-12-11

- Fixes the catalog refresh entry leaving Kodi waiting, and always answers Kodi's resolver when playback fails.
- Looks up the next episode when an episode ends instead of before playback starts; caches series details for 15 minutes.
- Saves resume points every minute; stopping after 92% counts as watched.
- Explains empty listings (timeout, refused account, network, invalid response) and does not cache them.
- Browser User-Agent (configurable) and a live format setting (ts or m3u8).
- External Arabic translation is off by default for new installations.

### Codes IPTV 3.0.6 — historical notes (2026-12-04)

- Saves the previous video's resume position when switching titles.
- Defaults to HTTPS for provider addresses entered without a scheme and warns when plain HTTP is used.
- Rejects invalid catalog responses before caching and fixes next-episode playback for short credentials.

### Codes IPTV 3.0.3 — historical notes (2026-11-05)

- Ma sélection: public TMDb list with movies and series, loaded on demand.
- French interface and stock Kodi icons for the main menu.
- Improved IPTV matching for provider tags and localized subtitles (Ghosts 2021).
- Original and French title matching, with cached TMDb names and deduplicated results.
- Full-catalog warmup no longer starts automatically; search and manual refresh remain available.
- Automated checks: 87 passed, 8 legacy comparisons skipped, no failures. User tested in Kodi.
- No longer distributed (only the three most recent versions are kept).

### MySkin IPTV v26 Lite 4.0.0 — revised 2026-12-04

- Extensions is first in the home sidebar.
- Lightweight IPTV-oriented Kodi skin.
- Two-column TV group grid with French names, category-count badges and static cyan focus.
- Matching static cards for search and Guide cinéma (Explorer TMDb / Ma sélection); data loads only on click. Clicking Rechercher opens global IPTV search; Right opens the search cards.
- Fixed opaque focus overlay: shared library/browser focus now uses four thin cyan edges.
- Local history progress, empty states, per-widget position memory, cyan library focus and direct Guide cinéma access.
- French home labels, short shortcuts, larger history posters, fixed cyan focus and separate confirmed history-clear button. Categories sit below the clock; sidebar geometry unchanged. Same package name and version.
- Kodi add-on ID: `skin.myskin`.

### MyOpenSubtitles 1.2.0 — revised 2026-11-05

- Expired OpenSubtitles sessions renew once on HTTP 401, with a bounded retry.
- SubDL season packs select the requested episode; ambiguous files require a manual choice.
- Provider language tags and duplicate release years are removed from subtitle search titles.
- SubDL unmatched-title responses are treated as empty results, not service failures.
- Each distinct OpenSubtitles file is selectable; provider errors preserve other results.
- Kodi requests always finish, including failed downloads and cancelled selection.
- Automated tests: 42 passed. Two live search checks succeeded; download/login renewal tested offline.
- Same version and package names; clean Python 3 ZIP without compiled bytecode.

