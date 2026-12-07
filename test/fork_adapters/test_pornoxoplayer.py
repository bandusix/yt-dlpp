from types import SimpleNamespace
import unittest
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.pornoxoplayer import PornoXOPlayerIE
from yt_dlp.utils import ExtractorError


class PornoXOPlayerTests(unittest.TestCase):
    def test_reads_the_current_video_player_hls_even_with_mp4_suffix(self):
        requested = 'https://www.pxohub.com/videos/123/fixture/'
        landing = 'https://www.pornoxo.com/videos/123/fixture/'
        master = 'https://cdn.pornoxo.com/fixture/master.mp4'
        webpage = f'''
            <meta property="og:title" content="Fixture Video">
            <script>
                var unrelated = {{sources: {{"hlsAuto": "https://ads.example.invalid/ad.m3u8"}}}};
                var playerConfig = {{sources: {{"hlsAuto": "{master}"}}}};
            </script>
        '''
        with YoutubeDL({'quiet': True}) as downloader:
            extractor = PornoXOPlayerIE(downloader)
            with (
                patch.object(extractor, '_download_webpage_handle',
                             return_value=(webpage, SimpleNamespace(url=landing))),
                patch.object(extractor, '_extract_m3u8_formats_and_subtitles',
                             return_value=([{'url': master, 'protocol': 'm3u8_native'}], {})) as formats,
            ):
                result = extractor.extract(requested)
        self.assertEqual(result['title'], 'Fixture Video')
        self.assertEqual(result['http_headers'], {'Referer': landing})
        formats.assert_called_once_with(master, '123', 'mp4', m3u8_id='hls', headers={'Referer': landing})

    def test_rejects_redirect_to_a_different_video(self):
        with YoutubeDL({'quiet': True}) as downloader:
            extractor = PornoXOPlayerIE(downloader)
            with patch.object(extractor, '_download_webpage_handle', return_value=(
                    '', SimpleNamespace(url='https://pornoxo.com/videos/456/other/'))):
                with self.assertRaisesRegex(ExtractorError, 'did not reach the requested public video'):
                    extractor.extract('https://pxohub.com/videos/123/fixture/')

    def test_leaves_legacy_html_pages_to_the_upstream_extractor(self):
        self.assertFalse(PornoXOPlayerIE.suitable('http://www.pornoxo.com/videos/7564/striptease-from-sexy-secretary.html'))
        self.assertFalse(PornoXOPlayerIE.suitable('https://pxohub.com/videos/7564/fixture.html?ref=1'))
        self.assertTrue(PornoXOPlayerIE.suitable('https://www.pornoxo.com/videos/7564/fixture.htm-l/'))
        self.assertTrue(PornoXOPlayerIE.suitable('https://www.pornoxo.com/videos/7564/fixture/'))
