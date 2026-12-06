import urllib.parse

from ..common import InfoExtractor
from ...utils import ExtractorError, url_or_none
from ...utils.traversal import traverse_obj


class _PublicPreviewIE(InfoExtractor):
    _VIDEO_PATH = r'/video/(?P<id>[0-9]{1,18})(?:/[^/?#]+)?/?(?:[?#]|$)'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        _, response = self._download_webpage_handle(url, video_id, note='Resolving the public video page')
        page_url = response.url
        match = self._match_valid_url(page_url)
        page = urllib.parse.urlsplit(page_url)
        if (not match or match.group('id') != video_id
                or page.scheme != 'https' or page.netloc not in self._PAGE_HOSTS):
            raise ExtractorError('The link did not reach the requested public video page', expected=True)

        scene_id = int(video_id)
        # The public scene API groups IDs in million and thousand directories.
        endpoint = urllib.parse.urljoin(
            page_url, f'/api/json/video/86400/{scene_id // 1_000_000 * 1_000_000}/'
            f'{scene_id // 1000 * 1000}/{video_id}.json')
        data = self._download_json(endpoint, video_id, headers={'Referer': page_url})
        scene = traverse_obj(data, ('video', {dict})) or {}
        if (str(scene.get('video_id')) != video_id or str(scene.get('status_id')) != '1'
                or str(scene.get('is_private')) != '0'):
            raise ExtractorError('The metadata did not identify the requested public video', expected=True)

        source = traverse_obj(scene, ('pv', {str}))
        thumbnail = traverse_obj(scene, ('thumb', {url_or_none}))
        preview_url = url_or_none(f'https://{source}') if source else None
        preview = urllib.parse.urlsplit(preview_url or '')
        if (preview.scheme != 'https' or preview.netloc not in self._PREVIEW_HOSTS
                or preview.query or preview.fragment or video_id not in preview.path.split('/')
                or not preview.path.lower().endswith('.mp4')):
            raise ExtractorError('No public MP4 preview was declared for this video', expected=True)

        return {
            'id': video_id,
            'title': f'{scene.get("title") or video_id} (Preview)',
            'thumbnail': thumbnail,
            'age_limit': 18,
            'availability': 'preview',
            'formats': [{'url': preview_url, 'ext': 'mp4', 'format_id': 'preview', 'format_note': 'Public preview'}],
            'http_headers': {'Referer': page_url},
        }


class XMilfIE(_PublicPreviewIE):
    IE_NAME = 'xmilf:preview'
    IE_DESC = 'XMILF public previews'
    _VALID_URL = r'https?://(?:www\.)?(?:xmilf\.com|vid-xm\.com)' + _PublicPreviewIE._VIDEO_PATH
    _PAGE_HOSTS = {'xmilf.com', 'www.xmilf.com'}
    _PREVIEW_HOSTS = {'pv.xmilf.com'}


class BDSMXIE(_PublicPreviewIE):
    IE_NAME = 'bdsmx:preview'
    IE_DESC = 'BDSMX public previews'
    _VALID_URL = r'https?://(?:(?:www\.)?(?:bdsmx\.tube|vid-bx\.com)|bdsmx-porn\.com)' + _PublicPreviewIE._VIDEO_PATH
    _PAGE_HOSTS = {'bdsmx.tube', 'www.bdsmx.tube', 'bdsmx-porn.com'}
    _PREVIEW_HOSTS = {'pv1.bdsmx-porn.com'}
