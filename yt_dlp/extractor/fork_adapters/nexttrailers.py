from urllib.parse import unquote, urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, str_or_none, url_or_none
from yt_dlp.utils.traversal import traverse_obj


class NextTrailersIE(InfoExtractor):
    IE_NAME = 'nexttrailers'
    IE_DESC = 'JohnnyRapid and UpskirtJerk public trailers'
    _VALID_URL = (
        r'https?://(?P<host>(?:www\d*\.)?(?:johnnyrapid|wankitnow)\.com|(?:register\.)?upskirtjerk\.com)/'
        r'(?:track/[^/?#]+/)?videos/(?P<id>[\w%-]+)/?(?:[?#]|$)'
    )
    _PUBLISHERS = {
        'johnnyrapid.com': ('johnnyrapid.com', 'johnnyrapid.com', 'trailers.edwardjames.yppcdn.com'),
        'upskirtjerk.com': ('upskirtjerk.com', 'wankitnow.com', 'c74bdae05c.mjedge.net'),
        'wankitnow.com': ('upskirtjerk.com', 'wankitnow.com', 'c74bdae05c.mjedge.net'),
    }

    def _real_extract(self, url):
        match = self._match_valid_url(url)
        display_id = unquote(match.group('id'))
        publisher = '.'.join(match.group('host').split('.')[-2:])
        site_domain, canonical_host, trailer_host = self._PUBLISHERS[publisher]

        webpage, response = self._download_webpage_handle(url, display_id)
        landing = urlsplit(response.url)
        landing_host = landing.hostname or ''
        landing_scene = self._match_valid_url(f'https://{landing_host}/{landing.path.lstrip("/")}')
        if (landing.scheme != 'https' or landing.username or landing.password or not landing_scene
                or unquote(landing_scene.group('id')) != display_id
                or '.'.join(landing_host.split('.')[-2:]) not in (site_domain, canonical_host)):
            raise ExtractorError('This link did not resolve to the public scene page', expected=True)

        canonical = urlsplit(self._og_search_url(webpage, default='') or '')
        if (canonical.scheme != 'https' or canonical.netloc != canonical_host
                or unquote(canonical.path.rstrip('/')) != f'/videos/{display_id}'
                or canonical.query or canonical.fragment):
            raise ExtractorError('The page did not declare the expected canonical scene', expected=True)

        data = self._search_nextjs_data(webpage, display_id, default={})
        content = traverse_obj(data, ('props', 'pageProps', 'content', {dict})) or {}
        trailer_url = url_or_none(content.get('trailer_url'))
        trailer = urlsplit(trailer_url or '')
        if (content.get('site_domain') != site_domain or content.get('slug') != display_id
                or content.get('is_published') != 1 or content.get('in_tour') != 1
                or not traverse_obj(content, ('trailer_status', 'exists', {bool}))
                or trailer.scheme != 'https' or trailer.netloc != trailer_host
                or trailer.query or trailer.fragment or not trailer.path.lower().endswith('.mp4')):
            raise ExtractorError('This scene did not declare an available public MP4 trailer', expected=True)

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
