import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.around import AroundIE, _decode_turbo_stream
from yt_dlp.utils import ExtractorError

NULL = -5
PAGE = 'https://around.xxx/us/los-angeles/videos/1002003/fixture-scene'


class Typed:
    def __init__(self, *items):
        self.items = list(items)


def turbo_encode(root):
    """Flatten a structure the way React Router's turbo-stream does."""
    values, strings = [], {}

    def add(value):
        if value is None:
            return NULL
        if isinstance(value, str):
            if value not in strings:
                strings[value] = len(values)
                values.append(value)
            return strings[value]
        index = len(values)
        values.append(None)
        if isinstance(value, dict):
            values[index] = {f'_{add(key)}': add(item) for key, item in value.items()}
        elif isinstance(value, list):
            values[index] = [add(item) for item in value]
        elif isinstance(value, Typed):
            values[index] = value.items
        else:
            values[index] = value
        return index

    add(root)
    return values


def make_page(video, route='region-single-video'):
    data = {'loaderData': {
        'root': {'region': {'name': 'Los Angeles', 'slug': 'los-angeles'}},
        route: {
            'videoData': {'video': video, 'related': [{'id': 29, 'title': 'Other'}]},
            'regionStory': Typed('P', 12),
            'liveCams': [{'cam': {'preview': 'https://gallery.example.invalid/lpp/1/cam.20.mp4'}}],
        },
    }, 'actionData': None, 'errors': None}
    frame = json.dumps(json.dumps(turbo_encode(data)))
    return f'''<html><head><title>{video.get("title")} | Around.xxx</title></head><body>
        <script>window.__reactRouterContext.streamController.enqueue({frame});</script>
        <script>window.__reactRouterContext.streamController.enqueue("P12:[]");</script>
        </body></html>'''


def make_video(files, thumb='https://i.xozilla.com/contents/videos_sources/773000/773536/screenshots/6.jpg'):
    return {
        'title': 'Fixture Scene', 'description': '', 'thumb': thumb, 'likes': 7,
        'files': files, 'categories': [{'id': 1, 'slug': 'asian', 'title': 'Asian'}],
        'pornstars': [], 'tags': ['Asian', 'Babe'], 'channel': None,
    }


def kvs_file(host, kvs, suffix, width, height, kind=None):
    folder = int(kvs) // 1000 * 1000
    return {
        'url': f'https://{host}/get_file/23/{"0" * 32}/{folder}/{kvs}/{kvs}{suffix}.mp4/',
        'type': kind or f'{suffix}.mp4'.lstrip('.') or 'mp4', 'width': width, 'height': height,
    }


class AroundTests(unittest.TestCase):
    def extract(self, url, page, final_url=None):
        with YoutubeDL({'quiet': True, 'no_warnings': True}, auto_init=False) as downloader:
            extractor = AroundIE(downloader)
            with (
                patch.object(extractor, '_download_webpage_handle',
                             return_value=(page, SimpleNamespace(url=final_url or url))),
                patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
            ):
                return extractor.extract(url)

    def test_decoder_resolves_shared_and_constant_references(self):
        values = [{'_1': 2, '_3': -5, '_4': -7}, 'a', [5, 5], 'b', 'c', {'_1': 6}, 1]
        self.assertEqual(_decode_turbo_stream(values), {'a': [{'a': 1}, {'a': 1}], 'b': None, 'c': None})

    def test_network_files_of_the_listed_video_become_formats(self):
        files = [
            kvs_file('xozilla.com', '773536', 'hd', 1280, 720, 'hd.mp4'),
            kvs_file('xozilla.com', '773536', '', 960, 540, 'mp4'),
            kvs_file('cdn.example.invalid', '773536', '_1080p', 1920, 1080),
            kvs_file('xozilla.com', '111222', '_1080p', 1920, 1080),
        ]
        result = self.extract(PAGE + '?aff=10', make_page(make_video(files)))

        self.assertEqual(result['id'], '1002003')
        self.assertEqual(result['display_id'], 'fixture-scene')
        self.assertEqual(result['title'], 'Fixture Scene')
        self.assertEqual(result['tags'], ['Asian', 'Babe'])
        self.assertEqual(result['categories'], ['Asian'])
        self.assertEqual(result['like_count'], 7)
        self.assertEqual(result['age_limit'], 18)
        self.assertEqual(result['http_headers'], {'Referer': PAGE + '?aff=10'})
        self.assertEqual([(fmt['format_id'], fmt['height'], fmt['url']) for fmt in result['formats']],
                         [('hd', 720, files[0]['url']), ('mp4', 540, files[1]['url'])])
        self.assertNotIn('availability', result)
        self.assertNotIn('duration', result)

    def test_own_server_prefers_declared_size_over_file_label(self):
        files = [kvs_file('kvs.around.xxx', '39699', '_720p', 320, 240)]
        video = make_video(files, 'https://i.around.xxx/contents/videos_sources/39000/39699/screenshots/1.jpg')
        url = 'https://around.xxx/videos/959113/vintage-fixture'
        result = self.extract(url, make_page(video, 'geoip-single-video'))
        self.assertEqual([(fmt['format_id'], fmt['height']) for fmt in result['formats']], [('720p', 240)])

    def test_rejections(self):
        for name, page, final_url, message in (
            ('challenged host', make_page(make_video(
                [kvs_file('analdin.com', '714771', 'hd', 1280, 720, 'hd.mp4')],
                'https://i.analdin.com/contents/videos_sources/714000/714771/screenshots/1.jpg')),
             None, 'Cloudflare challenge'),
            ('screenshot of another video', make_page(make_video(
                [kvs_file('xozilla.com', '773536', 'hd', 1280, 720, 'hd.mp4')],
                'https://i.xozilla.com/contents/videos_sources/999000/999999/screenshots/1.jpg')),
             None, 'No public MP4'),
            ('redirect to another video', make_page(make_video([])),
             'https://around.xxx/videos/7654321/other-scene', 'did not reach'),
            ('no player data', '<html><title>Not found | Around.xxx</title></html>', None, 'does not expose'),
        ):
            with self.subTest(name), self.assertRaisesRegex(ExtractorError, message):
                self.extract(PAGE, page, final_url)

    def test_url_pattern(self):
        self.assertTrue(AroundIE.suitable('https://around.xxx/videos/959113/taboo-13?aff=10'))
        self.assertTrue(AroundIE.suitable('https://around.xxx/us/los-angeles/videos/1002003/fixture'))
        self.assertFalse(AroundIE.suitable('https://around.xxx/videos/959113'))
        self.assertFalse(AroundIE.suitable('https://around.xxx/us/los-angeles/categories'))


if __name__ == '__main__':
    unittest.main()
