import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.nexttrailers import NextTrailersIE
from yt_dlp.utils import ExtractorError


class NextTrailersTests(unittest.TestCase):
    def _extract(self, publisher, route, cdn_host, content_fields):
        scene = 'public-trailer-fixture'
        page = f'https://{publisher}/{route}/{scene}'
        trailer = f'https://{cdn_host}/fixture/trailer.mp4'
        content = {
            'id': 123, 'site_domain': publisher, 'slug': scene, 'is_published': 1,
            'in_tour': 1, 'title': 'Public Trailer Fixture', 'trailer_url': trailer,
        }
        props = content_fields(content)
        data = json.dumps({'props': {'pageProps': props}})
        og_url = f'{page}?tracking=fixture' if route == 'tube' else page
        webpage = (f'<meta property="og:url" content="{og_url}">'
                   f'<link href="{page}" rel="canonical">'
                   f'<script id="__NEXT_DATA__" type="application/json">{data}</script>')
        with YoutubeDL({'quiet': True, 'cachedir': False}, auto_init=False) as downloader:
            extractor = NextTrailersIE(downloader)
            with patch.object(extractor, '_download_webpage_handle',
                              return_value=(webpage, SimpleNamespace(url=page))):
                return extractor._real_extract(f'https://register.{publisher}/track/fixture/{route}/{scene}')

    def test_miss_malorie_public_trailer(self):
        info = self._extract('missmalorieswitch.com', 'videos', 'trailers.missmalorieswitch.yppcdn.com',
                             lambda content: {'content': {**content, 'trailer_status': {'exists': True}}})
        self.assertEqual(info['availability'], 'preview')
        self.assertEqual(info['formats'][0]['format_note'], 'Public trailer')

    def test_rickys_room_public_tube_trailer(self):
        info = self._extract('rickysroom.com', 'tube', 'c75f01fa27.mjedge.net',
                             lambda content: {'content': content, 'original_content': dict(content)})
        self.assertEqual(info['formats'][0]['url'], 'https://c75f01fa27.mjedge.net/fixture/trailer.mp4')

    def test_rickys_room_mismatched_original_scene(self):
        with self.assertRaisesRegex(ExtractorError, 'did not declare an available public MP4 trailer'):
            self._extract('rickysroom.com', 'tube', 'c75f01fa27.mjedge.net',
                          lambda content: {'content': content, 'original_content': {**content, 'id': 456}})

    def test_tube_route_restricted_to_rickys_room(self):
        self.assertFalse(NextTrailersIE.suitable('https://missmalorieswitch.com/tube/fixture'))
        self.assertFalse(NextTrailersIE.suitable('https://johnnyrapid.com/tube/fixture'))
