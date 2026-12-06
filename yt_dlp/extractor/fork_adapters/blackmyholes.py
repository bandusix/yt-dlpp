import json
import re

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import str_or_none


class BlackMyHolesIE(InfoExtractor):
    IE_DESC = 'BlackMyHoles public trailers'
    _VALID_URL = r'https?://(?:www\.)?blackmyholes\.com/en/videos/(?P<id>[a-z0-9][a-z0-9-]*)/?(?:[?#]|$)'

    @staticmethod
    def _public_movie(webpage, display_id):
        decoder = json.JSONDecoder()
        chunks = []
        for match in re.finditer(r'<script\b[^>]*>\s*self\.__next_f\.push\(\s*', webpage):
            try:
                data, _ = decoder.raw_decode(webpage, match.end())
            except json.JSONDecodeError:
                continue
            if isinstance(data, list) and len(data) == 2 and data[0] == 1 and isinstance(data[1], str):
                chunks.append(data[1])

        # The page's movie prop can span multiple Next.js Flight script elements.
        flight = ''.join(chunks)
        for match in re.finditer(r'"movie"\s*:\s*(?=\{)', flight):
            try:
                movie, _ = decoder.raw_decode(flight, match.end())
            except json.JSONDecodeError:
                continue
            if movie.get('movieSlug') == display_id:
                return movie
        return {}

    def _real_extract(self, url):
        display_id = self._match_id(url)
        webpage_url = f'https://blackmyholes.com/en/videos/{display_id}'
        webpage = self._download_webpage(webpage_url, display_id)
        movie = self._public_movie(webpage, display_id)
        trailer = movie.get('trailerUrl')
        manifest = trailer.get('sfw') if isinstance(trailer, dict) else None
        if not isinstance(manifest, str) or not re.fullmatch(
                r'https://cdn\.blackmyholes\.com/[\w-]+/[\w-]+/trailer/[\w-]+/master\.m3u8', manifest):
            self.raise_no_formats('This page does not advertise an unsigned public trailer', expected=True)

        video_id = str_or_none(movie.get('movieId')) or display_id
        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            manifest, video_id, 'mp4', m3u8_id='trailer',
            headers={'Referer': webpage_url})
        return {
            'id': video_id,
            'display_id': display_id,
            'title': f'{str_or_none(movie.get("title")) or display_id} (Public trailer)',
            'webpage_url': webpage_url,
            'formats': formats,
            'subtitles': subtitles,
            'age_limit': 18,
        }
