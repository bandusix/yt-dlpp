import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.extractor.generic import GenericIE
from yt_dlp.utils import ExtractorError, js_to_json, parse_resolution, url_or_none, urljoin


class TubePartnershipIE(InfoExtractor):
    IE_NAME = 'tubepartnership'
    IE_DESC = 'TubePartnership public video pages'
    _VALID_URL = (
        r'https?://(?:www\.)?(?:sexvid\.xxx|svideos\.xxx)/(?P<id>[\w%-]+)\.html/?(?:[?#]|$)',
        r'https?://(?:www\.)?(?:rat\.xxx|zbporn\.com|zbgalleries\.com)/videos/(?P<id>\d+)/[\w%-]+/?(?:[?#]|$)',
        r'https?://(?:www\.)?hdtube\.porn/videos/(?P<id>[\w%-]+)/?(?:[?#]|$)',
    )
    _PLAYER_FIELDS = re.compile(
        r'''(?m)^[ \t]*(video_id|video_title|video_(?:url|alt_url\d*)(?:_text)?|preview_url|license_code)\s*:\s*'''
        r'''('(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")\s*[,}]?''')

    def _real_extract(self, url):
        display_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, display_id)
        page = urllib.parse.urlsplit(response.url)
        requested_host = (urllib.parse.urlsplit(url).hostname or '').removeprefix('www.')
        domain = (page.hostname or '').removeprefix('www.')
        allowed_hosts = {
            'sexvid.xxx': {'sexvid.xxx', 'svideos.xxx'},
            'svideos.xxx': {'sexvid.xxx', 'svideos.xxx'},
            'zbgalleries.com': {'zbporn.com'},
        }.get(requested_host, {requested_host})
        landing = self._match_valid_url(response.url)
        if (not landing or page.scheme != 'https' or domain not in allowed_hosts
                or urllib.parse.unquote(landing.group('id')) != urllib.parse.unquote(display_id)):
            raise ExtractorError(
                'The link did not reach the requested public video',
                expected=True, video_id=display_id)

        # These pages publish individual string values in a larger player object.
        # Restrict parsing to the fields needed for playback and metadata.
        configs = re.findall(r'(?ms)\bvar\s+flashvars\s*=\s*\{(.*?)^[ \t]*\};', webpage)
        config = configs[-1] if configs else ''
        fields = {}
        for key, value in self._PLAYER_FIELDS.findall(config):
            parsed_value = self._parse_json(
                value, display_id, transform_source=js_to_json, fatal=False)
            if isinstance(parsed_value, str):
                fields[key] = parsed_value

        if domain in {'rat.xxx', 'zbporn.com'} and fields.get('video_id', display_id) != display_id:
            raise ExtractorError('The player belongs to a different video', expected=True, video_id=display_id)

        formats = []
        for key, source in fields.items():
            if not re.fullmatch(r'video_(?:url|alt_url\d*)', key):
                continue
            if source.startswith('function/0/'):
                license_code = fields.get('license_code', '')
                if not re.fullmatch(r'\$?\d{8,32}', license_code):
                    continue
                try:
                    source = GenericIE._kvs_get_real_url(source, license_code)
                except (ValueError, IndexError):
                    continue
            source = url_or_none(urljoin(response.url, source))
            if not source:
                continue
            media = urllib.parse.urlsplit(source)
            if (media.scheme != 'https' or media.netloc not in {domain, f'www.{domain}'}
                    or not media.path.startswith('/get_file/')
                    or not media.path.rstrip('/').lower().endswith('.mp4')):
                continue
            label = fields.get(f'{key}_text', key)
            formats.append({
                'url': source,
                'ext': 'mp4',
                'format_id': label,
                **parse_resolution(label),
            })
        if not formats:
            self.raise_no_formats(
                'The page did not declare a supported public video source',
                expected=True, video_id=display_id)
        self._remove_duplicate_formats(formats)

        return {
            'id': fields.get('video_id') or display_id,
            'display_id': display_id,
            'title': fields.get('video_title') or self._og_search_title(webpage, default=display_id),
            'thumbnail': url_or_none(urljoin(response.url, fields.get('preview_url'))),
            'formats': formats,
            'http_headers': {'Referer': response.url},
            'age_limit': 18,
        }
