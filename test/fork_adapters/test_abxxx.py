import base64
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.abxxx import AbXXXIE
from yt_dlp.utils import ExtractorError

PAGE = 'https://abxxx.com/video/1234567/fixture-scene/?campaign_id=1&subid1=2'
FULL = '/get_file/5/0123456789abcdef/1234000/1234567/1234567.mp4/?d=1015&br=490&ti=1'
TEASER = '/get_file/5/fedcba9876543210/1234000/1234567/1234567_tr.mp4/?d=7&br=130&ti=1'


def encode(path):
    # The site's alphabet swaps some Latin letters for Cyrillic look-alikes
    return (base64.b64encode(path.encode()).decode()
            .replace('M', 'М').replace('/', ',').replace('+', '.').replace('=', '~'))


def metadata(**changes):
    return {'video': {
        'video_id': '1234567', 'status_id': '1', 'is_private': '0', 'dir': 'fixture-scene',
        'title': 'Fixture Scene', 'description': '', 'duration': '16:55',
        'thumbsrc': 'https://ii.abxxx.com/contents/videos_screenshots/1234000/1234567/preview.jpg',
        'user': {'username': 'Uploader'}, 'statistics': {'viewed': '42'},
        **changes,
    }}


class AbXXXTests(unittest.TestCase):
    def extract(self, url, final_url, info, files):
        def fake_json(endpoint, *args, **kwargs):
            if endpoint.endswith('/api/json/video/86400/1000000/1234000/1234567.json'):
                return info
            if endpoint.endswith('/api/videofile.php'):
                return files
            raise AssertionError(f'Unexpected API request: {endpoint}')

        with YoutubeDL({'quiet': True, 'no_warnings': True}, auto_init=False) as downloader:
            extractor = AbXXXIE(downloader)
            with (
                patch.object(extractor, '_download_webpage_handle', return_value=('', SimpleNamespace(url=final_url))),
                patch.object(extractor, '_download_json', side_effect=fake_json) as api,
                patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
            ):
                try:
                    return extractor.extract(url)
                finally:
                    self.api_calls = api.call_args_list

    def test_redirected_tube_link_returns_the_full_file_and_skips_teaser_and_foreign_files(self):
        files = [
            {'format': '.mp4', 'video_url': encode(FULL), 'is_default': 1},
            {'format': '_tr.mp4', 'video_url': encode(TEASER)},
            {'format': '_hd.mp4', 'video_url': encode('https://cdn.example.invalid' + FULL)},
            {'format': '_hd.mp4', 'video_url': encode('/get_file/5/00/1234000/7654321/7654321.mp4/')},
        ]
        result = self.extract('https://abxxx.tube/video/1234567/fixture-scene/?campaign_id=1', PAGE, metadata(), files)

        self.assertEqual(self.api_calls[0].args[0], 'https://abxxx.com/api/json/video/86400/1000000/1234000/1234567.json')
        self.assertEqual(self.api_calls[1].args[0], 'https://abxxx.com/api/videofile.php')
        self.assertEqual(self.api_calls[1].kwargs['query'], {'video_id': '1234567', 'lifetime': '8640000'})
        self.assertEqual(self.api_calls[1].kwargs['headers']['Referer'], PAGE)
        self.assertEqual(result['id'], '1234567')
        self.assertEqual(result['display_id'], 'fixture-scene')
        self.assertEqual(result['title'], 'Fixture Scene')
        self.assertEqual(result['duration'], 1015)
        self.assertEqual(result['uploader'], 'Uploader')
        self.assertEqual(result['view_count'], 42)
        self.assertEqual(result['age_limit'], 18)
        self.assertEqual(result['http_headers'], {'Referer': PAGE})
        self.assertEqual([(fmt['format_id'], fmt['url']) for fmt in result['formats']],
                         [('mp4', 'https://abxxx.com' + FULL)])
        self.assertNotIn('availability', result)

    def test_rejects_private_or_mismatched_metadata(self):
        files = [{'format': '.mp4', 'video_url': encode(FULL)}]
        for changes in ({'is_private': '1'}, {'status_id': '0'}, {'video_id': '7654321'}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ExtractorError, 'requested public video'):
                self.extract(PAGE, PAGE, metadata(**changes), files)

    def test_rejects_redirects_to_another_video_or_site(self):
        for landing in ('https://abxxx.com/video/7654321/other/', 'https://abxxx.tube/video/1234567/fixture-scene/',
                        'https://example.invalid/video/1234567/fixture-scene/'):
            with self.subTest(landing=landing), self.assertRaisesRegex(ExtractorError, 'did not reach'):
                self.extract(PAGE, landing, metadata(), [])
            self.assertEqual(self.api_calls, [])

    def test_teaser_only_and_api_errors_are_reported(self):
        with self.assertRaisesRegex(ExtractorError, 'Only a teaser'):
            self.extract(PAGE, PAGE, metadata(), [{'format': '_tr.mp4', 'video_url': encode(TEASER)}])
        with self.assertRaisesRegex(ExtractorError, 'not_found'):
            self.extract(PAGE, PAGE, metadata(), {'error': 1, 'msg': 'not_found'})


if __name__ == '__main__':
    unittest.main()
