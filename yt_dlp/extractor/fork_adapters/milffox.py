import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError


class MilfFoxIE(InfoExtractor):
    IE_NAME = 'milffox'
    _VALID_URL = r'https?://(?:www\.)?milffox\.com/porn-movies/(?P<id>[^/?#]+)/?(?:[?#]|$)'
    _STRING = r'"(?:[^"\\]|\\.)*"'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, video_id)
        landing = self._match_valid_url(response.url)
        if not landing or urllib.parse.unquote(landing.group('id')) != urllib.parse.unquote(video_id):
            raise ExtractorError('The link did not reach the requested video', expected=True)

        player_config = self._search_regex(
            r'(?s)\bvar\s+MFConfig\s*=\s*\{([^{}]*)\}\s*;', webpage, 'public player configuration')
        expression = self._search_regex(
            rf'\bvideoFile\s*:\s*({self._STRING}(?:\s*\+\s*{self._STRING})*)',
            player_config, 'public video files')
        formats = []
        for literal in re.findall(self._STRING, expression):
            source = self._parse_json(literal, video_id, fatal=False)
            quality = re.fullmatch(r'\[(\d{3,4})p\](.+)', source or '')
            if not quality:
                continue
            video_url = urllib.parse.urljoin(response.url, quality.group(2))
            media = urllib.parse.urlsplit(video_url or '')
            if (media.scheme == 'https' and media.netloc in ('www.milffox.com', 'milffox.com')
                    and media.path == '/player/get_video.php'):
                height = int(quality.group(1))
                formats.append({
                    'url': video_url,
                    'format_id': f'{quality.group(1)}p',
                    'height': height,
                    'quality': int(height == 480),
                    'ext': 'mp4',
                })
        if not formats:
            raise ExtractorError('The public player did not return any video files', expected=True)

        return {
            'id': video_id,
            'title': self._og_search_title(
                webpage, default=self._html_extract_title(webpage, default=video_id)),
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
            'age_limit': 18,
            'formats': formats,
            'http_headers': {'Referer': response.url},
        }
