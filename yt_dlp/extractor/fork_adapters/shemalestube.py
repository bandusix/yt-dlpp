import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, extract_attributes


class ShemalesTubeIE(InfoExtractor):
    IE_NAME = 'shemalestube'
    _VALID_URL = r'https?://(?:www\.)?shemalestube\.com/watch-(?P<id>[\w%-]+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        display_id = urllib.parse.unquote(self._match_id(url))
        webpage = self._download_webpage(url, display_id)
        player_tag, player_html = self._search_regex(
            r'''(?is)(<video-js\b[^>]*\bid=["']video-id["'][^>]*>)(.*?)</video-js>''',
            webpage, 'main video player', group=(1, 2))
        player = extract_attributes(player_tag)
        if player.get('data-video') != display_id:
            raise ExtractorError('The public player does not identify the requested scene', expected=True)

        manifest_url = None
        for tag in re.findall(r'(?i)<source\b[^>]*>', player_html):
            source = extract_attributes(tag)
            if source.get('type', '').lower() == 'application/x-mpegurl' and source.get('src'):
                manifest_url = urllib.parse.urljoin(url, source['src'])
                break
        manifest = urllib.parse.urlsplit(manifest_url or '')
        if (manifest.scheme != 'https'
                or manifest.netloc not in ('shemalestube.com', 'www.shemalestube.com')
                or not manifest.path.startswith('/media/')):
            raise ExtractorError('The main player did not return a public HLS source', expected=True)

        headers = {'Referer': url}
        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            manifest_url, display_id, 'mp4', m3u8_id='hls', headers=headers)
        return {
            'id': display_id,
            'title': self._og_search_title(webpage, default=display_id),
            'thumbnail': urllib.parse.urljoin(url, player.get('poster') or '') if player.get('poster') else None,
            'age_limit': 18,
            'formats': formats,
            'subtitles': subtitles,
            'http_headers': headers,
        }
