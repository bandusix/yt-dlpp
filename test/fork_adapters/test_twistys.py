import base64
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.twistys import TwistysIE
from yt_dlp.utils import ExtractorError

PAGE = 'https://www.twistys.com/scene/1234567/fixture-scene/'
MEDIA = 'https://prog-public-ht.project1content.com/0ab/1cd/2ef/mediabook'


def visitor_token(**claims):
    def part(data):
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip('=')
    payload = {'sub': 'instance-api', 'type': 'tour', 'hostname': 'www.twistys.com', **claims}
    return f'{part({"typ": "JWT", "alg": "HS256"})}.{part(payload)}.fixture-signature'


def scene_page(release_id='1234567', token=None):
    state = {'page': 'Player', 'location': {'payload': {'0': 'fixture-scene', 'releaseId': release_id}}}
    instance = {'id': 1, 'type': 'tour', 'jwt': token or visitor_token()}
    json_ld = {'@type': 'VideoObject', 'name': 'Fixture Scene', 'description': 'Hand-written fixture',
               'contentUrl': None}
    return ('<html><head>'
            f'<script type="application/ld+json">{json.dumps(json_ld)}</script></head><body>'
            f'<script>window.__JUAN.initialState = {json.dumps(state)};\n'
            f'window.__JUAN.rawInstance = {json.dumps(instance)};</script></body></html>')


def release(**fields):
    return {'result': {
        'id': 1234567, 'type': 'scene', 'brand': 'twistys', 'title': 'Fixture Scene',
        'dateReleased': '2024-12-28T00:00:00+00:00',
        'actors': [{'name': 'Performer One'}, {'name': 'Performer Two'}],
        'images': {'poster': {'0': {'xx': {'url': 'https://media-public-ht.project1content.com/poster.jpg'}}}},
        'videos': {'mediabook': {'type': 'mediabook', 'length': 1791, 'files': {
            '320p': {'label': '320p', 'fps': 24, 'codec': 'h264', 'sizeBytes': 1000,
                     'urls': {'view': f'{MEDIA}/mediabook_320p.mp4'}},
            '720p': {'label': '720p', 'fps': 24, 'codec': 'h264', 'sizeBytes': 2000,
                     'urls': {'view': f'{MEDIA}/mediabook_720p.mp4'}},
        }}},
        **fields,
    }}


class TwistysTests(unittest.TestCase):
    def _extract(self, webpage, metadata, landing=PAGE,
                 url='https://www.twistys.com/scene/1234567/fixture-scene/?ats=fixture&atc=Default'):
        with YoutubeDL({'quiet': True, 'cachedir': False}, auto_init=False) as downloader:
            extractor = TwistysIE(downloader)
            with (
                patch.object(extractor, '_download_webpage_handle',
                             return_value=(webpage, SimpleNamespace(url=landing))) as page,
                patch.object(extractor, '_download_json', return_value=metadata) as api,
                patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
            ):
                try:
                    return extractor.extract(url), page, api
                finally:
                    self.page_call, self.api_call = page.call_args, api.call_args

    def test_public_mediabook_preview(self):
        info, page, api = self._extract(scene_page(), release())
        self.assertEqual(page.call_args.args[0], PAGE)
        self.assertEqual(api.call_args.args[0], 'https://site-api.project1service.com/v2/releases/1234567')
        self.assertEqual(api.call_args.kwargs['headers']['Instance'], visitor_token())
        self.assertEqual(info['title'], 'Fixture Scene (Preview)')
        self.assertEqual(info['description'], 'Hand-written fixture')
        self.assertEqual(info['availability'], 'preview')
        self.assertEqual(info['age_limit'], 18)
        self.assertEqual(info['upload_date'], '20241228')
        self.assertEqual(info['cast'], ['Performer One', 'Performer Two'])
        self.assertEqual(info['http_headers'], {'Referer': PAGE})
        self.assertNotIn('duration', info)
        self.assertEqual([(fmt['format_id'], fmt['height'], fmt['url']) for fmt in info['formats']], [
            ('preview-320p', 320, f'{MEDIA}/mediabook_320p.mp4'),
            ('preview-720p', 720, f'{MEDIA}/mediabook_720p.mp4'),
        ])

    def test_rejects_metadata_for_another_scene_or_brand(self):
        for fields in ({'id': 7654321}, {'brand': 'brazzers'}, {'type': 'movie'}):
            with self.subTest(fields=fields), self.assertRaisesRegex(ExtractorError, 'did not describe the requested'):
                self._extract(scene_page(), release(**fields))

    def test_rejects_media_outside_public_preview(self):
        for view in ('https://example.com/0ab/1cd/2ef/mediabook/mediabook_720p.mp4',
                     'https://prog-public-ht.project1content.com/0ab/1cd/2ef/videos/full_720p.mp4',
                     f'{MEDIA}/mediabook_720p.mp4?token=fixture'):
            files = {'720p': {'label': '720p', 'urls': {'view': view}}}
            with self.subTest(view=view), self.assertRaisesRegex(ExtractorError, 'no public preview video'):
                self._extract(scene_page(), release(videos={'mediabook': {'files': files}}))

    def test_rejects_wrong_page_or_visitor_session_before_api(self):
        for webpage, landing, message in (
            (scene_page(), 'https://www.twistys.com/scene/7654321/other/', 'did not resolve to the requested'),
            (scene_page(), 'https://www.example.com/scene/1234567/fixture-scene/', 'did not resolve to the requested'),
            (scene_page(release_id='7654321'), PAGE, 'not the public player for the requested scene'),
            (scene_page(token=visitor_token(hostname='www.example.com')), PAGE, 'public visitor session'),
            (scene_page(token=visitor_token(type='member')), PAGE, 'public visitor session'),
            (scene_page(token='not-a-token'), PAGE, 'public visitor session'),
        ):
            with self.subTest(message=message, landing=landing):
                with self.assertRaisesRegex(ExtractorError, message):
                    self._extract(webpage, release(), landing=landing)
                self.assertIsNone(self.api_call)

    def test_url_patterns(self):
        self.assertTrue(TwistysIE.suitable('https://www.twistys.com/scene/3438721/morning-glory/?ats=x&atc=y'))
        self.assertTrue(TwistysIE.suitable('https://twistys.com/scene/3438721'))
        self.assertFalse(TwistysIE.suitable('https://www.twistys.com/model/3438721/fixture'))
        self.assertFalse(TwistysIE.suitable('https://www.twistys.com.example.com/scene/3438721/fixture'))


if __name__ == '__main__':
    unittest.main()
