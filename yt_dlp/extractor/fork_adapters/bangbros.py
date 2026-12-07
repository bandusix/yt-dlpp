import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import extract_attributes, int_or_none, parse_resolution, url_or_none
from yt_dlp.utils.traversal import traverse_obj


class BangBrosIE(InfoExtractor):
    IE_NAME = 'bangbros'
    IE_DESC = 'BangBros public scene videos'
    _VALID_URL = r'https?://(?:www\.)?bangbros\.com/video/(?P<id>\d+)(?:/[^/?#]+)?/?(?:[?#]|$)'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        page = urllib.parse.urlsplit(url)._replace(scheme='https', query='', fragment='').geturl()
        webpage, response = self._download_webpage_handle(page, video_id)
        if not self.suitable(response.url) or self._match_id(response.url) != video_id:
            self.raise_no_formats('The link did not resolve to the requested public scene', expected=True)

        player = self._search_regex(r'(<player-block\b[^>]*>)', webpage, 'public player', default='')
        raw_config = extract_attributes(player).get('data-player-configs')
        config = self._parse_json(raw_config, video_id, fatal=False) if raw_config else None
        formats = []
        for source in traverse_obj(config, ('source', 'video', ..., {dict})):
            media_url = traverse_obj(source, ('urls', 'view', {url_or_none}))
            if not media_url:
                continue
            media = urllib.parse.urlsplit(media_url)
            if (media.scheme != 'https' or media.netloc != 'prog-public-ht.project1content.com'
                    or media.query or media.fragment or not media.path.lower().endswith('.mp4')):
                continue

            label = traverse_obj(source, (('label', 'format'), {str}, any))
            formats.append({
                'url': media_url,
                'ext': 'mp4',
                'format_id': label,
                'fps': int_or_none(source.get('fps')),
                'filesize': int_or_none(source.get('sizeBytes')),
                **parse_resolution(label),
            })
        if not formats:
            self.raise_no_formats('This scene has no supported public video formats', expected=True)
        self._remove_duplicate_formats(formats)

        return {
            'id': video_id,
            'title': self._html_extract_title(webpage, default=video_id),
            'thumbnail': traverse_obj(config, ('source', 'poster', {url_or_none})),
            'formats': formats,
            'http_headers': {'Referer': response.url},
            'age_limit': 18,
        }
