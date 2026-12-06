import html
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.utils import ExtractorError

from yt_dlp.extractor.fork_adapters.w4nkr import W4nkrIE


class W4nkrTests(unittest.TestCase):
    URL = 'https://bigassz.com/video/123/sample'

    def extract(self, sources, *, player_id='123', response_url=None):
        player_data = html.escape(json.dumps(sources), quote=True)
        page = f'''
        <div id="player" data-id="{player_id}" data-duration="42"
             data-title="Fixture title" data-sources="{player_data}"></div>
        <script type="application/ld+json">{{
          "@context": "https://schema.org",
          "@type": "VideoObject",
          "name": "Fixture metadata",
          "contentUrl": "https://seo.example.invalid/unused.mp4"
        }}</script>
        '''
        with YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            ie = W4nkrIE(ydl)
            with patch.object(ie, '_download_webpage_handle', return_value=(
                page, SimpleNamespace(url=response_url or self.URL),
            )):
                return ie.extract(self.URL)

    def test_public_player_sources_override_search_metadata(self):
        result = self.extract({
            '720': 'https://cdn1.w4nkr.com/fixture/720.mp4?x=1&y=2',
            '1080': 'https://cdn2.w4nkr.com/fixture/1080.mp4',
            '999': 'https://other.example.invalid/fixture.mp4',
        })
        self.assertEqual(result['id'], '123')
        self.assertEqual(result['title'], 'Fixture metadata')
        self.assertEqual(result['duration'], 42)
        self.assertNotIn('url', result)
        self.assertEqual([item['height'] for item in result['formats']], [720, 1080])
        self.assertTrue(result['formats'][0]['url'].endswith('?x=1&y=2'))
        self.assertEqual(result['http_headers']['Referer'], 'https://bigassz.com/')

    def test_does_not_use_formats_from_a_different_video(self):
        with self.assertRaisesRegex(ExtractorError, 'page did not provide a public video source'):
            self.extract({'720': 'https://cdn1.w4nkr.com/fixture.mp4'}, player_id='456')
        with self.assertRaisesRegex(ExtractorError, 'request did not reach the requested video page'):
            self.extract({'720': 'https://cdn1.w4nkr.com/fixture.mp4'},
                         response_url='https://bigassz.com/')

    def test_homepage_and_unrelated_domains_are_not_matched(self):
        self.assertFalse(W4nkrIE.suitable('https://bigassz.com/'))
        self.assertFalse(W4nkrIE.suitable('https://bigassz.example.org/video/123/sample'))
