import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, get_element_html_by_id, int_or_none, url_or_none


class PublicWatchIE(InfoExtractor):
    IE_NAME = 'publicwatch'
    IE_DESC = 'StiefMutter and Itsrealamateurs public watch pages'
    _VALID_URL = r'https?://(?:www\.)?(?P<site>stiefmutter\.com|itsrealamateurs\.com)/watch/(?P<id>\d+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        site, video_id = self._match_valid_url(url).group('site', 'id')
        webpage, response = self._download_webpage_handle(url, video_id)
        landing = self._match_valid_url(response.url)
        if not landing or landing.group('site', 'id') != (site, video_id):
            raise ExtractorError('The link did not reach the requested video', expected=True)

        player = get_element_html_by_id('tm_pc_player_setup', webpage) or ''
        definitions = self._search_json(
            r'''\b["']?mediaDefinitions["']?\s*:\s*''', player, 'public player formats',
            video_id, contains_pattern=r'\[(?s:.*)\]', default=[])
        headers = {'Referer': response.url}
        formats, seen = [], set()
        for definition in definitions:
            if not isinstance(definition, dict) or definition.get('remote') is not True:
                continue
            kind = definition.get('format')
            endpoint = url_or_none(definition.get('videoUrl'))
            remote = urllib.parse.urlsplit(endpoint or '')
            if (kind not in {'mp4', 'hls'} or remote.scheme != 'https'
                    or remote.netloc not in {site, f'www.{site}'}
                    or remote.path.rstrip('/') != f'/media/{kind}'):
                continue
            entries = self._download_json(endpoint, video_id, fatal=False, headers=headers)
            for entry in entries if isinstance(entries, list) else []:
                if not isinstance(entry, dict) or entry.get('format') != kind:
                    continue
                source = url_or_none(entry.get('videoUrl'))
                media = urllib.parse.urlsplit(source or '')
                if (not source or source in seen or media.scheme != 'https'
                        or media.netloc not in {'ev-ph.ypncdn.com', 'ev-h-ph.ypncdn.com'}):
                    continue
                seen.add(source)
                height = int_or_none(entry.get('quality'))
                format_id = f'{kind}-{height}p' if height else kind
                if kind == 'mp4':
                    formats.append({
                        'url': source, 'ext': 'mp4', 'format_id': format_id, 'height': height,
                    })
                else:
                    for fmt in self._extract_m3u8_formats(
                            source, video_id, 'mp4', m3u8_id=format_id, headers=headers, fatal=False):
                        if not fmt.get('height'):
                            fmt['height'] = height
                        formats.append(fmt)
        if not formats:
            self.raise_no_formats('No public formats in the primary player', expected=True)
        return {
            'id': video_id,
            'title': self._og_search_title(webpage, default=video_id),
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
            'formats': formats,
            'http_headers': headers,
            'age_limit': 18,
        }
