# yt-dlpp Changelog

This changelog tracks changes shipped in yt-dlpp. For the sites each extractor covers, see [Fork extractor domains](FORK-SUPPORTED-SITES.md). [Upstream changelog](Changelog.md)

## [2026.12.07.0155](https://github.com/bandusix/yt-dlpp/releases/tag/yt-dlpp-2026.12.07.0155-4ad5738d)

### Added

- Public video extraction for one more site, including its tracked links.

### Verification

- The new extractor passed `-j`, a media check, and an ffprobe duration check on the sample link that previously failed and on two other posts. Each selected file probed at its declared length.
- The site signs its media links for about a minute, so download right after extraction instead of reusing `-g` output later.
- The site limits requests per IP. The extractor reports HTTP 429 without retrying, and it reports an old cached copy of a post whose links have expired instead of returning those links.

### Maintenance

- Fork code passes the inherited upstream code, test, and workflow checks. Extractor behavior is unchanged.

Published executables for Windows x86-64, Linux x86-64, Linux ARM64, macOS Apple silicon, and macOS Intel, with SHA-256 checksums. [Release commit](https://github.com/bandusix/yt-dlpp/commit/4ad5738dc82f696afc6425810c86d40595e239eb)

## [2026.12.06.1622](https://github.com/bandusix/yt-dlpp/releases/tag/yt-dlpp-2026.12.06.1622-b7b7e10f)

### Added

- Linux ARM64 (aarch64) executable, `yt-dlpp_linux_arm64`, built on manylinux2014 like the x86-64 build.

Extractors are unchanged from 2026.12.06.1535.

Published executables for Windows x86-64, Linux x86-64, Linux ARM64, macOS Apple silicon, and macOS Intel, with SHA-256 checksums. [Release commit](https://github.com/bandusix/yt-dlpp/commit/b7b7e10f63303007faaedce428536e4531fef5f6)

## [2026.12.06.1535](https://github.com/bandusix/yt-dlpp/releases/tag/yt-dlpp-2026.12.06.1535-51c0c264)

### Added

- Public video extraction for four more sites.
- Public trailers for two sites and public scene previews for one site.

### Verification

- Every new extractor passed `-j` and a media check on the sample URLs that previously failed. The check fetched the first 2 KiB of the selected format and confirmed an MP4 header or an HLS playlist. Full playback was outside the test scope.
- One extractor reports an error for videos whose files are hosted on a third-party server that serves a Cloudflare challenge.
- One extractor checks the site's regional age-verification endpoint and stops where the site requires verification.

Published executables for Windows x86-64, Linux x86-64, macOS Apple silicon, and macOS Intel, with SHA-256 checksums. [Release commit](https://github.com/bandusix/yt-dlpp/commit/51c0c2646c8fdb9b73a404de3347434855c8aed6)

## [2026.12.06.1331](https://github.com/bandusix/yt-dlpp/releases/tag/yt-dlpp-2026.12.06.1331-d0abb68f)

### Added

- Public video extraction for four more sites.
- Public trailers for two sites.
- Public MP4 previews for two sites.

### Fixed

- One inherited extractor uses its site's current player configuration and accepts the site's redirect host.
- One site is supported again on its current `/videos/` URLs and an alternate host.
- One extractor accepts links from an alternate host that redirect to the same video.

### Verification

- A sample passed `-g` and a media endpoint check on 16 of 32 reviewed sites. The checks used MP4 HEAD requests or HLS playlists. Full playback was outside the test scope.
- One extractor kept its 480p default and the original page Referer. Another returned a public teaser.

Published executables for Windows x86-64, Linux x86-64, macOS Apple silicon, and macOS Intel, with SHA-256 checksums. [Release commit](https://github.com/bandusix/yt-dlpp/commit/d0abb68f11bd0e89a2a59352a34cd7efe24ea631)
