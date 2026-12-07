import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, extract_attributes, int_or_none, urljoin


class AnalMediaIE(InfoExtractor):
    IE_NAME = 'analmedia'
    _VALID_URL = r'https?://(?:www\.)?anal\.media/(?:[a-z]{2}/)?video/(?P<id>[^/?#]+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        display_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, display_id)
        landing = self._match_valid_url(response.url)
        if not landing or urllib.parse.unquote(landing.group('id')) != urllib.parse.unquote(display_id):
            raise ExtractorError('The link did not reach the requested video', expected=True)

        player_tag, video_id, player_html = self._search_regex(
            r'''(?is)(<video\b[^>]*\bid=["']video-player-(\d+)["'][^>]*>)(.*?)</video>''',
            webpage, 'main video player', group=(1, 2, 3))
        source_tag = self._search_regex(r'(?i)<source\b[^>]*>', player_html, 'main video source', group=0)
        manifest_url = urljoin(response.url, extract_attributes(source_tag).get('src'))
        manifest = urllib.parse.urlsplit(manifest_url or '')
        if (manifest.scheme != 'https' or manifest.netloc != 'amedia.adultvideocdn.com'
                or not manifest.path.lower().endswith('.m3u8')):
            raise ExtractorError('The main player did not return a public HLS format', expected=True)

        headers = {'Referer': response.url}
        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            manifest_url, video_id, 'mp4', m3u8_id='hls', headers=headers)
        player = extract_attributes(player_tag)
        return {
            'id': video_id,
            'display_id': display_id,
            'title': self._og_search_title(webpage, default=display_id),
            'duration': int_or_none(player.get('data-duration')),
            'thumbnail': urljoin(response.url, player.get('poster')),
            'age_limit': 18,
            'formats': formats,
            'subtitles': subtitles,
            'http_headers': headers,
        }
