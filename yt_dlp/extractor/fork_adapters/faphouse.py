import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, extract_attributes, int_or_none, url_or_none


class FapHouseIE(InfoExtractor):
    IE_NAME = 'faphouse'
    IE_DESC = 'FapHouse public trailers'
    _VALID_URL = (
        r'https?://(?:(?:www\.)?faphouse\.com|fhgte\.com)/videos/'
        r'(?:[\w-]+-)?(?P<id>[A-Za-z0-9]{6})/?(?:[?#]|$)')
    _PAGE_HOSTS = ('faphouse.com', 'www.faphouse.com')
    _MEDIA_HOST_RE = r'video-[a-z0-9]+\.(?:flixcdn|xhcdn)\.com'
    _TRAILER_DIRS = ('long_trailers', 'trailer')

    def _trailer_file(self, media_url, video_id):
        """Return the file name when the URL is this video's trailer on the site CDN."""
        media = urllib.parse.urlsplit(url_or_none(media_url) or '')
        parts = media.path.split('/')
        # Signed CDN paths end in /<first two ID chars>/<ID>/<trailer directory>/<file>
        if (media.scheme != 'https' or not re.fullmatch(self._MEDIA_HOST_RE, media.netloc)
                or media.query or media.fragment or len(parts) < 5
                or parts[-4:-2] != [video_id[:2], video_id] or parts[-2] not in self._TRAILER_DIRS):
            return None
        return parts[-1]

    def _mp4_format(self, media_url, video_id, expected_height=None):
        mobj = re.fullmatch(
            r'(?P<height>[0-9]{3,4})(?P<av1>\.av1)?\.mp4', self._trailer_file(media_url, video_id) or '')
        if not mobj or (expected_height is not None and str(expected_height) != mobj.group('height')):
            return None
        height = int(mobj.group('height'))
        return {
            'url': media_url,
            'ext': 'mp4',
            'height': height,
            'format_id': f'trailer-{height}p' + ('-av1' if mobj.group('av1') else ''),
            'format_note': 'Public trailer',
            **({'vcodec': 'av01'} if mobj.group('av1') else {}),
        }

    def _player_trailer(self, webpage, video_id, page_url):
        # Affiliate landings get the full-size player, forced to the long trailer.
        player = extract_attributes(self._search_regex(
            r'''(<div\b[^>]*\bid\s*=\s*["']video-full["'][^>]*>)''', webpage, 'video player', default='<div>'))
        if player.get('data-el') != 'VideoPlayer':
            return [], None

        formats = []
        for key in ('data-el-formats', 'data-el-av1-formats'):
            sources = self._parse_json(player.get(key) or '{}', video_id, fatal=False)
            for height, media_url in sources.items() if isinstance(sources, dict) else ():
                fmt = self._mp4_format(media_url, video_id, expected_height=height)
                if fmt:
                    formats.append(fmt)

        hls_url = player.get('data-el-hls-url')
        if (self._trailer_file(hls_url, video_id) or '').endswith('.m3u8'):
            formats.extend(self._extract_m3u8_formats(
                hls_url, video_id, 'mp4', m3u8_id='trailer-hls', fatal=False, headers={'Referer': page_url}))

        # With the forced-trailer flag, data-el-duration is the trailer's own length.
        duration = int_or_none(player.get('data-el-duration')) if 'data-el-forced-trailer' in player else None
        return formats, duration

    def _paywall_trailer(self, webpage, video_id):
        # Direct visitors get the paywall with a looping trailer behind it.
        video = self._search_regex(
            r'''(?s)(<video\b[^>]*\bid\s*=\s*["']video-trailer["'][^>]*>.*?</video>)''',
            webpage, 'paywall trailer', default='')
        if not video:
            return []
        tag = extract_attributes(self._search_regex(r'(<video\b[^>]*>)', video, 'trailer element'))
        candidates = [tag.get('data-fallback'), tag.get('data-av1-fallback')]
        candidates.extend(extract_attributes(source).get('src') for source in re.findall(r'<source\b[^>]*>', video))

        formats = []
        for media_url in dict.fromkeys(filter(None, candidates)):
            fmt = self._mp4_format(media_url, video_id)
            if fmt:
                formats.append(fmt)
        return formats

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, video_id)
        page_url = response.url
        landing = urllib.parse.urlsplit(page_url)
        if (landing.scheme != 'https' or landing.netloc not in self._PAGE_HOSTS
                or not self.suitable(page_url) or self._match_id(page_url) != video_id):
            raise ExtractorError('The link did not resolve to the requested FapHouse video page', expected=True)

        canonical_url = self._html_search_regex(
            r'''(?is)<link\b(?=[^>]*\brel\s*=\s*["']canonical["'])[^>]*\bhref\s*=\s*["']([^"']+)''',
            webpage, 'canonical video URL', default='')
        canonical = urllib.parse.urlsplit(canonical_url)
        if (canonical.scheme != 'https' or canonical.netloc not in self._PAGE_HOSTS
                or canonical.query or canonical.fragment
                or not self.suitable(canonical_url) or self._match_id(canonical_url) != video_id):
            raise ExtractorError('The page did not declare the requested video as canonical', expected=True)

        formats, duration = self._player_trailer(webpage, video_id, page_url)
        if not formats:
            formats, duration = self._paywall_trailer(webpage, video_id), None
        if not formats:
            raise ExtractorError('This page did not serve a recognised public trailer', expected=True)

        title = self._og_search_title(webpage, default=None) or video_id
        return {
            'id': video_id,
            'display_id': urllib.parse.unquote(canonical.path.rstrip('/').rpartition('/')[2]),
            'title': f'{title} (Trailer)',
            'description': self._og_search_description(webpage, default=None),
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
            'duration': duration,
            'age_limit': 18,
            'availability': 'preview',
            'formats': formats,
            'http_headers': {'Referer': page_url},
        }
