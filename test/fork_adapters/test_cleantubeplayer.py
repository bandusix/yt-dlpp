import base64
import unittest
import urllib.parse
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.cleantubeplayer import TwelveMilfIE
from yt_dlp.networking.exceptions import HTTPError
from yt_dlp.utils import ExtractorError

FOLDER = 'c94141a6-9bcd-43aa-8280-7d745e732530'
TOKEN = 'token=fixture&#038;token_path=%2F{folder}%2F&#038;expires={expires}'
FRESH, EXPIRED = 4102444800, 1762136460


def player_iframe(domain, post_id, sources, expires):
    tag = '<video id="wpst-video" class="video-js">' + ''.join(
        f'<source src="https://{host}/{folder}/play_{name}.mp4?{TOKEN.format(folder=folder, expires=expires)}" '
        f'label="{label}" type="video/mp4" />'
        for host, folder, name, label in sources) + '</video>'
    query = urllib.parse.urlencode({'post_id': post_id, 'type': 'video', 'tag': tag})
    encoded = base64.b64encode(query.encode()).decode()
    return (f'<iframe src="https://www.{domain}/wp-content/plugins/clean-tube-player/public/player-x.php?q={encoded}" '
            'frameborder="0" allowfullscreen></iframe>')


def post_page(domain, post_id='46101', sources=None, json_ld=True, expires=FRESH):
    stream = f'stream.{domain}'
    sources = sources or [
        (stream, FOLDER, '360p', '360p'), (stream, FOLDER, '720p', '4k'), (stream, FOLDER, '720p', '720p')]
    schema = (
        '<script type="application/ld+json">{"@context":"https://schema.org","@type":"VideoObject",'
        f'"name":"Fixture from JSON-LD","duration":"P0DT0H7M24S","contentUrl":"https://{stream}/{FOLDER}/play_720p.mp4"}}'
        '</script>') if json_ld else ''
    return f'''<!DOCTYPE html><html><head>
<meta property="og:title" content="Fixture post" />
{schema}
</head>
<body class="wp-singular post-template-default single single-post postid-{post_id} single-format-standard">
<article id="post-{post_id}" itemscope itemtype="https://schema.org/VideoObject">
<meta itemprop="duration" content="P0DT0H20M45S" />
<meta itemprop="thumbnailUrl" content="https://www.{domain}/video-images/{FOLDER}/poster.jpg" />
<meta itemprop="contentURL" content="https://{stream}/{FOLDER}/play_720p.mp4?{TOKEN.format(folder=FOLDER, expires=expires)}" />
{player_iframe(domain, post_id, sources, expires)}
</article>
</body></html>'''


TIME_ZONE_PROBE = '''<!doctype html><html><head><title>Loading</title>
<script>location.replace(location.href);</script>
<noscript><meta http-equiv="refresh" content="0;url=?tm_tz_skip=1"></noscript></head><body>Loading</body></html>'''


