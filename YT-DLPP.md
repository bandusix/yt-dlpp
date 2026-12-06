# yt-dlpp guide

## Verify a release download

Download `SHA2-256SUMS` alongside the executable. Calculate the file's SHA-256 hash and compare it with the line for that filename. Use the command for your platform and substitute your downloaded filename if it differs from the example. [Latest release](https://github.com/bandusix/yt-dlpp/releases/latest)

| Platform | Command |
| --- | --- |
| Linux | `sha256sum yt-dlpp_linux_x86_64` |
| macOS | `shasum -a 256 yt-dlpp_macos_arm64` |
| Windows PowerShell | `Get-FileHash .\yt-dlpp_windows_x86_64.exe -Algorithm SHA256` |

## Run from source

Use Python 3.11 or newer. Run these commands from a terminal.

```sh
git clone https://github.com/bandusix/yt-dlpp.git
cd yt-dlpp
python3 -m yt_dlp --version
python3 -m yt_dlp --ignore-config --no-plugin-dirs --simulate --list-formats 'PUBLIC_VIDEO_URL'
```

Use a direct URL for a public video or scene page. Some extractors expose a trailer or guest preview. MilfFox prefers 480p by default and includes the video page's Referer in the format metadata. Selecting a different format is supported through the standard `-f` option. [Fork extractors](FORK-SUPPORTED-SITES.md) · [Upstream format options](https://github.com/yt-dlp/yt-dlp#format-selection)

To update a source checkout, run `git pull --ff-only` from the repository root. To update a binary, replace your local executable with the asset for your platform. [Latest release](https://github.com/bandusix/yt-dlpp/releases/latest)

## Test the bundled extractors

Run the offline fork tests from the repository root.

```sh
YTDLP_NO_PLUGINS=1 python3 -m unittest discover -s test/fork_adapters
```

GitHub Actions checks upstream changes daily at 04:17 Asia/Taipei. The automated release requires new upstream changes, passing tests, and successful builds. [Workflow runs](https://github.com/bandusix/yt-dlpp/actions)
