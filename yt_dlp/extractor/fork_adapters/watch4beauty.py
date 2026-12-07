import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import int_or_none, url_or_none
from yt_dlp.utils.traversal import traverse_obj


class Watch4BeautyIE(InfoExtractor):
    IE_NAME = 'watch4beauty'
    IE_DESC = 'Watch4Beauty public previews'
    _VALID_URL = r'https?://(?:www\.)?watch4beauty\.com/updates/(?P<id>[\w%-]+)/?(?:[?#]|$)'

    def _real_extract(self, url):
        display_id = self._match_id(url)
        page = urllib.parse.urlsplit(url)._replace(scheme='https', query='', fragment='').geturl()
        webpage, response = self._download_webpage_handle(page, display_id)
        if not self.suitable(response.url) or self._match_id(response.url) != display_id:
            self.raise_no_formats('The link did not reach the requested issue', expected=True)

        state = self._search_json(
            r'\bwindow\.__PRELOADED_STATE__\s*=\s*', webpage, 'public issue data', display_id, default={})
        issues = traverse_obj(state, ('watch', 'issues', {dict}), default={})
        issue_id = traverse_obj(issues, ('currentIssueDetail', 'id', {int_or_none}))
        issue = traverse_obj(issues, ('magazinesMergeTitle', str(issue_id), {dict}), default={})
        if issue.get('issue_simple_title') != urllib.parse.unquote(display_id):
            self.raise_no_formats('The public player did not identify the requested issue', expected=True)

        for source in traverse_obj(issue, ('preparedVideos', 'sources', ..., 'src', {url_or_none})):
            media = urllib.parse.urlsplit(source)
            if (media.scheme == 'https' and media.netloc == 'video-free.watch4beauty.com'
                    and not media.query and not media.fragment and media.path.startswith('/issues/')
                    and media.path.endswith('/preview/hls/video.m3u8')):
                break
        else:
            self.raise_no_formats('The issue does not advertise a supported public preview', expected=True)

        formats, subtitles = self._extract_m3u8_formats_and_subtitles(
            source, str(issue_id), 'mp4', m3u8_id='hls', headers={'Referer': response.url})
        return {
            'id': str(issue_id),
            'display_id': display_id,
            'title': f'{issue.get("issue_title") or display_id} (Preview)',
            'formats': formats,
            'subtitles': subtitles,
            'availability': 'preview',
            'age_limit': 18,
        }
