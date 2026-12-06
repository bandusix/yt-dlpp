import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.kvsplayer import JuicyVidIE, LetsPornIE
from yt_dlp.utils import ExtractorError

JUICYVID_PAGE = '''
<html><head>
<title>Fixture page</title>
<script type="application/ld+json">
{"@context": "https://schema.org", "@type": "VideoObject", "name": "Fixture from JSON-LD",
 "description": "Fixture description", "uploadDate": "2026-10-08T22:47:02Z"}
</script>
</head><body>
<div id="kt_player"></div>
<script type="text/javascript">
var tdecoy01 = {video_id: '999', video_url: 'https://juicyvid.com/get_file/3/aaaa/0/999/999.mp4/'};
var tc0ffee12 = {
            video_id: '130628',             video_title: 'Fixture, with a comma',             video_categories: 'One, video_url: two',             license_code: '$524106617291193',             event_reporting2: 'https://juicyvid.com/get_file/3/bbbb/130000/130628/130628.mp4/?v-acctoken=stats',             video_url: 'https://juicyvid.com/get_file/3/cccc/130000/130628/130628.mp4/?v-acctoken=one',             timeline_screens_url: 'https://vt.juicyvid.com/contents/130628/{time}.jpg',             preview_url: 'https://vt.juicyvid.com/contents/videos_screenshots/130000/130628/preview.jpg',             duration: '985',             embed: '1'    };
window['player_obj'] = kt_player(
    'kt_player',
    'https://juicyvid.com/player/kt_player.swf?v=9.4.15',
    '100%',
    '100%',
    tc0ffee12
);
</script>
</body></html>
'''

LETSPORN_PAGE = '''
<html><head>
<script type="application/ld+json">
{"@context": "https://schema.org", "@type": "VideoObject", "name": "Fixture", "duration": "PT0H4M33S",
 "contentUrl": "https://letsporn.com/get_file/1/dddd/32000/32587/32587_480p.mp4/"}
</script>
</head><body>
<script>
var ta710bfe235 = {
    video_id: '32587',
    video_title: 'Fixture scene',
    license_code: '$530891117515028',
    video_url: 'https://letsporn.com/get_file/1/dddd/32000/32587/32587_480p.mp4/?v-acctoken=one',
    video_url_text: '480p',
    video_alt_url: 'https://letsporn.com/get_file/1/eeee/32000/32587/32587_720p.mp4/?v-acctoken=two',
    video_alt_url_text: '720p',
    video_alt_url2: 'https://cdn.example.invalid/get_file/1/ffff/32000/32587/32587_1080p.mp4/',
    video_alt_url2_text: '1080p',
    preview_url: 'https://img.letsporn.com/contents/videos_screenshots/32000/32587/preview_720p.mp4.jpg'
};
window['player_obj'] = kt_player('kt_player', 'https://static.letsporn.com/player/kt_player.swf?v=10.0.0', '100%', '100%', ta710bfe235);
</script>
</body></html>
'''


