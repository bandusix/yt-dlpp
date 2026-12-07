import re
import urllib.parse
from html.parser import HTMLParser

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.networking import HEADRequest
from yt_dlp.utils import ExtractorError, str_or_none, url_or_none


class _ScenePlayer(HTMLParser):
    def __init__(self, webpage):
        super().__init__()
        self.props = []
        self.feed(webpage)

    def handle_starttag(self, tag, attrs):
        if tag != 'astro-island':
            return
        attributes = dict(attrs)
        if re.fullmatch(r'/_astro/GalleryPlayer\.[\w-]+\.js', attributes.get('component-url') or ''):
            if props := attributes.get('props'):
                self.props.append(props)


class AstroVideoIE(InfoExtractor):
    IE_NAME = 'astrovideo'
    IE_DESC = 'Public scene HLS on GayMenSexTube, GaySTubes, GayTubesTV, and IGaySexTV'
    _VALID_URL = (
        r'https?://(?:www\.)?(?P<site>gaymensextube\.com|gaystubes\.tv|gaytubes\.tv|igaysex\.tv)/'
        r'(?P<id>[\w%]+(?:-[\w%]+)+)(?:\.html)?/?(?:[?#]|$)')
    _HLS_TYPES = {
        'application/vnd.apple.mpegurl', 'application/x-mpegurl',
        'application/mpegurl', 'audio/x-mpegurl', 'audio/mpegurl',
    }

    @staticmethod
    def _field(properties, name):
        field = properties.get(name) if isinstance(properties, dict) else None
        return field[1] if isinstance(field, list) and len(field) == 2 and field[0] == 0 else None

    def _real_extract(self, url):
        site, display_id = self._match_valid_url(url).group('site', 'id')
        webpage, response = self._download_webpage_handle(url, display_id)
        canonical = self._match_valid_url(self._og_search_property('url', webpage, default='') or '')
        final = self._match_valid_url(response.url)
        embed = urllib.parse.urlsplit(self._og_search_property('video:url', webpage, default='') or '')
        embed_slug = embed.path.removeprefix('/embed/').rstrip('/').removesuffix('.html')
        if (not canonical or not final
                or any(match.group('site', 'id') != (site, display_id) for match in (canonical, final))
                or embed.netloc not in {site, f'www.{site}'}
                or not embed.path.startswith('/embed/') or embed_slug != display_id):
            raise ExtractorError(
                'The page did not identify the requested public scene',
                expected=True, video_id=display_id)

        player = _ScenePlayer(webpage)
        props = self._parse_json(player.props[0], display_id, fatal=False) if len(player.props) == 1 else None
        gallery = self._field(props, 'gallery')
        video_id = str_or_none(self._field(gallery, 'id'))
        hls_url = url_or_none(self._field(self._field(gallery, 'urls'), 'hls'))
        media = urllib.parse.urlsplit(hls_url or '')
        if (not video_id or media.scheme != 'https'
                or not re.fullmatch(rf'vcdn\d+\.{re.escape(site)}', media.netloc)):
            raise ExtractorError(
                'The scene did not expose a public HLS source', expected=True, video_id=display_id)

        # The public player labels this source as HLS even when the URL ends in .mp4.
        headers = {'Referer': response.url}
        head = self._request_webpage(
            HEADRequest(hls_url, headers=headers), video_id,
            note='Checking public manifest type', fatal=False)
        if not head:
            raise ExtractorError('The public manifest is unavailable', expected=True, video_id=video_id)
        with head:
            mime = head.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
        if mime not in self._HLS_TYPES:
            raise ExtractorError(
                'The scene URL did not return HLS metadata', expected=True, video_id=video_id)
        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            hls_url, video_id, ext='mp4', m3u8_id='hls', headers=headers)
        return {
            'id': video_id,
            'display_id': display_id,
            'title': self._og_search_title(webpage, default=display_id),
            'formats': formats,
            'subtitles': subtitles,
            'http_headers': headers,
            'age_limit': 18,
        }
