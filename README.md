# yt-dlpp

<img src=".github/yt-dlpp-icon.png" alt="yt-dlpp icon" width="96">

yt-dlpp is an independent fork of yt-dlp with additional extractors built in. It uses the same command-line options and Python module as upstream. [Upstream project](https://github.com/yt-dlp/yt-dlp)

## Install

Download the executable for your platform. Each release includes platform assets and `SHA2-256SUMS`. [Latest release](https://github.com/bandusix/yt-dlpp/releases/latest)

| Platform | File |
| --- | --- |
| Linux (x86-64) | `yt-dlpp_linux_x86_64` |
| Linux (ARM64 / aarch64) | `yt-dlpp_linux_arm64` |
| macOS (Apple silicon) | `yt-dlpp_macos_arm64` |
| macOS (Intel) | `yt-dlpp_macos_x86_64` |
| Windows (x86-64) | `yt-dlpp_windows_x86_64.exe` |

On Linux and macOS, make the downloaded binary executable with `chmod +x`. This Linux example lists formats for a video page without downloading the video. On ARM64 Linux, use `yt-dlpp_linux_arm64` instead.

```sh
chmod +x ./yt-dlpp_linux_x86_64
./yt-dlpp_linux_x86_64 --simulate --list-formats 'PUBLIC_VIDEO_URL'
```

In Windows PowerShell, run the executable from the download directory.

```powershell
.\yt-dlpp_windows_x86_64.exe --simulate --list-formats 'PUBLIC_VIDEO_URL'
```

For source installation, checksum verification, and offline tests, see the [fork guide](YT-DLPP.md).

## Supported sites

- **yt-dlp** includes the [upstream supported-sites list](supportedsites.md).
- **yt-dlpp** includes the upstream extractors, repairs DrTuber, and adds [45 bundled extractors matching 109 domains and aliases](FORK-SUPPORTED-SITES.md).
- **Latest additions** (2026.12.06.1535): public video for AbXXX, Around, JuicyVid and Letsporn; public trailers or previews for FapHouse, LoyalFans and Twistys. [Fork changelog](FORK-CHANGELOG.md)

Some fork extractors return a public trailer or guest preview. Format listing and `-g` check extraction. Playback depends on the media server, which may require a Referer or return a URL that expires.

## Updates

For future binary updates, download the matching file from the latest release and replace your local copy. GitHub Actions checks for upstream changes daily at 04:17 Asia/Taipei. An automated release requires new upstream changes, passing tests, and successful builds. [Fork changelog](FORK-CHANGELOG.md) · [Releases](https://github.com/bandusix/yt-dlpp/releases) · [Actions](https://github.com/bandusix/yt-dlpp/actions)

The software follows the upstream license. [License](LICENSE)
