import re
from html.parser import HTMLParser
from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import int_or_none, urljoin


class _TrailerPage(HTMLParser):
    def __init__(self, webpage):
        super().__init__()
        self.canonical = []
        self.players = []
        self._player_depth = 0
        self.feed(webpage)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'link' and 'canonical' in (attributes.get('rel') or '').split():
            if canonical := attributes.get('href'):
                self.canonical.append(canonical)
        if tag == 'div':
            if self._player_depth:
                self._player_depth += 1
            elif attributes.get('id') == 'player-rmp':
                self.players.append((attributes, []))
                self._player_depth = 1
        elif (tag == 'source' and self._player_depth == 1
                and attributes.get('type') == 'video/mp4' and attributes.get('src')):
            self.players[-1][1].append(attributes)

    def handle_endtag(self, tag):
        if tag == 'div' and self._player_depth:
            self._player_depth -= 1


class FourKTrailerIE(InfoExtractor):
    IE_NAME = '4k:trailer'
    IE_DESC = 'Public scene trailers on VIP4K and related sites'
    _VALID_URL = (
        r'https?://(?:www\.)?(?P<host>vip4k|black4k|daddy4k|mature4k|old4k|rim4k|shame4k|tutor4k)\.com/'
        r'(?:track/[\w.%~+-]+/)?(?:[a-z]{2}/)?videos/(?:[\w%-]+/)?'
        r'(?P<id>\d+|[\da-fA-F]{8}(?:-[\da-fA-F]{4}){3}-[\da-fA-F]{12})/?(?:[?#]|$)')

    def _real_extract(self, url):
        requested = self._match_valid_url(url)
        host, scene_id = requested.group('host', 'id')
        webpage, response = self._download_webpage_handle(url, scene_id)
        page = _TrailerPage(webpage)
        canonical_url = urljoin(response.url, page.canonical[0]) if len(page.canonical) == 1 else None
        canonical = self._match_valid_url(canonical_url or '')
        final = self._match_valid_url(response.url)
        if (not canonical or canonical.group('host', 'id') != (host, scene_id)
                or not final or final.group('host', 'id') != (host, scene_id)):
            self.raise_no_formats(
                'The page did not identify the requested scene', expected=True, video_id=scene_id)
        if len(page.players) != 1:
            self.raise_no_formats(
                'The scene does not have a public trailer player', expected=True, video_id=scene_id)

        player, sources = page.players[0]
        player_id = player.get('data-set-id')
        numeric = scene_id.isdecimal()
        trailer_script = urlsplit(urljoin(response.url, player.get('data-playerjs-url')) or '')
        if (numeric and player_id != scene_id
                or not numeric and (host != 'vip4k' or not (player_id or '').isdecimal()
                                    or trailer_script.netloc != 'cdn.black4k.com'
                                    or not trailer_script.path.rsplit('/', 1)[-1].startswith(
                                        'playerjs-production-tour-trailer-'))):
            self.raise_no_formats(
                'The public trailer player could not be matched to this scene',
                expected=True, video_id=scene_id)

        formats = []
        for source in sources:
            media_url = urljoin(response.url, source['src'])
            media = urlsplit(media_url or '')
            path = media.path.split('/')
            if media.scheme != 'https' or not media.path.lower().endswith('.mp4'):
                continue
            if numeric:
                if media.netloc != 'video.vip4k.com' or 'trailers' not in path:
                    continue
            elif media.netloc != 'v.black4k.com':
                continue
            quality = (source.get('title') or 'trailer').lower()
            height = 2160 if quality == '4k' else int_or_none(
                self._search_regex(r'^(\d+)p$', quality, 'trailer height', default=None))
            formats.append({
                'url': media_url,
                'ext': 'mp4',
                'format_id': quality,
                'format_note': 'Public trailer',
                'height': height,
            })
        if not formats:
            self.raise_no_formats(
                'The requested scene does not expose a public trailer', expected=True, video_id=scene_id)
        self._remove_duplicate_formats(formats)
        title = self._og_search_title(webpage, default=None) or self._html_extract_title(
            webpage, default=scene_id)
        return {
            'id': scene_id,
            'title': f'{title} (Trailer)',
            'formats': formats,
            'availability': 'preview',
            'http_headers': {'Referer': response.url},
            'age_limit': 18,
        }
