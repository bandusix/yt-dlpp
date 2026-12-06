import re
from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import int_or_none, js_to_json, url_or_none


class LifeSelectorIE(InfoExtractor):
    IE_NAME = 'lifeselector:trailer'
    IE_DESC = 'LifeSelector public game trailers'
    _VALID_URL = r'https?://(?:www\.)?lifeselector\.com/game/(?P<id>\d+)/[\w%-]+/?(?:[?#]|$)'

    def _real_extract(self, url):
        game_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, game_id)
        canonical = self._match_valid_url(
            self._og_search_property('url', webpage, default='') or '')
        final = self._match_valid_url(response.url)
        if not canonical or not final or any(
                match.group('id') != game_id for match in (canonical, final)):
            self.raise_no_formats(
                'The page did not identify the requested game', expected=True, video_id=game_id)

        # Read only the sources passed to the visible trailer player.
        assignments = []
        for script in re.findall(r'(?is)<script\b[^>]*>(.*?)</script>', webpage):
            match = re.search(r'''\bVodPlayer\(\s*["']trailer_player["']\s*,\s*sources\b''', script)
            if match:
                assignments.extend(re.findall(
                    r'(?is)\bsources\.push\(\s*(\{[^{}]*\})\s*\);', script[:match.start()]))

        formats, subtitles = [], {}
        for assignment in assignments:
            item = self._parse_json(assignment, game_id, transform_source=js_to_json, fatal=False) or {}
            media_url = url_or_none(item.get('url'))
            media = urlsplit(media_url or '')
            if (media.scheme != 'https'
                    or not re.fullmatch(r'public\d+-content\.cdn-medias\.com', media.netloc)):
                continue
            if media.path.lower().endswith('.m3u8'):
                stream_formats, stream_subtitles = self._extract_m3u8_formats_and_subtitles(
                    media_url, game_id, ext='mp4', m3u8_id='hls', fatal=False)
                formats.extend(stream_formats)
                self._merge_subtitles(stream_subtitles, target=subtitles)
            elif media.path.lower().endswith('.mp4'):
                formats.append({
                    'url': media_url,
                    'ext': 'mp4',
                    'format_id': item.get('label') or 'trailer',
                    'format_note': 'Public trailer',
                    'height': int_or_none(item.get('resolution')),
                })
        if not formats:
            self.raise_no_formats(
                'The game does not expose a public trailer', expected=True, video_id=game_id)
        self._remove_duplicate_formats(formats)
        return {
            'id': game_id,
            'title': f'{self._og_search_title(webpage, default=game_id)} (Trailer)',
            'formats': formats,
            'subtitles': subtitles,
            'availability': 'preview',
            'age_limit': 18,
        }
