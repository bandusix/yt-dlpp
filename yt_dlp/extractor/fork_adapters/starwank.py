import re
from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError


class StarWankIE(InfoExtractor):
    IE_NAME = 'starwank'
    _VALID_URL = r'https?://(?:www\.)?starwank\.com/videos/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage = self._download_webpage(url, video_id)
        player_script = next((
            script for script in re.findall(r'(?is)<script\b[^>]*>(.*?)</script>', webpage)
            if "getElementById('pll')" in script and 'pll.appendChild' in script
        ), '')
        formats = []
        for literal, height in re.findall(
                r'''(?xs)setAttribute\(\s*['"]src['"]\s*,\s*("(?:[^"\\]|\\.)*")\s*\)
                    (?:(?!\.appendChild\().){0,160}?
                    setAttribute\(\s*['"]title['"]\s*,\s*['"](\d{3,4})p['"]\s*\)''',
                player_script):
            media_url = self._parse_json(literal, video_id, fatal=False)
            media = urlsplit(media_url or '')
            if (media.scheme == 'https' and media.netloc == 'www.fapnado.com'
                    and media.path.startswith('/get_file/') and media.path.rstrip('/').endswith('.mp4')):
                formats.append({'url': media_url, 'format_id': f'{height}p', 'height': int(height), 'ext': 'mp4'})
        if not formats:
            raise ExtractorError('The selected player did not return any public video files', expected=True)

        return {
            'id': video_id,
            'title': self._og_search_title(webpage, default=self._html_extract_title(webpage, default=video_id)),
            'age_limit': 18,
            'formats': formats,
            'http_headers': {'Referer': url},
        }
