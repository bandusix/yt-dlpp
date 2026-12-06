import re
from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.networking import HEADRequest
from yt_dlp.utils import ExtractorError, extract_attributes, urljoin


class HomoXXXIE(InfoExtractor):
    IE_NAME = 'homo.xxx'
    IE_DESC = 'Homo.XXX public HLS video pages'
    _VALID_URL = r'https?://(?:www\.)?homo\.xxx/videos/(?P<id>\d+)/?(?:[?#]|$)'
    _HLS_TYPES = {
        'application/vnd.apple.mpegurl', 'application/x-mpegurl',
        'application/mpegurl', 'audio/mpegurl', 'audio/x-mpegurl',
    }

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, video_id)
        match = self._match_valid_url(response.url)
        if not match or match.group('id') != video_id:
            raise ExtractorError(
                'The request did not reach the requested video page',
                expected=True, video_id=video_id)

        player = self._search_regex(
            r'''(?is)<video\b(?=[^>]*\bid\s*=\s*["']my-video["'])[^>]*>(.*?)</video>''',
            webpage, 'public video player', default='')
        sources = [
            extract_attributes(tag)
            for tag in re.findall(r'(?is)<source\b[^>]*>', player)
        ]
        sources.sort(key=lambda source: (source.get('label') or '').lower() != 'auto')
        formats, subtitles = [], {}
        headers = {'Referer': response.url}
        for source in sources:
            media_url = urljoin(response.url, source.get('src'))
            if not media_url:
                continue
            media = urlsplit(media_url)
            if (media.scheme != 'https' or media.netloc not in {'homo.xxx', 'www.homo.xxx'}
                    or not media.path.startswith('/get_file/')):
                continue

            # The player labels these extensionless HLS sources as video/mp4.
            head = self._request_webpage(
                HEADRequest(media_url, headers=headers), video_id,
                note='Checking public stream type', fatal=False)
            if not head:
                continue
            with head:
                mime = head.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
            if mime in self._HLS_TYPES:
                formats, subtitles = self._extract_m3u8_formats_and_subtitles(
                    media_url, video_id, ext='mp4', m3u8_id='hls', headers=headers, fatal=False)
                if formats:
                    break

        if not formats:
            self.raise_no_formats(
                'The page did not provide a public HLS stream',
                expected=True, video_id=video_id)
        return {
            'id': video_id,
            'title': self._og_search_title(webpage, default=video_id),
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
            'formats': formats,
            'subtitles': subtitles,
            'http_headers': headers,
            'age_limit': 18,
        }
