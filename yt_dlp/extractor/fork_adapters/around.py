import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, int_or_none, parse_resolution, url_or_none
from yt_dlp.utils.traversal import traverse_obj


def _decode_turbo_stream(values):
    """Resolve the first frame of a React Router turbo-stream payload.

    The frame is a flat JSON array: objects map "_<key index>" to value indices,
    arrays hold value indices, and negative indices stand for constants such as
    null or undefined. Typed values (deferred promises, dates, ...) are not needed
    here and resolve to None.
    """
    memo = {}

    def resolve(index, depth=0):
        if (not isinstance(index, int) or isinstance(index, bool)
                or not 0 <= index < len(values) or depth > 64):
            return None
        if index in memo:
            return memo[index]
        value = values[index]
        if isinstance(value, dict):
            result = memo[index] = {}
            for key, ref in value.items():
                key_index = int(key[1:]) if re.fullmatch(r'_[0-9]+', key) else -1
                name = values[key_index] if 0 <= key_index < len(values) else None
                if isinstance(name, str):
                    result[name] = resolve(ref, depth + 1)
            return result
        if isinstance(value, list):
            if value and isinstance(value[0], str):
                memo[index] = None
                return None
            result = memo[index] = []
            result.extend(resolve(ref, depth + 1) for ref in value)
            return result
        memo[index] = value
        return value

    return resolve(0)


class AroundIE(InfoExtractor):
    IE_NAME = 'around'
    IE_DESC = 'Around.xxx public videos'
    _VALID_URL = (
        r'https?://(?:www\.)?around\.xxx/(?:[a-z]{2}/[\w-]+/)?videos/(?P<id>[0-9]{1,12})'
        r'/(?P<display_id>[\w-]+)/?(?:[?#]|$)')
    _PAGE_HOSTS = {'around.xxx', 'www.around.xxx'}
    # Around.xxx lists videos from its own KVS server and from these network tubes;
    # each media host is paired with the host of its screenshots.
    _MEDIA_HOSTS = {
        'kvs.around.xxx': 'i.around.xxx',
        'homemade.adult': 'i.homemade.adult',
        'xhand.com': 'i.xhand.com',
        'xozilla.com': 'i.xozilla.com',
        'xtits.com': 'i.xtits.com',
    }
    # Network tubes whose file links answer with a Cloudflare challenge
    _CHALLENGED_HOSTS = {'analdin.com', 'www.analdin.com'}
    _FILE_PATH = re.compile(
        r'/get_file/[0-9]+/[0-9a-f]{32}/(?P<dir>[0-9]+)/(?P<kvs>[0-9]+)/(?P=kvs)(?P<suffix>[\w-]*)\.mp4/?')

    def _real_extract(self, url):
        video_id, display_id = self._match_valid_url(url).group('id', 'display_id')
        webpage, response = self._download_webpage_handle(url, video_id)
        page_url = response.url
        landing = self._match_valid_url(page_url)
        page = urllib.parse.urlsplit(page_url)
        if (not landing or landing.group('id') != video_id
                or page.scheme != 'https' or page.netloc not in self._PAGE_HOSTS):
            raise ExtractorError('The link did not reach the requested video', expected=True)

        payload = self._search_regex(
            r'''\.streamController\.enqueue\(\s*("(?:[^"\\]|\\.)*")\s*\)''',
            webpage, 'page data', default=None)
        frame = self._parse_json(payload, video_id, fatal=False) if payload else None
        values = self._parse_json(frame, video_id, fatal=False) if isinstance(frame, str) else None
        root = _decode_turbo_stream(values) if isinstance(values, list) else None
        video = None
        for route, data in (traverse_obj(root, ('loaderData', {dict})) or {}).items():
            if route.endswith('single-video'):
                video = traverse_obj(data, ('videoData', 'video', {dict}))
                break
        if not video:
            raise ExtractorError('This page does not expose a public video player', expected=True)

        thumbnail = url_or_none(video.get('thumb'))
        thumb = urllib.parse.urlsplit(thumbnail or '')
        thumb_kvs = self._search_regex(
            r'^/contents/videos_sources/[0-9]+/([0-9]+)/', thumb.path, 'screenshot ID', default=None)

        formats, source, challenged = [], None, False
        for entry in traverse_obj(video, ('files', ..., {dict})):
            file_url = url_or_none(entry.get('url'))
            media = urllib.parse.urlsplit(file_url or '')
            challenged = challenged or media.netloc in self._CHALLENGED_HOSTS
            path = self._FILE_PATH.fullmatch(media.path)
            if (not path or media.scheme != 'https' or media.netloc not in self._MEDIA_HOSTS
                    or media.query or media.fragment
                    or int(path.group('dir')) != int(path.group('kvs')) // 1000 * 1000):
                continue
            # All files must belong to the one KVS video that the screenshot also names
            source = source or (media.netloc, thumb_kvs or path.group('kvs'))
            if (media.netloc, path.group('kvs')) != source or (
                    thumb_kvs and thumb.netloc != self._MEDIA_HOSTS[media.netloc]):
                continue
            label = re.sub(r'\.?mp4$', '', entry.get('type') or path.group('suffix') or '').strip('_.-') or 'mp4'
            # The declared size is more reliable than the file label (old "_720p" files can be 240p)
            height = int_or_none(entry.get('height'))
            formats.append({
                'url': file_url,
                'ext': 'mp4',
                'format_id': label,
                'height': height or parse_resolution(label).get('height'),
                'width': int_or_none(entry.get('width')) if height else None,
            })
        if not formats:
            raise ExtractorError(
                'The video files are hosted on analdin.com, which requires solving a Cloudflare challenge'
                if challenged else 'No public MP4 file on the video network was declared for this video',
                expected=True)

        title = video.get('title') if isinstance(video.get('title'), str) else None
        return {
            'id': video_id,
            'display_id': landing.group('display_id') or display_id,
            'title': title or re.sub(r'\s*\|\s*Around\.xxx$', '', self._html_extract_title(webpage, default='')) or video_id,
            'description': video.get('description') or None,
            'thumbnail': thumbnail,
            'like_count': int_or_none(video.get('likes')),
            'tags': traverse_obj(video, ('tags', ..., {str})) or None,
            'categories': traverse_obj(video, ('categories', ..., 'title', {str})) or None,
            'age_limit': 18,
            'formats': formats,
            'http_headers': {'Referer': page_url},
        }
