import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, str_or_none, url_or_none
from yt_dlp.utils.traversal import traverse_obj


class NextTrailersIE(InfoExtractor):
    IE_NAME = 'nexttrailers'
    IE_DESC = 'JohnnyRapid, UpskirtJerk, MissMalorieSwitch and RickysRoom public trailers'
    _VALID_URL = (
        r'https?://(?P<host>(?:www\d*\.)?(?:johnnyrapid|wankitnow)\.com|(?:register\.)?upskirtjerk\.com'
        r'|(?:www\.|register\.)?missmalorieswitch\.com|(?P<rickys>(?:www\.|register\.)?rickysroom\.com))/'
        r'(?:track/[^/?#]+/)?(?P<route>(?(rickys)(?:videos|tube)|videos))/(?P<id>[\w%-]+)/?(?:[?#]|$)'
    )
    _PUBLISHERS = {
        'johnnyrapid.com': ('johnnyrapid.com', 'johnnyrapid.com', 'trailers.edwardjames.yppcdn.com'),
        'upskirtjerk.com': ('upskirtjerk.com', 'wankitnow.com', 'c74bdae05c.mjedge.net'),
        'wankitnow.com': ('upskirtjerk.com', 'wankitnow.com', 'c74bdae05c.mjedge.net'),
        'missmalorieswitch.com': ('missmalorieswitch.com', 'missmalorieswitch.com', 'trailers.missmalorieswitch.yppcdn.com'),
        'rickysroom.com': ('rickysroom.com', 'rickysroom.com', 'c75f01fa27.mjedge.net'),
    }

    def _real_extract(self, url):
        match = self._match_valid_url(url)
        display_id = urllib.parse.unquote(match.group('id'))
        publisher = '.'.join(match.group('host').split('.')[-2:])
        site_domain, canonical_host, trailer_host = self._PUBLISHERS[publisher]

        webpage, response = self._download_webpage_handle(url, display_id)
        landing = urllib.parse.urlsplit(response.url)
        landing_host = landing.hostname or ''
        landing_scene = self._match_valid_url(f'https://{landing_host}/{landing.path.lstrip("/")}')
        if (landing.scheme != 'https' or landing.username or landing.password or not landing_scene
                or urllib.parse.unquote(landing_scene.group('id')) != display_id
                or '.'.join(landing_host.split('.')[-2:]) not in (site_domain, canonical_host)):
            raise ExtractorError('This link did not resolve to the public scene page', expected=True)

        canonical_url = self._og_search_url(webpage, default='')
        if site_domain == 'rickysroom.com':
            canonical_url = self._html_search_regex(
                r'''(?is)<link\b(?=[^>]*\brel\s*=\s*["']canonical["'])[^>]*\bhref\s*=\s*["']([^"']+)''',
                webpage, 'canonical scene URL', default=canonical_url)
        canonical = urllib.parse.urlsplit(canonical_url or '')
        if (canonical.scheme != 'https' or canonical.netloc != canonical_host
                or urllib.parse.unquote(canonical.path.rstrip('/')) != f'/{landing_scene.group("route")}/{display_id}'
                or canonical.query or canonical.fragment):
            raise ExtractorError('The page did not declare the expected canonical scene', expected=True)

        data = self._search_nextjs_data(webpage, display_id, default={})
        page_props = traverse_obj(data, ('props', 'pageProps', {dict})) or {}
        content = traverse_obj(page_props, ('content', {dict})) or {}
        trailer_url = url_or_none(content.get('trailer_url'))
        trailer = urllib.parse.urlsplit(trailer_url or '')
        trailer_exists = traverse_obj(content, ('trailer_status', 'exists', {bool}))
        if trailer_exists is None and site_domain == 'rickysroom.com' and landing_scene.group('route') == 'tube':
            # The public tube route repeats the same scene and trailer under original_content.
            original = traverse_obj(page_props, ('original_content', {dict})) or {}
            trailer_exists = content.get('id') is not None and all(
                original.get(field) == content.get(field)
                for field in ('site_domain', 'id', 'slug', 'trailer_url'))
        if (content.get('site_domain') != site_domain or content.get('slug') != display_id
                or content.get('is_published') != 1 or content.get('in_tour') != 1
                or not trailer_exists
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
            'availability': 'preview',
            'formats': [{
                'url': trailer_url,
                'format_id': 'trailer',
                'format_note': 'Public trailer',
                'ext': 'mp4',
            }],
        }
