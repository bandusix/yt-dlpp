import urllib.parse

from yt_dlp.extractor.common import InfoExtractor


class ReflectiveDesireIE(InfoExtractor):
    IE_NAME = 'reflectivedesire'
    IE_DESC = 'Reflective Desire public teasers'
    _VALID_URL = r'https?://(?:www\.)?reflectivedesire\.com/videos/(?P<id>[^/?#]+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        display_id = self._match_id(url)
        page = urllib.parse.urlsplit(url)._replace(scheme='https', query='', fragment='').geturl()
        webpage, response = self._download_webpage_handle(page, display_id)
        if not self.suitable(response.url) or self._match_id(response.url) != display_id:
            self.raise_no_formats('The link did not reach the requested video page', expected=True)

        teaser = self._html_search_meta('og:video', webpage, default=None)
        media = urllib.parse.urlsplit(teaser or '')
        name = media.path.rsplit('/', 1)[-1].lower()
        if (media.scheme != 'https' or media.netloc != 'so.reflectivedesire.com'
                or 'teaser' not in name or not name.endswith('.mp4')):
            self.raise_no_formats('This page does not identify a supported public teaser', expected=True)

        title = self._og_search_title(webpage, default=display_id)
        return {
            'id': display_id,
            'title': f'{title} (Teaser)',
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
            'formats': [{'url': teaser, 'ext': 'mp4', 'format_id': 'teaser', 'format_note': 'Public teaser'}],
            'availability': 'preview',
            'http_headers': {'Referer': response.url},
            'age_limit': 18,
        }
