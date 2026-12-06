import unittest
from types import SimpleNamespace
from unittest.mock import patch

from yt_dlp import YoutubeDL
from yt_dlp.extractor.fork_adapters.loyalfans import LoyalFansIE
from yt_dlp.utils import ExtractorError

SLUG = 'fixture-video-1234567890'
PAGE = f'https://www.loyalfans.com/fixturecreator/video/{SLUG}'
OWNER_UID = 'Owner-2FFixture'
TRAILER = (f'https://cdn2.loyalfans.com/videos/short/{OWNER_UID}/t/0_1_2_fixture.mp4'
           '?Expires=1900000000&Signature=fixture~sig&Key-Pair-Id=FIXTUREKEY')


def fixture_post(**overrides):
    video_object = {
        'video_trailer': TRAILER, 'preview_option': 'trailer', 'duration': 366,
        'poster': f'https://cdn2.loyalfans.com/videos/{OWNER_UID}/timeline/fixture.jpg?Expires=1&Signature=x',
        'mime': 'video/mp4', **overrides.pop('video_object', {}),
    }
    post = {
        'slug': SLUG, 'title': 'Fixture Video ', 'content': 'Fixture description', 'video': True,
        'blocked': False, 'can_see': False, 'hashtags': ['#One', '#Two'],
        'created_at': {'date': '2026-08-29 13:54:51', 'timezone': 'UTC'},
        'owner': {'uid': OWNER_UID, 'slug': 'fixturecreator', 'name': 'Fixture Creator'},
        'video_object': video_object, **overrides,
    }
    return {'success': True, 'httpCode': 200, 'post': post}


class LoyalFansTests(unittest.TestCase):
    def _extract(self, post=None, gate=None, landing=PAGE, url=None):
        responses = {
            'https://www.loyalfans.com/api/v2/age-verification':
                gate if gate is not None else {'success': True, 'ageVerification': {'needToVerify': False}},
            f'https://www.loyalfans.com/api/v1/social/post/{SLUG}': post if post is not None else fixture_post(),
        }
        requested = []

        def fake_json(url_or_request, *args, **kwargs):
            requested.append(url_or_request)
            return responses[url_or_request]

        with YoutubeDL({'quiet': True, 'cachedir': False}, auto_init=False) as downloader:
            extractor = LoyalFansIE(downloader)
            with (
                patch.object(extractor, '_download_webpage_handle',
                             return_value=('<app-root></app-root>', SimpleNamespace(url=landing))) as page,
                patch.object(extractor, '_download_json', side_effect=fake_json),
                patch.object(downloader, 'urlopen', side_effect=AssertionError('Unexpected network request')),
            ):
                info = extractor.extract(url or f'{PAGE}?utm_source=fixture&allow_sensitive_content=true')
        return info, page, requested

    def test_public_trailer(self):
        info, page, requested = self._extract()
        self.assertEqual(page.call_args.args[0], PAGE)
        self.assertEqual(requested, ['https://www.loyalfans.com/api/v2/age-verification',
                                     f'https://www.loyalfans.com/api/v1/social/post/{SLUG}'])
        self.assertEqual(info['id'], SLUG)
        self.assertEqual(info['title'], 'Fixture Video (Trailer)')
        self.assertEqual(info['availability'], 'preview')
        self.assertEqual(info['age_limit'], 18)
        self.assertEqual(info['uploader_id'], 'fixturecreator')
        self.assertEqual(info['tags'], ['One', 'Two'])
        self.assertEqual(info['timestamp'], 1788011691)
        self.assertEqual(info['http_headers'], {'Referer': PAGE})
        self.assertEqual([(f['format_id'], f['url']) for f in info['formats']], [('trailer', TRAILER)])
        # The full video's duration must not be reported for the trailer
        self.assertNotIn('duration', info)

    def test_refuses_when_region_requires_age_verification(self):
        for gate in ({'ageVerification': {'needToVerify': True}}, {'success': False}):
            with self.subTest(gate=gate), self.assertRaisesRegex(ExtractorError, 'age verification'):
                self._extract(gate=gate)

    def test_rejects_locked_or_foreign_trailers(self):
        for overrides in (
            {'video_object': {'preview_option': 'locked'}},
            {'video_object': {'video_trailer': None}},
            {'video_object': {'video_trailer': TRAILER.replace('cdn2.loyalfans.com', 'cdn.example')}},
            {'video_object': {'video_trailer': TRAILER.replace(OWNER_UID, 'SomeoneElse')}},
            {'video_object': {'video_trailer': f'{TRAILER}&token=account'}},
        ):
            with self.subTest(overrides=overrides), self.assertRaisesRegex(ExtractorError, 'public trailer'):
                self._extract(post=fixture_post(**overrides))

    def test_rejects_other_post_or_landing(self):
        for post in (fixture_post(slug='another-video-1'), fixture_post(video=False),
                     fixture_post(owner={'uid': OWNER_UID, 'slug': 'someoneelse'}), {'success': False}):
            with self.subTest(post=post), self.assertRaisesRegex(ExtractorError, 'LoyalFans video post'):
                self._extract(post=post)
        with self.assertRaisesRegex(ExtractorError, 'public video page'):
            self._extract(landing='https://www.loyalfans.com/fixturecreator/store')

    def test_url_patterns(self):
        self.assertTrue(LoyalFansIE.suitable(PAGE))
        self.assertTrue(LoyalFansIE.suitable(f'https://loyalfans.com/fixturecreator/video/{SLUG}/?x=1'))
        self.assertFalse(LoyalFansIE.suitable('https://www.loyalfans.com/fixturecreator/video/free/123'))
        self.assertFalse(LoyalFansIE.suitable('https://www.loyalfans.com/fixturecreator/store'))


if __name__ == '__main__':
    unittest.main()
