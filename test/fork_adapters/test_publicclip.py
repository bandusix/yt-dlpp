import unittest

from yt_dlp.extractor.fork_adapters.publicclip import PublicClipIE


class PublicClipTests(unittest.TestCase):
    def test_babestare_uses_primary_video_identity_and_declared_mp4_type(self):
        webpage = '''
            <video id="video-player-9" data-video-id="9" class="bs-player-video">
              <source src="https://tube-videos7.thepornapi.com/ad" type="video/mp4">
            </video>
            <video id="video-player-12" data-video-id="12" class="bs-player-video">
              <source src="https://tube-videos7.thepornapi.com/clip" type="video/mp4">
            </video>
        '''
        self.assertEqual(
            PublicClipIE()._primary_url(webpage, 'babestare.com', '12'),
            'https://tube-videos7.thepornapi.com/clip')

    def test_related_preview_is_not_used_when_primary_player_is_missing(self):
        webpage = '<video src="https://cdncontent.imctransfer.com/related.mp4"></video>'
        self.assertIsNone(PublicClipIE()._primary_url(webpage, 'submissed.com', '12'))