class KVSNamedPlayerTests(unittest.TestCase):
    def extract(self, ie, url, page, final_url=None):
        with YoutubeDL({'quiet': True, 'no_warnings': True}, auto_init=False) as downloader:
            extractor = ie(downloader)
            with (
                patch.object(extractor, '_download_webpage_handle',
                             return_value=(page, SimpleNamespace(url=final_url or url))),
                patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
            ):
                return extractor.extract(url)

    def test_juicyvid_reads_the_object_passed_to_the_player(self):
        url = 'https://juicyvid.com/video/130628/fixture/?utm_source=test'
        result = self.extract(JuicyVidIE, url, JUICYVID_PAGE)
        self.assertEqual(result['id'], '130628')
        self.assertEqual(result['display_id'], 'fixture')
        self.assertEqual(result['title'], 'Fixture, with a comma')
        self.assertEqual(result['duration'], 985)
        self.assertEqual(result['age_limit'], 18)
        self.assertEqual(result['http_headers'], {'Referer': url})
        self.assertEqual(result['thumbnail'],
                         'https://vt.juicyvid.com/contents/videos_screenshots/130000/130628/preview.jpg')
        self.assertEqual([fmt['url'] for fmt in result['formats']],
                         ['https://juicyvid.com/get_file/3/cccc/130000/130628/130628.mp4/?v-acctoken=one'])

    def test_letsporn_keeps_same_host_qualities_and_json_ld_duration(self):
        url = 'https://letsporn.com/fixture-scene-32587?promo=102'
        result = self.extract(LetsPornIE, url, LETSPORN_PAGE)
        self.assertEqual(result['id'], '32587')
        self.assertEqual(result['display_id'], 'fixture-scene')
        self.assertEqual(result['title'], 'Fixture scene')
        self.assertEqual(result['duration'], 273)
        self.assertEqual(sorted((fmt['format_id'], fmt['height']) for fmt in result['formats']),
                         [('480p', 480), ('720p', 720)])
        self.assertTrue(all(fmt['url'].startswith('https://letsporn.com/get_file/') for fmt in result['formats']))

    def test_letsporn_language_host_must_serve_its_own_files(self):
        url = 'https://de.letsporn.com/fixture-scene-32587'
        with self.assertRaisesRegex(ExtractorError, 'did not declare a supported public video source'):
            self.extract(LetsPornIE, url, LETSPORN_PAGE)
        page = LETSPORN_PAGE.replace('https://letsporn.com/get_file/', 'https://de.letsporn.com/get_file/')
        result = self.extract(LetsPornIE, url, page)
        self.assertEqual(len(result['formats']), 2)

    def test_rejects_redirect_to_another_video_or_site(self):
        requested = 'https://juicyvid.com/video/130628/fixture/'
        for landing in ('https://juicyvid.com/video/130629/other/',
                        'https://letsporn.com/fixture-130628',
                        'http://juicyvid.com/video/130628/fixture/'):
            with self.subTest(landing=landing):
                with self.assertRaisesRegex(ExtractorError, 'did not reach the requested public video'):
                    self.extract(JuicyVidIE, requested, JUICYVID_PAGE, final_url=landing)

    def test_rejects_player_for_another_video_and_foreign_sources(self):
        with self.assertRaisesRegex(ExtractorError, 'belongs to a different video'):
            self.extract(JuicyVidIE, 'https://juicyvid.com/video/130627/fixture/', JUICYVID_PAGE)
        page = JUICYVID_PAGE.replace(
            'https://juicyvid.com/get_file/3/cccc/130000/130628/130628.mp4/',
            'https://ads.example.invalid/get_file/3/cccc/130000/130628/130628.mp4/')
        with self.assertRaisesRegex(ExtractorError, 'did not declare a supported public video source'):
            self.extract(JuicyVidIE, 'https://juicyvid.com/video/130628/fixture/', page)
        page = JUICYVID_PAGE.replace('/130000/130628/130628.mp4/?v-acctoken=one', '/130000/130627/130627.mp4/')
        with self.assertRaisesRegex(ExtractorError, 'did not declare a supported public video source'):
            self.extract(JuicyVidIE, 'https://juicyvid.com/video/130628/fixture/', page)

    def test_rejects_page_without_named_player(self):
        with self.assertRaisesRegex(ExtractorError, 'does not expose the public video player'):
            self.extract(LetsPornIE, 'https://letsporn.com/fixture-scene-32587', '<html><video></video></html>')

    def test_url_patterns(self):
        self.assertTrue(JuicyVidIE.suitable('https://juicyvid.com/video/123384/fixture-slug/'))
        self.assertTrue(JuicyVidIE.suitable('https://juicyvid.com/video/123384/'))
        self.assertFalse(JuicyVidIE.suitable('https://juicyvid.com/categories/amateur/'))
        self.assertTrue(LetsPornIE.suitable('https://letsporn.com/jailed-babe-37901'))
        self.assertTrue(LetsPornIE.suitable('https://de.letsporn.com/jailed-babe-37901?promo=1'))
        self.assertFalse(LetsPornIE.suitable('https://letsporn.com/channels/blacked'))
        self.assertFalse(LetsPornIE.suitable('https://letsporn.com/pornstars/fixture-12'))
        self.assertFalse(LetsPornIE.suitable('https://letsporn.com/best-of-this-week'))


if __name__ == '__main__':
    unittest.main()
