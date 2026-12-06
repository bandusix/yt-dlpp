import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.extractor.generic import GenericIE
from yt_dlp.utils import (
    ExtractorError,
    int_or_none,
    js_to_json,
    parse_duration,
    parse_resolution,
    url_or_none,
    urljoin,
)
from yt_dlp.utils.traversal import traverse_obj


class _KVSNamedPlayerIE(InfoExtractor):
    """KVS pages that pass a randomly named flashvars object to kt_player()"""
    _PLAYER_CALL = re.compile(
        r'''(?x)\bkt_player\(\s*['"]kt_player['"]\s*,
            (?:\s*(?:'[^'\n]*'|"[^"\n]*")\s*,){3}
            \s*(?P<name>[A-Za-z_$][\w$]*)\s*\)''')
    _PLAYER_FIELD = re.compile(
        r'''(?:^|,)\s*(?P<key>[A-Za-z_$][\w$]*)\s*:\s*'''
        r'''(?P<value>'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")\s*(?=,|$)''')
    _WANTED_FIELDS = re.compile(
        r'video_id|video_title|video_(?:url|alt_url\d*)(?:_text)?|preview_url|license_code|duration')

    def _player_fields(self, webpage, video_id):
        name = self._search_regex(self._PLAYER_CALL, webpage, 'player configuration name', default=None, group='name')
        body = name and self._search_regex(
            rf'(?s)\bvar\s+{re.escape(name)}\s*=\s*\{{(.*?)\}}\s*;', webpage,
            'public player configuration', default=None)
        if not body:
            raise ExtractorError('This page does not expose the public video player', expected=True)
        fields = {}
        for match in self._PLAYER_FIELD.finditer(body.strip()):
            key = match.group('key')
            if not self._WANTED_FIELDS.fullmatch(key):
                continue
            value = self._parse_json(match.group('value'), video_id, transform_source=js_to_json, fatal=False)
            if isinstance(value, str):
                fields[key] = value
        return fields

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, video_id)
        page_url = response.url
        page = urllib.parse.urlsplit(page_url)
        landing = self._match_valid_url(page_url)
        if not landing or landing.group('id') != video_id or page.scheme != 'https':
            raise ExtractorError('The link did not reach the requested public video', expected=True)

        fields = self._player_fields(webpage, video_id)
        if fields.get('video_id') != video_id:
            raise ExtractorError('The player belongs to a different video', expected=True)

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
            source = url_or_none(urljoin(page_url, source))
            media = urllib.parse.urlsplit(source or '')
            parts = media.path.rstrip('/').split('/')
            # /get_file/<server>/<hash>/<group>/<video_id>/<video_id>[_<quality>].mp4/
            if (not source or media.scheme != 'https' or media.netloc != page.netloc
                    or len(parts) < 4 or parts[1] != 'get_file' or parts[-2] != video_id
                    or not re.fullmatch(rf'{video_id}(?:_\w+)?\.mp4', parts[-1], re.ASCII)):
                continue
            label = fields.get(f'{key}_text') or ''
            resolution = parse_resolution(label) or parse_resolution(parts[-1])
            formats.append({
                'url': source,
                'ext': 'mp4',
                'format_id': label or (f'{resolution["height"]}p' if resolution.get('height') else key),
                **resolution,
            })
        if not formats:
            raise ExtractorError('The page did not declare a supported public video source', expected=True)
        self._remove_duplicate_formats(formats)

        json_ld = traverse_obj(self._search_json_ld(webpage, video_id, default={}), {
            'title': ('title', {str}),
            'description': ('description', {str}),
            'duration': ('duration', {int_or_none}),
            'timestamp': ('timestamp', {int_or_none}),
        })
        return {
            **json_ld,
            'id': video_id,
            'display_id': landing.groupdict().get('display_id'),
            'title': fields.get('video_title') or json_ld.get('title') or self._og_search_title(webpage, default=video_id),
            'duration': parse_duration(fields.get('duration')) or json_ld.get('duration'),
            'thumbnail': url_or_none(urljoin(page_url, fields.get('preview_url'))),
            'formats': formats,
            'http_headers': {'Referer': page_url},
            'age_limit': 18,
        }


class JuicyVidIE(_KVSNamedPlayerIE):
    IE_NAME = 'juicyvid'
    IE_DESC = 'JuicyVid public videos'
    _VALID_URL = r'https?://(?:www\.)?juicyvid\.com/video/(?P<id>\d+)(?:/(?P<display_id>[\w-]+))?/?(?:[?#]|$)'


class LetsPornIE(_KVSNamedPlayerIE):
    IE_NAME = 'letsporn'
    IE_DESC = 'Letsporn public videos'
    _VALID_URL = r'https?://(?:(?:www|[a-z]{2})\.)?letsporn\.com/(?P<display_id>[\w-]+)-(?P<id>\d+)/?(?:[?#]|$)'
