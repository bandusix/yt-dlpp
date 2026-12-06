import re
import urllib.parse

from .fork_adapters.proporn import _PublicPlayerConfigIE
from ..utils import (
    NO_DEFAULT,
    ExtractorError,
    int_or_none,
    parse_duration,
    str_to_int,
)


class DrTuberIE(_PublicPlayerConfigIE):
    _VIDEO_URL = r'https://(?:www\.)?drtuber\.com/video/(?P<id>\d+)(?:/(?P<display_id>[^/?#]+))?/?(?:[?#]|$)'
    _VALID_URL = (
        r'https?://(?:(?:www|m)\.)?drtuber\.com/(?:video|embed)/(?P<id>\d+)(?:/(?P<display_id>[\w-]+))?',
        r'https?://(?:www\.)?drtvid\.com/v/(?P<id>[\w-]+)/?(?:[?#]|$)',
    )
    _EMBED_REGEX = [r'<iframe[^>]+?src=["\'](?P<url>(?:https?:)?//(?:www\.)?drtuber\.com/embed/\d+)']
    _TESTS = [{
        'url': 'http://www.drtuber.com/video/1740434/hot-perky-blonde-naked-golf',
        'md5': '93e680cf2536ad0dfb7e74d94a89facd',
        'info_dict': {
            'id': '1740434',
            'display_id': 'hot-perky-blonde-naked-golf',
            'ext': 'mp4',
            'title': 'hot perky blonde naked golf',
            'like_count': int,
            'comment_count': int,
            'categories': ['Babe', 'Blonde', 'Erotic', 'Outdoor', 'Softcore', 'Solo'],
            'thumbnail': r're:https?://.*\.jpg$',
            'age_limit': 18,
        },
    }, {
        'url': 'http://www.drtuber.com/embed/489939',
        'only_matching': True,
    }, {
        'url': 'http://m.drtuber.com/video/3893529/lingerie-blowjob-from-beautiful-teen',
        'only_matching': True,
    }]

    def _real_extract(self, url):
        mobj = self._match_valid_url(url)
        requested_id = mobj.group('id')
        is_short_link = urllib.parse.urlsplit(url).hostname.removeprefix('www.') == 'drtvid.com'
        webpage, response = self._download_webpage_handle(
            url if is_short_link else f'https://www.drtuber.com/video/{requested_id}', requested_id)
        canonical = re.match(self._VIDEO_URL, response.url)
        if not canonical or (not is_short_link and canonical.group('id') != requested_id):
            raise ExtractorError('The link did not reach the requested public video page', expected=True)
        video_id, video_data, formats = self._download_public_player(webpage, response.url, canonical.group('id'))
        display_id = (canonical if is_short_link else mobj).groupdict().get('display_id') or video_id

        duration = int_or_none(video_data.get('duration')) or parse_duration(
            video_data.get('duration_format'))

        title = video_data.get('title') or self._html_search_regex(
            (r'<h1[^>]+class=["\']title[^>]+>([^<]+)',
             r'<title>([^<]+)\s*@\s+DrTuber',
             r'class="title_watch"[^>]*><(?:p|h\d+)[^>]*>([^<]+)<',
             r'<p[^>]+class="title_substrate">([^<]+)</p>',
             r'<title>([^<]+) - \d+'),
            webpage, 'title')

        thumbnail = video_data.get('poster') or self._html_search_regex(
            r'poster="([^"]+)"',
            webpage, 'thumbnail', fatal=False)

        def extract_count(id_, name, default=NO_DEFAULT):
            return str_to_int(self._html_search_regex(
                rf'<span[^>]+(?:class|id)="{id_}"[^>]*>([\d,\.]+)</span>',
                webpage, f'{name} count', default=default, fatal=False))

        like_count = extract_count('rate_likes', 'like')
        dislike_count = extract_count('rate_dislikes', 'dislike', default=None)
        comment_count = extract_count('comments_count', 'comment')

        cats_str = self._search_regex(
            r'<div[^>]+class="categories_list">(.+?)</div>',
            webpage, 'categories', fatal=False)
        categories = [] if not cats_str else re.findall(
            r'<a title="([^"]+)"', cats_str)

        return {
            'id': video_id,
            'display_id': display_id,
            'formats': formats,
            'title': title,
            'thumbnail': thumbnail,
            'like_count': like_count,
            'dislike_count': dislike_count,
            'comment_count': comment_count,
            'categories': categories,
            'age_limit': self._rta_search(webpage),
            'duration': duration,
            'http_headers': {'Referer': response.url},
        }
