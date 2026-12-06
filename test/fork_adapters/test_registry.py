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
