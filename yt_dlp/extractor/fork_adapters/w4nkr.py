import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import extract_attributes, float_or_none, int_or_none


class W4nkrIE(InfoExtractor):
    IE_NAME = 'w4nkr'
    IE_DESC = 'Sites using the W4NKR public video player'
    _VALID_URL = r'''(?x)https?://(?:www\.)?(?:
        bigassz|bondagevidz|ebvids|hard3r|japflaps|lustles|maturekinkys|
        pornfant|povpoof|public-porno
    )\.com/video/(?P<id>\d+)(?:[/?#]|$)'''

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, video_id)
        match = self._match_valid_url(response.url)
        if not match or match.group('id') != video_id:
            self.raise_no_formats(
                'The request did not reach the requested video page',
                expected=True, video_id=video_id)

        player_tag = self._search_regex(
            r'''(?is)<(?:div|video)\b(?=[^>]*\bid\s*=\s*["']player["'])[^>]*>''',
            webpage, 'video player', group=0, default='')
        player = extract_attributes(player_tag)
        formats = []
        if player.get('data-id') == video_id:
            sources = self._parse_json(
                player.get('data-sources') or '{}', video_id, fatal=False)
            if isinstance(sources, dict):
                for quality, source in sources.items():
                    if not isinstance(source, str):
                        continue
                    try:
                        stream = urllib.parse.urlsplit(source)
                        valid_url = (
                            stream.scheme == 'https' and stream.port in (None, 443)
                            and not stream.username and not stream.password
                            and re.fullmatch(r'cdn\d+\.w4nkr\.com', stream.hostname or '')
                            and stream.path.lower().endswith('.mp4'))
                    except ValueError:
                        continue
                    if valid_url:
                        formats.append({
                            'url': source,
                            'format_id': quality,
                            'ext': 'mp4',
                            'height': int_or_none(quality.removesuffix('p')),
                        })
        if not formats:
            self.raise_no_formats(
                'The page did not provide a public video source',
                expected=True, video_id=video_id)
        self._remove_duplicate_formats(formats)

        info = self._search_json_ld(webpage, video_id, expected_type='VideoObject', default={})
        info.pop('url', None)
        info.pop('ext', None)
        page_url = urllib.parse.urlsplit(response.url)
        return {
            **info,
            'id': video_id,
            'title': info.get('title') or player.get('data-title') or self._og_search_title(webpage),
            'duration': info.get('duration') or float_or_none(player.get('data-duration')),
            'formats': formats,
            'http_headers': {'Referer': f'{page_url.scheme}://{page_url.netloc}/'},
            'age_limit': 18,
        }
