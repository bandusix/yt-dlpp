from types import SimpleNamespace
import unittest
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.utils import ExtractorError

from yt_dlp.extractor.fork_adapters.publicscene import PublicScenePlayerIE


class PublicScenePlayerTests(unittest.TestCase):
    URL = 'https://www.private.com/scene/sample/123'

    def extract(self, page):
        with YoutubeDL({'quiet': True, 'no_warnings': True}) as ydl:
            ie = PublicScenePlayerIE(ydl)
            with patch.object(ie, '_download_webpage_handle',
                              return_value=(page, SimpleNamespace(url=self.URL))):
                return ie.extract(self.URL)

    def test_self_closing_trailer_excludes_other_video_players(self):
        results = self.extract('''
            <video id="trailer_player_media" src="https://example.invalid/trailer.mp4"/>
            <video id="related" src="https://example.invalid/unrelated.mp4"></video>
        ''')
        self.assertEqual(results['id'], '123')
        self.assertEqual([f['url'] for f in results['formats']],
                         ['https://example.invalid/trailer.mp4'])

    def test_related_clip_is_not_a_fallback_for_absent_primary_player(self):
        with self.assertRaisesRegex(ExtractorError, 'No unique public primary player'):
            self.extract('<video id="related" src="https://example.invalid/related.mp4"></video>')
