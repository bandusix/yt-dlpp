import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.drtuber import DrTuberIE
from yt_dlp.extractor.fork_adapters.proporn import TubeOnIE, VipTubeIE
from yt_dlp.utils import ExtractorError


PAGE = '''
<title>Fixture</title>
<script>
const player = {
    configUrl: '/player_config_json/',
    configData: {vid: 123, aid: 4, domain_id: 5, embed: 0, ref: '', check_speed: 0}
};
</script>
'''


class DrTuberNetworkTests(unittest.TestCase):
    def test_aliases_use_the_canonical_page_player(self):
        for extractor_type, alias, domain in (
            (DrTuberIE, 'drtvid.com', 'drtuber.com'),
            (VipTubeIE, 'vptvid.com', 'viptube.com'),
            (TubeOnIE, 'tbnvid.com', 'tubeon.com'),
        ):
            with self.subTest(extractor=extractor_type.ie_key()):
                canonical = f'https://www.{domain}/video/123/fixture'
                link = f'https://{alias}/v/fixture'
                source = f'https://gcdn.{domain}/fixture.mp4'
                config = {'title': 'Fixture', 'files': {'lq': source, 'hq': 'https://other.invalid/fixture.mp4'}}
                with YoutubeDL({'quiet': True, 'no_warnings': True}, auto_init=False) as downloader:
                    extractor = extractor_type(downloader)
                    with (
                        patch.object(extractor, '_download_webpage_handle',
                                     return_value=(PAGE, SimpleNamespace(url=canonical))) as webpage,
                        patch.object(extractor, '_download_json', return_value=config) as metadata,
                        patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
                    ):
                        result = extractor.extract(link)

                self.assertEqual(webpage.call_args.args[0], link)
                self.assertEqual(metadata.call_args.args[0], f'https://www.{domain}/player_config_json/')
                self.assertEqual(metadata.call_args.kwargs['query']['domain_id'], 5)
                self.assertEqual(metadata.call_args.kwargs['headers']['Referer'], canonical)
                self.assertEqual(result['id'], '123')
                self.assertEqual(result['http_headers']['Referer'], canonical)
                self.assertEqual([item['url'] for item in result['formats']], [source])

    def test_drtuber_embed_rejects_a_different_landing_video(self):
        with YoutubeDL({'quiet': True, 'no_warnings': True}, auto_init=False) as downloader:
            extractor = DrTuberIE(downloader)
            changed = SimpleNamespace(url='https://www.drtuber.com/video/456/other')
            with (
                patch.object(extractor, '_download_webpage_handle', return_value=(PAGE, changed)) as webpage,
                patch.object(extractor, '_download_json', side_effect=AssertionError('Unexpected player request')),
            ):
                with self.assertRaisesRegex(ExtractorError, 'did not reach the requested public video page'):
                    extractor.extract('https://www.drtuber.com/embed/123')
            self.assertEqual(webpage.call_args.args[0], 'https://www.drtuber.com/video/123')
