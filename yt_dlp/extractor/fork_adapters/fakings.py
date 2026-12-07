import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import extract_attributes, urljoin


class FakingsIE(InfoExtractor):
    IE_NAME = 'fakings:trailer'
    IE_DESC = 'Fakings and PePePorn public scene trailers'
    _VALID_URL = r'https?://(?:www\.)?(?P<site>fakings|pepeporn)\.com/(?:[a-z]{2}/)?video/(?P<id>[\w%-]+)/?(?:[?#]|$)'

    @staticmethod
    def _public_player_id(url):
        player = urllib.parse.urlsplit(url or '')
        query = urllib.parse.parse_qs(player.query)
        ids = query.get('file', [])
        if (player.scheme == 'https' and player.netloc == 'player.faknetworks.com'
                and player.path.rstrip('/') == '/tools/player' and len(ids) == 1
                and re.fullmatch(r'[a-zA-Z0-9_-]+', ids[0])):
            return ids[0]

    def _real_extract(self, url):
        site, display_id = self._match_valid_url(url).group('site', 'id')
        webpage, response = self._download_webpage_handle(url, display_id)
        canonical = self._match_valid_url(
            self._og_search_property('url', webpage, default='') or '')
        final = self._match_valid_url(response.url)
        if not canonical or not final or any(
                match.group('site', 'id') != (site, display_id) for match in (canonical, final)):
            self.raise_no_formats(
                'The page did not identify the requested scene', expected=True, video_id=display_id)

        players = {}
        for tag in re.findall(r'(?is)<iframe\b[^>]*>', webpage):
            player_url = urljoin(response.url, extract_attributes(tag).get('src'))
            if player_id := self._public_player_id(player_url):
                players[player_id] = player_url
        if len(players) != 1:
            self.raise_no_formats(
                'The scene does not identify one public trailer', expected=True, video_id=display_id)

        player_id, frame_url = next(iter(players.items()))
        frame, frame_response = self._download_webpage_handle(
            frame_url, display_id, headers={'Referer': response.url})
        if self._public_player_id(frame_response.url) != player_id:
            self.raise_no_formats(
                'The public trailer player changed on redirect', expected=True, video_id=display_id)

        player = self._search_regex(
            r'''(?is)<video\b(?=[^>]*\bid\s*=\s*["']video["'])[^>]*>(.*?)</video>''',
            frame, 'public trailer player', default='')
        formats = []
        for tag in re.findall(r'(?is)<source\b[^>]*>', player):
            attributes = extract_attributes(tag)
            media_url = urljoin(frame_response.url, attributes.get('src'))
            media = urllib.parse.urlsplit(media_url or '')
            path = urllib.parse.unquote(media.path)
            if (attributes.get('type') != 'video/mp4' or media.scheme != 'https'
                    or media.netloc != 's3.eu-west-par.io.cloud.ovh.net'
                    or not path.startswith(f'/nopor-videos/{site}/')
                    or any(part in {'.', '..'} for part in path.split('/'))
                    or not path.lower().endswith('.mp4')):
                continue
            formats.append({
                'url': media_url,
                'ext': 'mp4',
                'format_id': (attributes.get('title') or 'trailer').lower(),
                'format_note': 'Public trailer',
            })
        if not formats:
            self.raise_no_formats(
                'The public player did not declare a trailer', expected=True, video_id=display_id)
        self._remove_duplicate_formats(formats)
        return {
            'id': display_id,
            'title': f'{self._og_search_title(webpage, default=display_id)} (Trailer)',
            'formats': formats,
            'availability': 'preview',
            'http_headers': {'Referer': frame_response.url},
            'age_limit': 18,
        }
