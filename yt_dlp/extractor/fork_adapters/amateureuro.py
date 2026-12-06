import re
from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, extract_attributes, url_or_none


class AmateurEuroIE(InfoExtractor):
    IE_NAME = 'amateureuro'
    IE_DESC = 'AmateurEuro public scene trailers'
    _VALID_URL = r'https?://(?:www\.)?amateureuro\.com/watch/(?P<id>[\w%.-]+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        display_id = self._match_id(url)
        webpage = self._download_webpage(url, display_id)
        video_object = self._search_regex(
            r'''(?is)<div\b[^>]*\bitemtype=["']https?://schema\.org/VideoObject["'][^>]*>(.*?)</div>''',
            webpage, 'scene video metadata', default=None)
        metadata = {}
        for tag in re.findall(r'(?i)<meta\b[^>]*>', video_object or ''):
            attrs = extract_attributes(tag)
            if attrs.get('itemprop') and attrs.get('content'):
                metadata[attrs['itemprop']] = attrs['content']

        trailer_url = url_or_none(metadata.get('contentURL'))
        media = urlsplit(trailer_url or '')
        if (media.scheme != 'https' or media.netloc != 'p.cdnc.letsdoeit.com'
                or not media.path.startswith('/movie/trailer/')
                or media.query or media.fragment or not media.path.lower().endswith('.mp4')):
            raise ExtractorError('The scene did not declare an available public trailer', expected=True)

        title = metadata.get('name') or self._html_extract_title(webpage, default=display_id)
        return {
            'id': display_id,
            'title': f'{title} (Trailer)',
            'thumbnail': url_or_none(metadata.get('thumbnailUrl')),
            'age_limit': 18,
            'formats': [{
                'url': trailer_url,
                'format_id': 'trailer',
                'format_note': 'Public trailer',
                'ext': 'mp4',
            }],
            'http_headers': {'Referer': url},
        }
