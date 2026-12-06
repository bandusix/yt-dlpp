import binascii
import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.extractor.txxx import decode_base64
from yt_dlp.utils import ExtractorError, int_or_none, parse_duration, url_or_none, urljoin
from yt_dlp.utils.traversal import traverse_obj


class AbXXXIE(InfoExtractor):
    IE_NAME = 'abxxx'
    IE_DESC = 'AbXXX public videos'
    # abxxx.tube links redirect to the same video on abxxx.com
    _VALID_URL = r'https?://(?:www\.)?abxxx\.(?:com|tube)/video/(?P<id>[0-9]{1,12})(?:/(?P<display_id>[\w-]+))?/?(?:[?#]|$)'
    _PAGE_HOSTS = {'abxxx.com', 'www.abxxx.com'}

    def _real_extract(self, url):
        video_id, display_id = self._match_valid_url(url).group('id', 'display_id')
        _, response = self._download_webpage_handle(url, video_id, note='Resolving the public video page')
        page_url = response.url
        landing = self._match_valid_url(page_url)
        page = urllib.parse.urlsplit(page_url)
        if (not landing or landing.group('id') != video_id
                or page.scheme != 'https' or page.netloc not in self._PAGE_HOSTS):
            raise ExtractorError('The link did not reach the requested public video page', expected=True)

        headers = {'Referer': page_url, 'X-Requested-With': 'XMLHttpRequest'}
        number = int(video_id)
        metadata = self._download_json(
            urljoin(page_url, f'/api/json/video/86400/{number // 1_000_000 * 1_000_000}/'
                              f'{number // 1000 * 1000}/{video_id}.json'),
            video_id, note='Downloading video metadata', headers=headers)
        video = traverse_obj(metadata, ('video', {dict})) or {}
        if (str(video.get('video_id')) != video_id or str(video.get('status_id')) != '1'
                or str(video.get('is_private')) != '0'):
            raise ExtractorError('The metadata did not identify the requested public video', expected=True)

        files = self._download_json(
            urljoin(page_url, '/api/videofile.php'), video_id, note='Downloading video file list',
            query={'video_id': video_id, 'lifetime': '8640000'}, headers=headers)
        if not isinstance(files, list):
            raise ExtractorError(
                f'The site did not list public video files: {traverse_obj(files, "msg") or "no data"}',
                expected=True)

        file_path = re.compile(
            rf'/get_file/[0-9]+/[0-9a-f]+/{number // 1000 * 1000}/{video_id}/{video_id}(?:_(?P<suffix>[a-z0-9]+))?\.mp4/?')
        formats, has_trailer = [], False
        for quality, entry in enumerate(files):
            encoded = traverse_obj(entry, ('video_url', {str}))
            try:
                source = url_or_none(urljoin(page_url, decode_base64(encoded))) if encoded else None
            except (binascii.Error, UnicodeDecodeError, ValueError):
                source = None
            media = urllib.parse.urlsplit(source or '')
            path = file_path.fullmatch(media.path)
            if media.scheme != 'https' or media.netloc not in self._PAGE_HOSTS or not path:
                continue
            label = re.sub(r'\.mp4$', '', traverse_obj(entry, ('format', {str})) or '').strip('._') or 'mp4'
            if 'tr' in (label, path.group('suffix')):
                # A few-second teaser file that is listed alongside the full video
                has_trailer = True
                continue
            formats.append({
                'url': source,
                'ext': 'mp4',
                'format_id': label,
                'quality': quality,
            })
        if not formats:
            raise ExtractorError(
                'Only a teaser file was declared for this video' if has_trailer
                else 'No public MP4 file was declared for this video', expected=True)

        return {
            'id': video_id,
            'display_id': video.get('dir') or display_id,
            'title': video.get('title') or display_id or video_id,
            'description': video.get('description') or None,
            'duration': parse_duration(video.get('duration')),
            'uploader': traverse_obj(video, ('user', 'username', {str})),
            'view_count': traverse_obj(video, ('statistics', 'viewed', {int_or_none})),
            'thumbnail': traverse_obj(video, ('thumbsrc', {url_or_none})),
            'age_limit': 18,
            'formats': formats,
            'http_headers': {'Referer': page_url},
        }
