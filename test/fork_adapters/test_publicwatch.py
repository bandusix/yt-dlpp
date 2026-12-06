import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.publicwatch import PublicWatchIE


class PublicWatchTests(unittest.TestCase):
    def test_public_player_requests_both_declared_format_types(self):
        url = 'https://www.stiefmutter.com/watch/123'
        hls_api = 'https://www.stiefmutter.com/media/hls/?s=fixture'
        mp4_api = 'https://www.stiefmutter.com/media/mp4/?s=fixture'
        playlist = 'https://ev-h-ph.ypncdn.com/fixture/index.m3u8'
        file_url = 'https://ev-ph.ypncdn.com/fixture.mp4'
        page = f'''
            <script>const ads = {{"mediaDefinitions": []}};</script>
            <script id="tm_pc_player_setup">
                MGP.createPlayer("primary", {{"mediaDefinitions": [
                    {{"format": "hls", "remote": true, "videoUrl": "{hls_api}"}},
                    {{"format": "mp4", "remote": true, "videoUrl": "{mp4_api}"}},
                    {{"format": "mp4", "remote": true, "videoUrl": "https://other.invalid/media/mp4/"}}
                ]}});
            </script>
        '''
        with YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            extractor = PublicWatchIE(ydl)
            with (
                patch.object(extractor, '_download_webpage_handle', return_value=(page, SimpleNamespace(url=url))),
                patch.object(extractor, '_download_json', side_effect=[
                    [{'format': 'hls', 'videoUrl': playlist, 'quality': '720'}],
                    [{'format': 'mp4', 'videoUrl': file_url, 'quality': '720'}],
                ]) as remote,
                patch.object(extractor, '_extract_m3u8_formats', return_value=[{'url': playlist}]),
            ):
                result = extractor.extract(url)

        self.assertEqual([item.args[0] for item in remote.call_args_list], [hls_api, mp4_api])
        self.assertEqual(result['id'], '123')
        self.assertEqual(result['http_headers'], {'Referer': url})
        self.assertEqual([(fmt['url'], fmt['height']) for fmt in result['formats']],
                         [(playlist, 720), (file_url, 720)])
