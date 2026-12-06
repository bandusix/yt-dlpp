# yt-dlpp Changelog

This changelog tracks changes shipped in yt-dlpp. [Fork extractor domains](FORK-SUPPORTED-SITES.md) · [Upstream changelog](Changelog.md)

## Unreleased

### Added

- Public video extraction for 12Milf, including tracked `video-click.php` links.

### Verification

- 12Milf passed `-j`, a media check, and an ffprobe duration check on the sample link that previously failed and on two other posts. Each selected 720p file probed at its declared length.
- 12Milf signs its media links for about a minute, so download right after extraction instead of reusing `-g` output later.
- The site limits requests per IP. The extractor reports HTTP 429 without retrying, and it reports an old cached copy of a post whose links have expired instead of returning those links.

## [2026.12.06.1622](https://github.com/bandusix/yt-dlpp/releases/tag/yt-dlpp-2026.12.06.1622-b7b7e10f)

### Added

- Linux ARM64 (aarch64) executable, `yt-dlpp_linux_arm64`, built on manylinux2014 like the x86-64 build.

Extractors are unchanged from 2026.12.06.1535.

Published executables for Windows x86-64, Linux x86-64, Linux ARM64, macOS Apple silicon, and macOS Intel, with SHA-256 checksums. [Release commit](https://github.com/bandusix/yt-dlpp/commit/b7b7e10f63303007faaedce428536e4531fef5f6)

## [2026.12.06.1535](https://github.com/bandusix/yt-dlpp/releases/tag/yt-dlpp-2026.12.06.1535-51c0c264)

### Added

- Public video extraction for AbXXX, Around, JuicyVid, and Letsporn.
- Public trailers for FapHouse and LoyalFans, and public scene previews for Twistys.

### Verification

- Every new extractor passed `-j` and a media check on the sample URLs that previously failed. The check fetched the first 2 KiB of the selected format and confirmed an MP4 header or an HLS playlist. Full playback was outside the test scope.
- Around reports an error for videos whose files are hosted on `analdin.com`, which serves a Cloudflare challenge.
- LoyalFans checks the site's regional age-verification endpoint and stops where the site requires verification.

Published executables for Windows x86-64, Linux x86-64, macOS Apple silicon, and macOS Intel, with SHA-256 checksums. [Release commit](https://github.com/bandusix/yt-dlpp/commit/51c0c2646c8fdb9b73a404de3347434855c8aed6)

## [2026.12.06.1331](https://github.com/bandusix/yt-dlpp/releases/tag/yt-dlpp-2026.12.06.1331-d0abb68f)

### Added

- Public video extraction for VipTube, TubeOn, StiefMutter, and Itsrealamateurs.
- Public trailers for MissMalorieSwitch and RickysRoom.
- Public MP4 previews for XMILF and BDSMX.

### Fixed

- DrTuber uses the current player configuration and accepts `drtvid.com` links.
- PornoXO supports the current `/videos/` URLs on `pornoxo.com` and `pxohub.com`.
- ZBPorn accepts `zbgalleries.com` links that redirect to the same video.

### Verification

- A sample passed `-g` and a media endpoint check on 16 of 32 reviewed sites. The checks used MP4 HEAD requests or HLS playlists. Full playback was outside the test scope.
- MilfFox retained its 480p default and the original page Referer. ReflectiveDesire returned a public teaser.

Published executables for Windows x86-64, Linux x86-64, macOS Apple silicon, and macOS Intel, with SHA-256 checksums. [Release commit](https://github.com/bandusix/yt-dlpp/commit/d0abb68f11bd0e89a2a59352a34cd7efe24ea631)
