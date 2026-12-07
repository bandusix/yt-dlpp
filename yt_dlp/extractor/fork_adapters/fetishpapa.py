import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import url_or_none
from yt_dlp.utils.traversal import traverse_obj


class FetishPapaIE(InfoExtractor):
    IE_NAME = 'fetishpapa'
    IE_DESC = 'FetishPapa public videos'
    _VALID_URL = r'https?://(?:www\.)?fetishpapa\.com/videos/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        page = urllib.parse.urlsplit(url)._replace(scheme='https', query='', fragment='').geturl()
        webpage, response = self._download_webpage_handle(page, video_id)
        if not self.suitable(response.url) or self._match_id(response.url) != video_id:
            self.raise_no_formats('The link did not resolve to the requested public video', expected=True)

        sources = self._search_json(
            r'\bvar\s+playerConfig\s*=\s*\{\s*sources\s*:\s*', webpage,
            'public player sources', video_id, default={})
        manifest = traverse_obj(sources, ('hlsAuto', {url_or_none}))
        if not manifest:
            self.raise_no_formats('The page does not advertise an HLS source', expected=True)
        media = urllib.parse.urlsplit(manifest)
        if (media.scheme != 'https' or media.netloc != 'cdn.fetishpapa.com'
                or '/media=hls4A/' not in media.path or not media.path.endswith('/_TPL_.mp4')):
            self.raise_no_formats('This page does not advertise a supported public manifest', expected=True)

        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            manifest, video_id, 'mp4', m3u8_id='hls', headers={'Referer': response.url})
        return {
            'id': video_id,
            'title': self._og_search_title(webpage, default=video_id),
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
            'formats': formats,
            'subtitles': subtitles,
            'age_limit': 18,
        }
