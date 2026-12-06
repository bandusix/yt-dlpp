import re
from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, url_or_none


class PornerTVIE(InfoExtractor):
    IE_NAME = 'pornertv'
    _VALID_URL = r'https?://(?:www\.)?porner\.tv/video/(?P<id>[^/?#]+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        display_id = self._match_id(url)
        webpage = self._download_webpage(url, display_id)
        player_script = next((
            script for script in re.findall(r'(?is)<script\b[^>]*>(.*?)</script>', webpage)
            if 'player.setup(playerOpts)' in script and re.search(r'\bconst\s+sources\s*=', script)
        ), '')
        source = self._search_json(
            r'\bconst\s+sources\s*=', player_script, 'main player source', display_id, default={})
        manifest_url = url_or_none(source.get('file')) if isinstance(source, dict) else None
        manifest = urlsplit(manifest_url or '')
        if (manifest.scheme != 'https' or manifest.netloc != 'prns3.com'
                or not manifest.path.startswith('/hls/') or not manifest.path.lower().endswith('.m3u8')):
            raise ExtractorError('The public JWPlayer source did not contain the scene manifest', expected=True)

        headers = {'Referer': url}
        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            manifest_url, display_id, 'mp4', m3u8_id='hls', headers=headers)
        return {
            'id': display_id,
            'title': self._og_search_title(webpage, default=self._html_extract_title(webpage, default=display_id)),
            'age_limit': 18,
            'formats': formats,
            'subtitles': subtitles,
            'http_headers': headers,
        }
