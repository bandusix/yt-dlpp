import base64
import binascii
import re
import time
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.networking.exceptions import HTTPError
from yt_dlp.utils import (
    ExtractorError,
    extract_attributes,
    int_or_none,
    parse_duration,
    unified_timestamp,
    url_or_none,
)
from yt_dlp.utils.traversal import traverse_obj


class _CleanTubePlayerIE(InfoExtractor):
    """WordPress tube sites whose Clean Tube Player lists signed MP4 files from stream.<site>"""
    _MEDIA_PATH = re.compile(
        r'/(?P<folder>[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12})/play_(?P<height>\d{3,4})p\.mp4')
    _POST_ID = re.compile(r'''<body\b[^>]*\bclass=["'](?=[^"']*\bsingle-post\b)[^"']*\bpostid-(\d+)\b''')
    # A cached copy of some posts only probes the visitor's time zone for ads.
    # Its no-script fallback reloads the same post with this query.
    _TIME_ZONE_PROBE = re.compile(
        r'''<noscript>\s*<meta\s+http-equiv=["']refresh["']\s+content=["']0;\s*url=\?tm_tz_skip=1["']''')

    @staticmethod
    def _url_patterns(domain):
        site = rf'https?://(?:www\.)?{re.escape(domain)}/'
        return (
            site + r'video-click\.php\?(?:[^#]*&)?video=(?P<id>[\w%-]+)(?:[&#]|$)',
            site + r'(?P<id>[\w%-]+)/?(?:[?#]|$)',
        )

    def _download_post(self, slug):
        # Tracking links only redirect to the post, so request the post itself.
        page_url = f'https://www.{self._DOMAIN}/{urllib.parse.quote(slug)}/'
        try:
            webpage, response = self._download_webpage_handle(page_url, slug)
            if not self._POST_ID.search(webpage) and self._TIME_ZONE_PROBE.search(webpage):
                webpage, response = self._download_webpage_handle(
                    page_url, slug, 'Downloading webpage without the time zone probe', query={'tm_tz_skip': '1'})
        except ExtractorError as e:
            if isinstance(e.cause, HTTPError) and e.cause.status == 429:
                raise ExtractorError(
                    'The site is rate limiting requests (HTTP 429); try again later', expected=True, video_id=slug)
            raise
        return webpage, response

    def _media_source(self, source_url):
        source = url_or_none(source_url)
        media = urllib.parse.urlsplit(source or '')
        match = self._MEDIA_PATH.fullmatch(media.path)
        query = urllib.parse.parse_qs(media.query)
        expires = int_or_none(traverse_obj(query, ('expires', 0)))
        if (not match or media.scheme != 'https' or media.netloc != f'stream.{self._DOMAIN}'
                or not query.get('token') or not expires):
            return None
        height = int(match.group('height'))
        # Labels are unreliable (some posts label the 720p file as 4k), so use the file name.
        return match.group('folder'), expires, {
            'url': source, 'ext': 'mp4', 'format_id': f'{height}p', 'height': height}

    def _player_sources(self, webpage, post_id, slug):
        query = self._search_regex(
            r'''<iframe\b[^>]*\bsrc=["']https://(?:www\.)?%s/wp-content/plugins/clean-tube-player/public/player-x\.php\?q=([\w+/=%%-]+)'''
            % re.escape(self._DOMAIN), webpage, 'player sources', default=None)
        if not query:
            return []
        try:
            player = urllib.parse.parse_qs(base64.b64decode(urllib.parse.unquote(query), validate=True).decode())
        except (binascii.Error, UnicodeDecodeError, ValueError):
            return []
        if traverse_obj(player, ('post_id', 0)) != post_id or traverse_obj(player, ('type', 0)) != 'video':
            raise ExtractorError('The player belongs to a different video', expected=True, video_id=slug)
        sources = []
        for tag in re.findall(r'<source\b[^>]*>', traverse_obj(player, ('tag', 0)) or ''):
            attrs = extract_attributes(tag)
            if attrs.get('type', 'video/mp4') == 'video/mp4':
                sources.append(self._media_source(attrs.get('src')))
        return [source for source in sources if source]

    def _real_extract(self, url):
        slug = urllib.parse.unquote(self._match_id(url)).lower()
        webpage, response = self._download_post(slug)
        page = urllib.parse.urlsplit(response.url)
        if (page.scheme != 'https' or page.netloc not in {self._DOMAIN, f'www.{self._DOMAIN}'}
                or urllib.parse.unquote(page.path).strip('/').lower() != slug):
            raise ExtractorError('The link did not reach the requested public video', expected=True, video_id=slug)
        post_id = self._search_regex(self._POST_ID, webpage, 'post ID', default=None)
        if not post_id:
            raise ExtractorError('This page is not a public video post', expected=True, video_id=slug)

        json_ld = self._search_json_ld(webpage, slug, expected_type='VideoObject', default={})
        declared = [json_ld.get('url'), self._html_search_meta(('contentUrl', 'contentURL'), webpage, default=None)]
        sources = self._player_sources(webpage, post_id, slug)
        if not sources:
            sources = [source for source in map(self._media_source, declared) if source]
        if not sources:
            raise ExtractorError('The page did not declare a supported public video source', expected=True, video_id=slug)

        # Every file must come from the one stream folder that this post declares.
        folders = {folder for folder, _, _ in sources}
        declared_folders = {
            match.group('folder') for match in (
                self._MEDIA_PATH.fullmatch(urllib.parse.urlsplit(value).path) for value in declared if value)
            if match}
        if len(folders) != 1 or (declared_folders and declared_folders != folders):
            raise ExtractorError('The player sources do not match this video', expected=True, video_id=slug)
        # The page cache can keep serving a copy of the post whose links were signed weeks earlier.
        formats = [fmt for _, expires, fmt in sources if expires > time.time()]
        if not formats:
            raise ExtractorError(
                'The site served an old cached copy of this post whose video links have expired',
                expected=True, video_id=slug)
        self._remove_duplicate_formats(formats)

        return {
            'id': post_id,
            'display_id': slug,
            'title': (self._og_search_title(webpage, default=None) or json_ld.get('title')
                      or self._html_search_regex(r'<h1\b[^>]*>([^<]+)</h1>', webpage, 'title', default=slug)),
            'description': json_ld.get('description') or self._og_search_description(webpage, default=None),
            'duration': int_or_none(json_ld.get('duration')) or parse_duration(
                self._html_search_meta('duration', webpage, default=None)),
            'timestamp': json_ld.get('timestamp') or unified_timestamp(
                self._html_search_meta('uploadDate', webpage, default=None)),
            'thumbnail': (traverse_obj(json_ld, ('thumbnails', 0, 'url', {url_or_none}))
                          or url_or_none(self._html_search_meta('thumbnailUrl', webpage, default=None))),
            'formats': formats,
            'http_headers': {'Referer': response.url},
            'age_limit': 18,
        }


class TwelveMilfIE(_CleanTubePlayerIE):
    IE_NAME = '12milf'
    IE_DESC = '12Milf public videos'
    _DOMAIN = '12milf.com'
    _VALID_URL = _CleanTubePlayerIE._url_patterns(_DOMAIN)
