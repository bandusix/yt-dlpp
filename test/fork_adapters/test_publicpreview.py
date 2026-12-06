import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.publicpreview import BDSMXIE, XMilfIE
from yt_dlp.utils import ExtractorError


class PublicPreviewTests(unittest.TestCase):
    def test_alias_metadata_supplies_only_the_same_scene_preview(self):
        for kind, alias, domain, cdn in (
            (XMilfIE, 'vid-xm.com', 'xmilf.com', 'pv.xmilf.com'),
            (BDSMXIE, 'vid-bx.com', 'bdsmx-porn.com', 'pv1.bdsmx-porn.com'),
        ):
            with self.subTest(extractor=kind.ie_key()):
                page = f'https://{domain}/video/1234567/fixture/'
                preview = f'{cdn}/fixture/pv/1234000/1234567/short.mp4'
                data = {'video': {
                    'video_id': '1234567', 'status_id': '1', 'is_private': '0',
                    'title': 'Fixture', 'duration': '10:00', 'pv': preview,
                }}
                with YoutubeDL({'quiet': True}, auto_init=False) as downloader:
                    extractor = kind(downloader)
                    with (
                        patch.object(extractor, '_download_webpage_handle', return_value=('', SimpleNamespace(url=page))),
                        patch.object(extractor, '_download_json', return_value=data) as metadata,
                        patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
                    ):
                        result = extractor.extract(f'https://{alias}/video/1234567/fixture/?source=test')

                self.assertEqual(metadata.call_args.args[0],
                                 f'https://{domain}/api/json/video/86400/1000000/1234000/1234567.json')
                self.assertEqual(result['availability'], 'preview')
                self.assertEqual(result['title'], 'Fixture (Preview)')
                self.assertEqual(result['http_headers']['Referer'], page)
                self.assertEqual([entry['url'] for entry in result['formats']], [f'https://{preview}'])
                self.assertNotIn('duration', result)

    def test_rejects_wrong_scene_and_private_preview_metadata(self):
        page = 'https://xmilf.com/video/123/fixture/'
        with YoutubeDL({'quiet': True}, auto_init=False) as downloader:
            extractor = XMilfIE(downloader)
            for flags in (
                {'is_private': '1'},
                {'video_id': '456'},
                {'pv': 'pv.xmilf.com/fixture/pv/0/456/short.mp4'},
            ):
                with self.subTest(flags=flags):
                    data = {'video': {
                        'video_id': '123', 'status_id': '1', 'is_private': '0',
                        'pv': 'pv.xmilf.com/fixture/pv/0/123/short.mp4',
                        **flags,
                    }}
                    with (
                        patch.object(extractor, '_download_webpage_handle', return_value=('', SimpleNamespace(url=page))),
                        patch.object(extractor, '_download_json', return_value=data),
                    ):
                        with self.assertRaises(ExtractorError):
                            extractor.extract(page)
