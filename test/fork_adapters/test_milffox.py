from types import SimpleNamespace
import unittest
from unittest.mock import patch

from yt_dlp import YoutubeDL

from yt_dlp.extractor.fork_adapters.milffox import MilfFoxIE


class MilfFoxTests(unittest.TestCase):
    def test_prefers_480p_and_allows_explicit_720p(self):
        input_url = 'http://milffox.com/porn-movies/fixture/'
        final_url = 'https://www.milffox.com/porn-movies/fixture/'
        webpage = '''
        <title>Fixture Video</title>
        <script>
        var MFConfig = {
            videoFile: "[720p]/player/get_video.php?q=fixture-720"
                + "[480p]/player/get_video.php?q=fixture-480"
        };
        </script>
        '''
        for selector, height in ((None, 480), ('720p', 720)):
            with self.subTest(selector=selector):
                params = {'quiet': True, 'simulate': True, 'check_formats': False, 'cachedir': False}
                if selector:
                    params['format'] = selector
                with YoutubeDL(params, auto_init=False) as downloader:
                    extractor = MilfFoxIE()
                    downloader.add_info_extractor(extractor)
                    with (
                        patch.object(extractor, '_download_webpage_handle',
                                     return_value=(webpage, SimpleNamespace(url=final_url))),
                        patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
                    ):
                        info = downloader.extract_info(input_url, download=False)

                self.assertEqual(info['format_id'], f'{height}p')
                self.assertEqual(info['height'], height)
                self.assertEqual(info['url'], f'https://www.milffox.com/player/get_video.php?q=fixture-{height}')
                self.assertEqual(info['http_headers']['Referer'], final_url)
                self.assertEqual({fmt['format_id'] for fmt in info['formats']}, {'480p', '720p'})