class CleanTubePlayerTests(unittest.TestCase):
    def extract(self, ie, url, pages):
        with YoutubeDL({'quiet': True, 'no_warnings': True}, auto_init=False) as downloader:
            extractor = ie(downloader)
            with (
                patch.object(extractor, '_download_webpage_handle', side_effect=pages) as download,
                patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
            ):
                return extractor.extract(url), download

    def test_tracking_link_requests_the_post_and_uses_file_heights(self):
        landing = 'https://www.12milf.com/wild-ride-fixture/'
        result, download = self.extract(
            TwelveMilfIE,
            'https://www.12milf.com/video-click.php?country=ga&video=wild-ride-fixture&utm_source=pbwm',
            [(post_page('12milf.com'), SimpleNamespace(url=landing))])
        self.assertEqual(download.call_args.args[0], landing)
        self.assertEqual(result['id'], '46101')
        self.assertEqual(result['display_id'], 'wild-ride-fixture')
        self.assertEqual(result['title'], 'Fixture post')
        self.assertEqual(result['duration'], 444)
        self.assertEqual(result['age_limit'], 18)
        self.assertEqual(result['http_headers'], {'Referer': landing})
        self.assertEqual(sorted((fmt['format_id'], fmt['height']) for fmt in result['formats']),
                         [('360p', 360), ('720p', 720)])
        self.assertTrue(all(fmt['url'].startswith(f'https://stream.12milf.com/{FOLDER}/play_')
                            and '&expires=' in fmt['url'] for fmt in result['formats']))

    def test_time_zone_probe_falls_back_to_the_no_script_post(self):
        page = 'https://www.12milf.com/vacation-fixture/'
        result, download = self.extract(
            TwelveMilfIE, page, [
                (TIME_ZONE_PROBE, SimpleNamespace(url=page)),
                (post_page('12milf.com', '108649', json_ld=False), SimpleNamespace(url=page + '?tm_tz_skip=1')),
            ])
        self.assertEqual(download.call_count, 2)
        self.assertEqual(download.call_args.kwargs['query'], {'tm_tz_skip': '1'})
        self.assertEqual(result['id'], '108649')
        self.assertEqual(result['duration'], 1245)
        self.assertEqual(result['thumbnail'], f'https://www.12milf.com/video-images/{FOLDER}/poster.jpg')
        self.assertEqual(result['http_headers']['Referer'], page + '?tm_tz_skip=1')

    def test_stale_cached_post_with_expired_links_is_reported(self):
        page = 'https://www.12milf.com/wild-ride-fixture/'
        with self.assertRaisesRegex(ExtractorError, 'old cached copy of this post'):
            self.extract(TwelveMilfIE, page, [(post_page('12milf.com', expires=EXPIRED), SimpleNamespace(url=page))])

    def test_rejects_redirect_to_another_post_or_site(self):
        requested = 'https://www.12milf.com/video-click.php?video=wild-ride-fixture'
        for landing in ('https://www.12milf.com/other-post/',
                        'https://www.pornstarfreecams.com/wild-ride-fixture/',
                        'http://www.12milf.com/wild-ride-fixture/'):
            with self.subTest(landing=landing):
                with self.assertRaisesRegex(ExtractorError, 'did not reach the requested public video'):
                    self.extract(TwelveMilfIE, requested, [(post_page('12milf.com'), SimpleNamespace(url=landing))])

    def test_rejects_foreign_hosts_other_posts_and_mixed_folders(self):
        page = 'https://www.12milf.com/wild-ride-fixture/'
        other = '00000000-0000-0000-0000-000000000000'
        cases = (
            ([('stream.example.invalid', FOLDER, '720p', '720p')], 'did not declare a supported public video source'),
            ([('stream.12milf.com', FOLDER, '720p', '720p'), ('stream.12milf.com', other, '480p', '480p')],
             'do not match this video'),
            ([('stream.12milf.com', other, '720p', '720p')], 'do not match this video'),
        )
        for sources, message in cases:
            with self.subTest(sources=sources):
                html = post_page('12milf.com', sources=sources)
                if 'example.invalid' in sources[0][0]:
                    html = html.replace('itemprop="contentURL"', 'itemprop="unused"')
                with self.assertRaisesRegex(ExtractorError, message):
                    self.extract(TwelveMilfIE, page, [(html, SimpleNamespace(url=page))])
        html = post_page('12milf.com').replace('postid-46101', 'postid-46102')
        with self.assertRaisesRegex(ExtractorError, 'belongs to a different video'):
            self.extract(TwelveMilfIE, page, [(html, SimpleNamespace(url=page))])
        with self.assertRaisesRegex(ExtractorError, 'not a public video post'):
            self.extract(TwelveMilfIE, page, [('<html><body class="page">Contact</body></html>', SimpleNamespace(url=page))])

    def test_rate_limit_is_reported_without_retrying(self):
        page = 'https://www.12milf.com/wild-ride-fixture/'
        error = ExtractorError('HTTP Error 429', cause=HTTPError(SimpleNamespace(
            status=429, reason='Too Many Requests', headers={}, url=page, close=lambda: None)))
        with self.assertRaisesRegex(ExtractorError, 'rate limiting requests'):
            self.extract(TwelveMilfIE, page, error)

    def test_url_patterns(self):
        self.assertTrue(TwelveMilfIE.suitable(
            'https://www.12milf.com/video-click.php?country=ga&video=wild-ride&utm_source=pbwm&utm_campaign=int-buy'))
        self.assertTrue(TwelveMilfIE.suitable('https://12milf.com/wild-ride/'))
        self.assertFalse(TwelveMilfIE.suitable('https://www.pornstarfreecams.com/wild-ride/'))
        self.assertFalse(TwelveMilfIE.suitable('https://www.12milf.com/video-click.php?country=ga'))
        self.assertFalse(TwelveMilfIE.suitable('https://www.12milf.com/category/amateur/'))
        self.assertEqual(TwelveMilfIE._match_id('https://www.12milf.com/video-click.php?country=ga&video=a-b&x=1'), 'a-b')


if __name__ == '__main__':
    unittest.main()
