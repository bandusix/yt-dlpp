import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, extract_attributes


class PublicClipIE(InfoExtractor):
    IE_NAME = 'publicclip'
    IE_DESC = 'Primary public MP4 clips'
    _VALID_URL = (
        r'https?://(?:www\.)?babestare\.com/videos/(?P<id>\d+)/[\w%-]+/?(?:[?#]|$)',
        r'''(?x)https?://(?:www\.)?(?:manupfilms|submissed|sweetfemdom)\.com/
            clip\.php\?(?:[^#&]+&)*?id=(?P<id>\d+)(?:[&#]|$)''',
        r'https?://(?:www\.)?(?:manupfilms|submissed|sweetfemdom)\.com/clip/(?P<id>\d+)/[\w%-]+/?(?:[?#]|$)',
    )
    _VIDEO_RE = re.compile(r'(?is)(<video\b[^>]*>)((?:(?!<video\b).)*?)</video\s*>')

    def _primary_url(self, webpage, host, video_id):
        formats = set()
        for opening, contents in self._VIDEO_RE.findall(webpage):
            player = extract_attributes(opening)
            classes = player.get('class', '').split()
            mp4_sources = [
                attrs for tag in re.findall(r'(?is)<source\b[^>]*>', contents)
                if (attrs := extract_attributes(tag)).get('type', 'video/mp4') == 'video/mp4'
            ]
            if host == 'babestare.com':
                if (player.get('id') != f'video-player-{video_id}'
                        or player.get('data-video-id') != video_id or 'bs-player-video' not in classes):
                    continue
                sources = [src.get('src') for src in mp4_sources if src.get('type') == 'video/mp4']
                allowed_host = r'tube-videos\d+\.thepornapi\.com'
            elif host == 'submissed.com':
                if player.get('id') != 'portal-video' or 'vjs-matrix' not in classes:
                    continue
                sources = [src.get('src') for src in mp4_sources]
                allowed_host = r'cdncontent\.imctransfer\.com'
            else:
                if 'clip-video' not in classes:
                    continue
                sources = [player.get('src')]
                allowed_host = r'cdncontent\.imctransfer\.com'
            for source in sources:
                media = urllib.parse.urlsplit(source or '')
                if (media.scheme == 'https' and re.fullmatch(allowed_host, media.netloc)
                        and (host == 'babestare.com' or media.path.lower().endswith('.mp4'))):
                    formats.add(source)
        if len(formats) == 1:
            return formats.pop()

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, video_id)
        start_host = (urllib.parse.urlsplit(url).hostname or '').removeprefix('www.')
        host = (urllib.parse.urlsplit(response.url).hostname or '').removeprefix('www.')
        match = self._match_valid_url(response.url)
        if not match or match.group('id') != video_id or start_host != host:
            raise ExtractorError('The link did not reach the requested clip', expected=True)

        media = self._primary_url(webpage, host, video_id)
        if not media:
            self.raise_no_formats('No unique public MP4 in the primary clip player', expected=True)

        title = self._og_search_title(webpage, default=None) or self._html_extract_title(
            webpage, default=video_id)
        return {
            'id': video_id,
            'title': title,
            'formats': [{'url': media, 'format_id': 'mp4', 'ext': 'mp4'}],
            'http_headers': {'Referer': response.url},
            'age_limit': 18,
        }
