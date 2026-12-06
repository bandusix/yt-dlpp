import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import (
    ExtractorError,
    int_or_none,
    jwt_decode_hs256,
    parse_resolution,
    unified_strdate,
    url_or_none,
)
from yt_dlp.utils.traversal import traverse_obj


class TwistysIE(InfoExtractor):
    IE_NAME = 'twistys'
    IE_DESC = 'Twistys public scene previews'
    _VALID_URL = r'https?://(?:www\.)?twistys\.com/scene/(?P<id>[0-9]+)(?:/[^/?#]+)?/?(?:[?#]|$)'
    _PAGE_HOSTS = ('www.twistys.com', 'twistys.com')
    # The logged-out tour page reads scene data from this anonymous endpoint,
    # authorised only by the visitor instance token embedded in the page.
    _RELEASE_API = 'https://site-api.project1service.com/v2/releases/{}'
    _MEDIA_HOST = 'prog-public-ht.project1content.com'

    def _visitor_token(self, webpage, video_id, page_host):
        instance = self._search_json(
            r'window\.__JUAN\.rawInstance\s*=', webpage, 'public site instance', video_id, default={})
        token = instance.get('jwt') if instance.get('type') == 'tour' else None
        try:
            claims = jwt_decode_hs256(token) if isinstance(token, str) else None
        except ValueError:
            claims = None
        if (not isinstance(claims, dict) or claims.get('sub') != 'instance-api'
                or claims.get('type') != 'tour' or claims.get('hostname') != page_host):
            raise ExtractorError('The page did not provide its public visitor session', expected=True)
        return token

    def _real_extract(self, url):
        video_id = self._match_id(url)
        page = urllib.parse.urlsplit(url)._replace(scheme='https', query='', fragment='').geturl()
        webpage, response = self._download_webpage_handle(page, video_id)
        page_url = response.url
        landing = urllib.parse.urlsplit(page_url)
        if (landing.scheme != 'https' or landing.netloc not in self._PAGE_HOSTS
                or not self.suitable(page_url) or self._match_id(page_url) != video_id):
            raise ExtractorError('The link did not resolve to the requested Twistys scene page', expected=True)

        state = self._search_json(
            r'window\.__JUAN\.initialState\s*=', webpage, 'page state', video_id, default={})
        if state.get('page') != 'Player' or traverse_obj(state, ('location', 'payload', 'releaseId')) != video_id:
            raise ExtractorError('The page is not the public player for the requested scene', expected=True)

        token = self._visitor_token(webpage, video_id, landing.netloc)
        release = traverse_obj(self._download_json(
            self._RELEASE_API.format(video_id), video_id, 'Downloading public scene metadata',
            headers={'Instance': token, 'Referer': page_url, 'Origin': f'https://{landing.netloc}'},
        ), ('result', {dict})) or {}
        if (str(release.get('id')) != video_id or release.get('type') != 'scene'
                or release.get('brand') != 'twistys'):
            raise ExtractorError('The public metadata did not describe the requested scene', expected=True)

        formats = []
        files = traverse_obj(release, ('videos', 'mediabook', 'files', {dict})) or {}
        for key, item in files.items():
            media_url = traverse_obj(item, ('urls', 'view', {url_or_none}))
            media = urllib.parse.urlsplit(media_url or '')
            label = traverse_obj(item, ('label', {str})) or key
            if (media.scheme != 'https' or media.netloc != self._MEDIA_HOST or media.query or media.fragment
                    or not re.fullmatch(r'/(?:[0-9a-f]+/)+mediabook/mediabook_\w+\.mp4', media.path)
                    or not re.fullmatch(r'\w+', label)):
                continue
            formats.append({
                'url': media_url,
                'ext': 'mp4',
                'format_id': f'preview-{label}',
                'format_note': 'Public preview',
                'vcodec': traverse_obj(item, ('codec', {str})),
                'fps': int_or_none(item.get('fps')),
                'filesize': int_or_none(item.get('sizeBytes')),
                **parse_resolution(label),
            })
        if not formats:
            raise ExtractorError('This scene has no public preview video', expected=True)

        json_ld = self._search_json(
            r'''<script\b[^>]*\btype\s*=\s*["']application/ld\+json["'][^>]*>''', webpage,
            'JSON-LD', video_id, default={})
        title = release.get('title') or video_id
        # The release "length" is the full scene's runtime, not the preview's, so no duration is set.
        return {
            'id': video_id,
            'title': f'{title} (Preview)',
            'description': json_ld.get('description') if json_ld.get('name') == release.get('title') else None,
            'thumbnail': traverse_obj(release, (
                'images', 'poster', '0', ('xx', 'xl', 'lg'), 'url', {url_or_none}, any)),
            'upload_date': unified_strdate(release.get('dateReleased')),
            'cast': traverse_obj(release, ('actors', ..., 'name', {str})) or None,
            'age_limit': 18,
            'availability': 'preview',
            'formats': formats,
            'http_headers': {'Referer': page_url},
        }
