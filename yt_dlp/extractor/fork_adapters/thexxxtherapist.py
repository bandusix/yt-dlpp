from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, str_or_none, url_or_none
from yt_dlp.utils.traversal import traverse_obj


class TheXXXTherapistIE(InfoExtractor):
    IE_NAME = 'thexxxtherapist'
    IE_DESC = 'TheXXXTherapist public trailers'
    _VALID_URL = r'https?://(?:www\d*\.)?thexxxtherapist\.com/videos/(?P<id>[\w-]+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        display_id = self._match_id(url)
        webpage = self._download_webpage(url, display_id)
        content = traverse_obj(
            self._search_nextjs_data(webpage, display_id, default={}),
            ('props', 'pageProps', 'content', {dict})) or {}
        trailer_url = url_or_none(content.get('trailer_url'))
        trailer = urlsplit(trailer_url or '')

        if (content.get('in_tour') != 1
                or not traverse_obj(content, ('trailer_status', 'exists', {bool}))
                or trailer.scheme != 'https'
                or trailer.netloc != 'trailers.thexxxtherapist.yppcdn.com'
                or trailer.query or trailer.fragment
                or not trailer.path.lower().endswith('.mp4')):
            raise ExtractorError('No public trailer is available for this scene', expected=True)

        title = content.get('title') or self._og_search_title(webpage, default=display_id)
        return {
            'id': str_or_none(content.get('id')) or display_id,
            'display_id': display_id,
            'title': f'{title} (Trailer)',
            'thumbnail': url_or_none(content.get('trailer_screencap')),
            'age_limit': 18,
            'formats': [{
                'url': trailer_url,
                'format_id': 'trailer',
                'format_note': 'Public trailer',
                'ext': 'mp4',
            }],
        }
