from types import SimpleNamespace
import unittest
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.utils import ExtractorError

from yt_dlp.extractor.fork_adapters.tubepartnership import TubePartnershipIE


class TubePartnershipTests(unittest.TestCase):
    def extract(self, url, page, final_url=None):
        with YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            extractor = TubePartnershipIE(ydl)
            with patch.object(extractor, '_download_webpage_handle',
                              return_value=(page, SimpleNamespace(url=final_url or url))):
                return extractor.extract(url)

    def test_individual_player_fields_allow_a_javascript_expression_in_another_field(self):
        page = '''
        <script>
        var flashvars = {
            video_title: 'Fallback title',
            video_id: 'other'
        };
        var flashvars = {
            video_title: 'Fixture',
            video_id: '123',
            video_url: 'https://www.sexvid.xxx/get_file/fixture.mp4/?t=one%2Ftwo',
            video_url_text: '720p',
            video_alt_url: 'https://ads.example.invalid/get_file/another.mp4',
            unused: typeof playerState === 'undefined' ? 0 : 1
        };
        </script>
        '''
        result = self.extract('https://www.sexvid.xxx/example.html', page)
        self.assertEqual(result['id'], '123')
        self.assertEqual(result['title'], 'Fixture')
        self.assertEqual(len(result['formats']), 1)
        self.assertEqual(result['formats'][0]['height'], 720)
        self.assertTrue(result['formats'][0]['url'].endswith('/?t=one%2Ftwo'))

    def test_rejects_page_or_unrelated_host_as_a_media_source(self):
        page = '''
        <script>
        var flashvars = {
            video_url: 'https://www.hdtube.porn/videos/fixture/',
            video_alt_url: 'https://unrelated.example.invalid/get_file/fixture.mp4'
        };
        </script>
        '''
        with self.assertRaisesRegex(ExtractorError, 'did not declare a supported public video source'):
            self.extract('https://www.hdtube.porn/videos/fixture/', page)

    def test_rejects_redirect_to_other_scene_or_unrelated_partner(self):
        requested = 'https://www.rat.xxx/videos/123/fixture/'
        for landing in ('https://www.rat.xxx/videos/456/other/',
                        'https://www.zbporn.com/videos/123/other/'):
            with self.subTest(landing=landing):
                with self.assertRaisesRegex(ExtractorError, 'did not reach the requested public video'):
                    self.extract(requested, '', final_url=landing)

    def test_zbgalleries_alias_must_land_on_the_same_zbporn_video(self):
        requested = 'https://zbgalleries.com/videos/123/fixture/'
        landing = 'https://zbporn.com/videos/123/fixture/'
        page = '''
        <script>
        var flashvars = {
            video_id: '123',
            video_title: 'Fixture',
            video_url: 'https://zbporn.com/get_file/fixture.mp4',
            video_url_text: '360p'
        };
        </script>
        '''
        result = self.extract(requested, page, final_url=landing)
        self.assertEqual(result['id'], '123')
        self.assertEqual(result['formats'][0]['height'], 360)
        self.assertEqual(result['http_headers']['Referer'], landing)
        with self.assertRaisesRegex(ExtractorError, 'did not reach the requested public video'):
            self.extract(requested, page, final_url='https://zbporn.com/videos/456/other/')
