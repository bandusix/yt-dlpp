import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, extract_attributes, get_element_html_by_class


class PublicVideoObjectIE(InfoExtractor):
    IE_NAME = 'publicvideoobject'
    IE_DESC = 'Public VideoObject MP4 pages'
    _VALID_URL = r'''(?x)https?://(?:www\.)?(?:
        18tokyo|japanesematures|wierdjapan|jpmilfs|povjp|bigtitstokyo
    )\.com/video/(?P<id>\d+)(?:/[^?#]*)?(?:[?#]|$)'''

    def _real_extract(self, url):
        video_id = self._match_id(url)
        page, response = self._download_webpage_handle(url, video_id)
        match = self._match_valid_url(response.url)
        if not match or match.group('id') != video_id:
            raise ExtractorError('The link did not reach the requested video page', expected=True)
        info = self._search_json_ld(page, video_id, expected_type='VideoObject', default={})
        media = info.pop('url', None)
        info.pop('ext', None)
        declared = urllib.parse.urlsplit(media or '')
        website = urllib.parse.urlsplit(response.url)
        if (declared.scheme != 'https' or declared.netloc != website.netloc
                or not declared.path.rstrip('/').lower().endswith('.mp4')):
            self.raise_no_formats('No published same-site MP4 in the VideoObject', expected=True)

        return {
            **info,
            'id': video_id,
            'title': info.get('title') or self._og_search_title(page, default=video_id),
            'formats': [{'url': media, 'format_id': 'mp4', 'ext': 'mp4'}],
            'http_headers': {'Referer': response.url},
            'age_limit': 18,
        }


class PublicScenePlayerIE(InfoExtractor):
    IE_NAME = 'publicscene'
    IE_DESC = 'Primary public scene and trailer players'
    _VALID_URL = (
        r'https?://(?:www\.)?cosplayporntube\.com/video/(?P<id>[\w%-]+)/?(?:[?#]|$)',
        r'https?://(?:www\.)?cremz\.com/videos/(?P<id>\d+)/[^/?#]+/?(?:[?#]|$)',
        r'https?://(?:www\.)?private\.com/scene/[^/?#]+/(?P<id>\d+)/?(?:[?#]|$)',
        r'''(?x)https?://(?:www\.)?(?:
            firstclasspov|mrluckypov|mrluckyraw|mrluckyvip|rawattack|spizoo
        )\.com/updates/(?P<id>[^/?#]+)\.html(?:[?#]|$)''',
        r'https?://(?:www\.)?penthousegold\.com/scenes/(?P<id>[^/?#]+)\.html(?:[?#]|$)',
        r'https?://(?:www\.)?hotwifexxx\.com/tour_hwxxx/[^/?#]+/(?P<id>[^/?#]+)\.html(?:[?#]|$)',
        r'https?://(?:www\.)?vipissy\.com/updates/(?P<id>[^/?#]+)/?(?:[?#]|$)',
    )
    _VIDEO = re.compile(
        r'(?is)<video\b(?P<attributes>[^>]*?)(?:/>|>(?:(?!<video\b).)*?</video\s*>)')
    _TRAILER_PLAYERS = {
        'private.com': 'trailer_player_media',
        'firstclasspov.com': 'video',
        'mrluckypov.com': 'the-video',
        'mrluckyraw.com': 'trailer-video',
        'mrluckyvip.com': 'video',
        'rawattack.com': 'trailervideo',
        'spizoo.com': 'the-video',
        'penthousegold.com': 'trailer_player',
        'hotwifexxx.com': 'trailerVideo',
        'vipissy.com': 'video',
    }

    def _real_extract(self, url):
        video_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, video_id)
        match = self._match_valid_url(response.url)
        if not match or match.group('id') != video_id:
            raise ExtractorError('The link did not reach the requested scene', expected=True)

        host = (urllib.parse.urlsplit(response.url).hostname or '').removeprefix('www.')
        videos = list(self._VIDEO.finditer(webpage))
        player_id = {
            'cosplayporntube.com': r'video-player-\d+',
            'cremz.com': rf'video-player-{re.escape(video_id)}',
        }.get(host) or re.escape(self._TRAILER_PLAYERS.get(host, ''))
        if player_id:
            videos = [match for match in videos if re.search(
                rf'''\bid\s*=\s*["'](?:{player_id})["']''',
                match.group('attributes'))]
        if len(videos) != 1:
            self.raise_no_formats('No unique public primary player on the scene page', expected=True)
        markup = videos[0].group(0)
        if markup.endswith('/>'):
            markup = f'{markup[:-2]}></video>'
        entries = self._parse_html5_media_entries(response.url, markup, video_id, m3u8_id='hls')
        if len(entries) != 1 or not entries[0].get('formats'):
            self.raise_no_formats('No public formats in the primary player', expected=True)

        title = self._og_search_title(webpage, default=video_id)
        if host in self._TRAILER_PLAYERS:
            title += ' (Public trailer)'
        return {
            **entries[0],
            'id': video_id,
            'title': title,
            'http_headers': {'Referer': response.url},
            'age_limit': 18,
        }


class PublicGuestPreviewIE(InfoExtractor):
    IE_NAME = 'publicguestpreview'
    IE_DESC = 'Public guest HLS previews'
    _VALID_URL = r'https?://(?:www\.)?(?:hentaied|parasited)\.com/(?P<id>[\w%-]+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        display_id = self._match_id(url)
        webpage, response = self._download_webpage_handle(url, display_id)
        page = self._match_valid_url(response.url)
        if not page or page.group('id') != display_id:
            raise ExtractorError('The link did not reach the requested scene', expected=True)
        guest = get_element_html_by_class('isabelle-hls-preview', webpage) or ''
        if not re.search(r'''(?is)<video\b[^>]*\bid\s*=\s*["']singlepreview-guest["']''', guest):
            self.raise_no_formats('No public guest preview on this scene page', expected=True)
        opening = guest.partition('>')[0] + '>'
        manifest = extract_attributes(opening).get('data-preview-src')
        media = urllib.parse.urlsplit(manifest or '')
        if (media.scheme != 'https' or media.netloc != 'hls.fetish.lol'
                or not media.path.endswith('.m3u8')):
            self.raise_no_formats('The guest player did not declare a supported preview', expected=True)
        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            manifest, display_id, 'mp4', m3u8_id='preview', headers={'Referer': response.url})
        return {
            'id': display_id,
            'title': f'{self._og_search_title(webpage, default=display_id)} (Public preview)',
            'formats': formats,
            'subtitles': subtitles,
            'age_limit': 18,
        }
