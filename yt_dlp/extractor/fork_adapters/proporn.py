import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, js_to_json, parse_duration, url_or_none, urljoin
from yt_dlp.utils.traversal import traverse_obj


class _PublicPlayerConfigIE(InfoExtractor):
    _MATCH_PAGE_VIDEO_ID = True

    def _real_extract(self, url):
        webpage, response = self._download_webpage_handle(url, self._match_id(url))
        video_url = response.url
        page_id = self._search_regex(
            f'^{self._VIDEO_URL}', video_url, 'published video ID', default=None, group='id')
        if not page_id or urllib.parse.urlsplit(video_url).scheme != 'https':
            raise ExtractorError('The link did not resolve to a public video page', expected=True)

        video_id, config, formats = self._download_public_player(webpage, video_url, page_id)
        return {
            'id': video_id,
            'title': config.get('title') or self._html_extract_title(webpage, default=video_id),
            'duration': parse_duration(config.get('duration')),
            'thumbnail': url_or_none(config.get('poster')),
            'age_limit': 18,
            'formats': formats,
            'http_headers': {'Referer': video_url},
        }

    def _download_public_player(self, webpage, video_url, page_id):
        player_data = self._search_regex(
            r'''(?x)\bconfigUrl\s*:\s*['"]/player_config_json/['"]\s*,\s*
                    configData\s*:\s*(\{[^{}]*\})''',
            webpage, 'public player configuration', default=None)
        if not player_data:
            raise ExtractorError('This page does not expose the public video player', expected=True)
        query = self._parse_json(player_data, page_id, transform_source=js_to_json)
        if not isinstance(query, dict):
            raise ExtractorError('The public player did not declare video metadata', expected=True)
        video_id = str(query.get('vid') or '')
        if (not video_id.isascii() or not video_id.isdecimal() or query.get('embed') != 0
                or (self._MATCH_PAGE_VIDEO_ID and video_id != page_id)):
            raise ExtractorError('The public player does not match the requested video', expected=True)

        config = self._download_json(
            urljoin(video_url, '/player_config_json/'), video_id,
            note='Downloading public player metadata',
            query={key: query.get(key) if query.get(key) is not None else ''
                   for key in ('vid', 'aid', 'domain_id', 'embed', 'ref', 'check_speed')},
            headers={'Referer': video_url, 'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'})
        formats = []
        media_host = f'gcdn.{urllib.parse.urlsplit(video_url).hostname.removeprefix("www.")}'
        for quality, format_id in enumerate(('lq', 'hq', '4k')):
            file_url = traverse_obj(config, ('files', format_id, {url_or_none}))
            if not file_url:
                continue
            media = urllib.parse.urlsplit(file_url)
            if (media.scheme == 'https' and media.netloc == media_host
                    and media.path.lower().endswith('.mp4')):
                formats.append({'url': file_url, 'format_id': format_id, 'ext': 'mp4', 'quality': quality})
        if not formats:
            raise ExtractorError('No public video formats were returned by the player', expected=True)

        return video_id, config, formats


class ProPornIE(_PublicPlayerConfigIE):
    IE_NAME = 'proporn'
    IE_DESC = 'ProPorn public videos'
    _VIDEO_URL = r'https?://(?:www\.)?proporn\.club/video/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'
    _VALID_URL = (
        _VIDEO_URL,
        r'https?://(?:www\.)?prpvid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )


class IcePornIE(_PublicPlayerConfigIE):
    IE_NAME = 'iceporn'
    IE_DESC = 'IcePorn public videos'
    _VIDEO_URL = r'https?://(?:www\.)?iceporn\.com/video/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'
    _VALID_URL = (
        _VIDEO_URL,
        r'https?://(?:www\.)?icpvid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )


class WinPornIE(_PublicPlayerConfigIE):
    IE_NAME = 'winporn'
    IE_DESC = 'WinPorn public videos'
    _VIDEO_URL = r'https?://(?:www\.)?winporn\.com/video/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'
    _VALID_URL = (
        _VIDEO_URL,
        r'https?://(?:www\.)?wnvid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )


class PornLibIE(_PublicPlayerConfigIE):
    IE_NAME = 'pornlib'
    IE_DESC = 'PornLib public videos'
    _MATCH_PAGE_VIDEO_ID = False
    _VIDEO_URL = r'https?://(?:www\.)?pornlib\.com/video/(?P<id>[^/?#]+)/?(?:[?#]|$)'
    _VALID_URL = (
        _VIDEO_URL,
        r'https?://(?:www\.)?prlvid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )


class VipTubeIE(_PublicPlayerConfigIE):
    IE_NAME = 'viptube'
    IE_DESC = 'VipTube public videos'
    _VIDEO_URL = r'https?://(?:www\.)?viptube\.com/video/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'
    _VALID_URL = (
        _VIDEO_URL,
        r'https?://(?:www\.)?vptvid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )


class TubeOnIE(_PublicPlayerConfigIE):
    IE_NAME = 'tubeon'
    IE_DESC = 'TubeOn public videos'
    _VIDEO_URL = r'https?://(?:www\.)?tubeon\.com/video/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'
    _VALID_URL = (
        _VIDEO_URL,
        r'https?://(?:www\.)?tbnvid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )


class VivaTubeIE(_PublicPlayerConfigIE):
    IE_NAME = 'vivatube'
    IE_DESC = 'VivaTube public videos'
    _VIDEO_URL = r'https?://(?:www\.)?vivatube\.com/video/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'
    _VALID_URL = (
        _VIDEO_URL,
        r'https?://(?:www\.)?vvtvid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )


class HD21IE(_PublicPlayerConfigIE):
    IE_NAME = 'hd21'
    IE_DESC = 'HD21 public videos'
    _VIDEO_URL = r'https?://(?:www\.)?hd21\.com/video/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'
    _VALID_URL = (
        _VIDEO_URL,
        r'https?://(?:www\.)?h21vid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )
