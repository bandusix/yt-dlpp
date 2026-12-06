import unittest

from yt_dlp.extractor import gen_extractor_classes
from yt_dlp.extractor.fork_adapters import FORK_EXTRACTORS
from yt_dlp.extractor.generic import GenericIE


class ForkExtractorRegistryTests(unittest.TestCase):
    def test_bundled_extractors_are_registered_before_generic(self):
        classes = gen_extractor_classes()
        by_name = {ie.__name__: ie for ie in classes}
        self.assertEqual(classes[-1].ie_key(), GenericIE.ie_key())
        self.assertTrue(all(ie.__name__ in by_name for ie in FORK_EXTRACTORS))

        sample = 'https://www.milffox.com/porn-movies/fixture/'
        self.assertEqual(next(ie.ie_key() for ie in classes if ie.suitable(sample)), 'MilfFox')

    def test_new_page_routes_select_the_expected_extractors(self):
        classes = gen_extractor_classes()
        for url, extractor in (
            ('https://abxxx.tube/video/1234/fixture/', 'AbXXX'),
            ('https://around.xxx/us/los-angeles/videos/1234/fixture', 'Around'),
            ('https://fhgte.com/videos/AbC123', 'FapHouse'),
            ('https://juicyvid.com/video/1234/fixture/', 'JuicyVid'),
            ('https://de.letsporn.com/fixture-1234', 'LetsPorn'),
            ('https://www.loyalfans.com/creator/video/fixture-1234', 'LoyalFans'),
            ('https://www.twistys.com/scene/1234/fixture/', 'Twistys'),
            ('https://www.12milf.com/video-click.php?country=ga&video=fixture', 'TwelveMilf'),
            ('https://vid-bx.com/video/1234/fixture/', 'BDSMX'),
            ('https://drtvid.com/v/fixture/', 'DrTuber'),
            ('https://register.rickysroom.com/track/example/tube/fixture/', 'NextTrailers'),
            ('https://pxohub.com/videos/1234/fixture/', 'PornoXOPlayer'),
            ('https://stiefmutter.com/watch/1234/', 'PublicWatch'),
            ('https://tbnvid.com/v/fixture/', 'TubeOn'),
            ('https://zbgalleries.com/videos/1234/fixture/', 'TubePartnership'),
            ('https://vptvid.com/v/fixture/', 'VipTube'),
            ('https://vid-xm.com/video/1234/fixture/', 'XMilf'),
        ):
            with self.subTest(extractor=extractor):
                self.assertEqual(next(ie.ie_key() for ie in classes if ie.suitable(url)), extractor)
