import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, url_or_none


class PornoXOPlayerIE(InfoExtractor):
    IE_NAME = 'pornoxo:player'
    IE_DESC = 'PornoXO public video player'
    # Legacy `.html` pages belong to the upstream PornoXO extractor.
    _VALID_URL = (r'https?://(?:www\.)?(?P<site>pornoxo\.com|pxohub\.com)'
                  r'/videos/(?P<id>\d+)/[\w%.-]+(?<!\.html)/?(?:[?#]|$)')

    def _real_extract(self, url):
        video_id = self._match_id(url)
        page, response = self._download_webpage_handle(url, video_id)
        landing = self._match_valid_url(response.url)
        if not landing or landing.group('site', 'id') != ('pornoxo.com', video_id):
            raise ExtractorError('The link did not reach the requested public video', expected=True)

        sources = self._search_json(
            r'\bvar\s+playerConfig\s*=\s*\{\s*sources\s*:', page,
            'public player sources', video_id, default={})
        manifest = url_or_none(sources.get('hlsAuto'))
        if manifest:
            media = urllib.parse.urlsplit(manifest)
            if (media.scheme != 'https' or media.netloc != 'cdn.pornoxo.com'
                    or not media.path.lower().endswith(('.m3u8', '.mp4'))):
                manifest = None
        if not manifest:
            self.raise_no_formats('The page did not declare a supported public HLS source', expected=True)

        headers = {'Referer': response.url}
        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            manifest, video_id, 'mp4', m3u8_id='hls', headers=headers)
        info = self._search_json_ld(page, video_id, expected_type='VideoObject', default={})
        return {
            'id': video_id,
            'title': info.get('title') or self._og_search_title(page, default=video_id),
            'description': info.get('description'),
            'thumbnail': info.get('thumbnail'),
            'duration': info.get('duration'),
            'formats': formats,
            'subtitles': subtitles,
            'http_headers': headers,
            'age_limit': 18,
        }
