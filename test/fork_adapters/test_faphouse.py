import html
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.faphouse import FapHouseIE
from yt_dlp.utils import ExtractorError

CDN = 'https://video-nss.flixcdn.com/c2lnbmVk==,1700000000'
PAGE = 'https://faphouse.com/videos/fixture-scene-AbC123'


def page_head(canonical=PAGE):
    return (f'<link href="{canonical}" rel="canonical">'
            '<meta property="og:title" content="Fixture Scene">'
            '<meta property="og:description" content="A hand-written fixture">'
            '<meta property="og:image" content="https://ic-nss.flixcdn.com/fixture/poster.jpg">')


def player_page(folder='long_trailers', host=CDN, video_id='AbC123', canonical=PAGE):
    media = f'{host}/{video_id[:2]}/{video_id}/{folder}'
    formats = html.escape(json.dumps(
        {'480': f'{media}/480.mp4', '720': f'{media}/720.mp4'}, separators=(',', ':')), quote=True)
    av1_formats = html.escape(json.dumps({'720': f'{media}/720.av1.mp4'}), quote=True)
    return (f'<html><head>{page_head(canonical)}</head><body>'
            f'<div class="video__player" id="video-full" data-el="VideoPlayer" '
            f'data-el-video-access-type=premium data-el-duration=61 data-el-forced-trailer '
            f'data-el-formats={formats} data-el-av1-formats="{av1_formats}" '
            f'data-el-hls-url="{media}/_TPL_.mp4.m3u8"></div>'
            '<span class="video-info-details__video-duration">50:56</span></body></html>')


def paywall_page(folder='trailer'):
    media = f'{CDN}/Ab/AbC123/{folder}'
    return (f'<html><head>{page_head()}</head><body>'
            '<div class="video-purchase video-purchase_simple" data-el="VideoPurchaseSimple" data-el-duration="3056">'
            f'<video id="video-trailer" muted loop data-fallback="{media}/720.mp4" '
            f'data-av1-fallback="{media}/720.av1.mp4">'
            f'<source type="video/mp4; codecs=&quot;av01.0.05M.08&quot;" src="{media}/720.av1.mp4">'
            f'<source type="video/mp4; codecs=&quot;avc1.64001F&quot;" src="{media}/720.mp4">'
            '</video></div></body></html>')


class FapHouseTests(unittest.TestCase):
    def _extract(self, webpage, landing=PAGE, url='https://fhgte.com/videos/AbC123?utm_campaign=pbw_free'):
        hls = [{'url': f'{CDN}/Ab/AbC123/long_trailers/720.mp4.m3u8', 'format_id': 'trailer-hls-720',
                'ext': 'mp4', 'protocol': 'm3u8_native', 'height': 720}]
        with YoutubeDL({'quiet': True, 'cachedir': False}, auto_init=False) as downloader:
            extractor = FapHouseIE(downloader)
            with (
                patch.object(extractor, '_download_webpage_handle',
                             return_value=(webpage, SimpleNamespace(url=landing))),
                patch.object(extractor, '_extract_m3u8_formats', return_value=hls) as m3u8,
                patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
            ):
                return extractor.extract(url), m3u8

    def test_affiliate_player_serves_long_trailer(self):
        info, m3u8 = self._extract(player_page(), landing=f'{PAGE}?utm_campaign=pbw_free')
        self.assertEqual(info['id'], 'AbC123')
        self.assertEqual(info['display_id'], 'fixture-scene-AbC123')
        self.assertEqual(info['title'], 'Fixture Scene (Trailer)')
        self.assertEqual(info['availability'], 'preview')
        self.assertEqual(info['duration'], 61)
        self.assertEqual(info['age_limit'], 18)
        self.assertEqual(info['http_headers'], {'Referer': f'{PAGE}?utm_campaign=pbw_free'})
        self.assertEqual([fmt['format_id'] for fmt in info['formats']],
                         ['trailer-480p', 'trailer-720p', 'trailer-720p-av1', 'trailer-hls-720'])
        self.assertEqual(info['formats'][2]['vcodec'], 'av01')
        self.assertEqual(m3u8.call_args.args[0], f'{CDN}/Ab/AbC123/long_trailers/_TPL_.mp4.m3u8')

    def test_paywall_serves_looping_trailer_without_duration(self):
        info, m3u8 = self._extract(paywall_page(), url=PAGE)
        m3u8.assert_not_called()
        self.assertEqual(info['title'], 'Fixture Scene (Trailer)')
        self.assertIsNone(info['duration'])
        self.assertEqual([(fmt['format_id'], fmt['url']) for fmt in info['formats']], [
            ('trailer-720p', f'{CDN}/Ab/AbC123/trailer/720.mp4'),
            ('trailer-720p-av1', f'{CDN}/Ab/AbC123/trailer/720.av1.mp4'),
        ])

    def test_rejects_media_that_is_not_this_videos_trailer(self):
        for webpage in (
            player_page(folder='full'),
            player_page(host='https://video.example.com/c2lnbmVk==,1700000000'),
            player_page(video_id='ZzZ999'),
            paywall_page(folder='videos'),
        ):
            with self.subTest(webpage=webpage[-160:]):
                with self.assertRaisesRegex(ExtractorError, 'did not serve a recognised public trailer'):
                    self._extract(webpage)

    def test_rejects_wrong_landing_or_canonical_video(self):
        with self.assertRaisesRegex(ExtractorError, 'did not resolve to the requested'):
            self._extract(player_page(), landing='https://faphouse.com/videos/other-ZzZ999')
        with self.assertRaisesRegex(ExtractorError, 'did not resolve to the requested'):
            self._extract(player_page(), landing='https://example.com/videos/fixture-scene-AbC123')
        with self.assertRaisesRegex(ExtractorError, 'did not declare the requested video as canonical'):
            self._extract(player_page(canonical='https://faphouse.com/videos/other-ZzZ999'))

    def test_url_patterns(self):
        for url in ('https://fhgte.com/videos/0DM4I1?utm_campaign=pbw_free&utm_medium=referral',
                    'https://faphouse.com/videos/megan-S3MSy0', 'https://www.faphouse.com/videos/3E2Vq4/'):
            self.assertTrue(FapHouseIE.suitable(url), url)
        for url in ('https://faphouse.com/videos/vr', 'https://faphouse.com/shorts/fixture-KZ61py',
                    'https://faphouse.example.com/videos/0DM4I1'):
            self.assertFalse(FapHouseIE.suitable(url), url)


if __name__ == '__main__':
    unittest.main()
