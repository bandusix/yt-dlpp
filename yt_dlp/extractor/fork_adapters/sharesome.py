import re
from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, parse_duration, url_or_none, urljoin
from yt_dlp.utils.traversal import traverse_obj


class ShareSomeIE(InfoExtractor):
    IE_NAME = 'sharesome'
    IE_DESC = 'ShareSome public post previews'
    _VALID_URL = (
        r'https?://(?:www\.)?sharesome\.com/[\w.-]+/post/'
        r'(?P<id>[\da-fA-F]{8}(?:-[\da-fA-F]{4}){3}-[\da-fA-F]{12})/?(?:[?#]|$)'
    )

    def _real_extract(self, url):
        post_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, post_id)
        page_url = response.url
        if (not self.suitable(page_url) or self._match_id(page_url) != post_id
                or not page_url.startswith('https://')
                or re.search(r'(?i)age verification|verify your age',
                             self._html_extract_title(webpage, default='') or '')):
            raise ExtractorError('This post is not available as a public page', expected=True)

        data = self._download_json(
            urljoin(page_url, '/api/posts'), post_id, 'Downloading public post metadata',
            query={'single': post_id},
            headers={'Referer': page_url, 'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest'})
        post = traverse_obj(data, ('data', 0, {dict})) or {}
        if (not traverse_obj(data, ('success', {bool}))
                or post.get('uuid') != post_id or post.get('type') != 'Video'
                or post.get('visible') != 1 or post.get('has_free_preview_trailer') != 1):
            raise ExtractorError('This post did not declare a public video preview', expected=True)

        preview = traverse_obj(post, ('free_preview_video', {dict})) or {}
        preview_url = url_or_none(preview.get('mp4_url'))
        media = urlsplit(preview_url or '')
        if (media.scheme != 'https' or media.netloc != 'videos.sharesome.com'
                or media.query or media.fragment or not media.path.lower().endswith('.mp4')):
            raise ExtractorError('The post did not return an available public MP4 preview', expected=True)

        title = preview.get('title') or f'ShareSome {post_id}'
        return {
            'id': post_id,
            'title': f'{title} (Preview)',
            'duration': parse_duration(preview.get('duration')),
            'age_limit': 18,
            'formats': [{
                'url': preview_url,
                'format_id': 'preview',
                'format_note': 'Public preview',
                'ext': 'mp4',
            }],
            'http_headers': {'Referer': page_url},
        }
