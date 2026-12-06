# yt-dlpp

yt-dlpp is an independent fork of [yt-dlp](https://github.com/yt-dlp/yt-dlp), with additional site extractors built in. The existing Python module and command-line interface remain compatible with yt-dlp.

## Run from source

Use Python 3.11 or newer.

~~~sh
git clone https://github.com/bandusix/yt-dlpp.git
cd yt-dlpp
python3 -m yt_dlp --ignore-config --no-plugin-dirs --no-check-formats --simulate --list-formats "$VIDEO_URL"
~~~

Use a public video page as the input. Depending on the site, the extractor may return a public preview or trailer. Format listing does not download the video. For MilfFox, the default selection prefers 480p and retains the video page's Referer in the format headers.

## Update the fork

Run `git pull --ff-only` from this checkout to pick up changes to the fork. The [upstream sync workflow](.github/workflows/sync-upstream.yml) is scheduled daily at 04:17 Asia/Taipei and can be started manually in Actions. It checks the merge and tests the bundled extractors before updating `master`. Conflicts or failed checks require review on the fork.

Run the offline fork tests from the repository root:

~~~sh
YTDLP_NO_PLUGINS=1 python3 -m unittest discover -s test/fork_adapters
~~~
