import re
import urllib.parse

from yt_dlp.extractor.common import InfoExtractor
from yt_dlp.utils import ExtractorError, str_or_none, unified_timestamp, url_or_none
from yt_dlp.utils.traversal import traverse_obj


class LoyalFansIE(InfoExtractor):
    IE_NAME = 'loyalfans'
    IE_DESC = 'LoyalFans public video-store trailers'
    _VALID_URL = r'https?://(?:www\.)?loyalfans\.com/(?P<creator>[\w.-]+)/video/(?P<id>[\w-]+)/?(?:[?#]|$)'
    _BASE_URL = 'https://www.loyalfans.com'
    _SITE_HOSTS = ('www.loyalfans.com', 'loyalfans.com')
    _CDN_HOST = 'cdn2.loyalfans.com'
    _SIGNED_QUERY_KEYS = {'Expires', 'Signature', 'Key-Pair-Id'}

    def _real_extract(self, url):
        creator, slug = self._match_valid_url(url).group('creator', 'id')
        page_url = f'{self._BASE_URL}/{creator}/video/{slug}'
        _, response = self._download_webpage_handle(page_url, slug)
        landing = urllib.parse.urlsplit(response.url)
        landing_match = self._match_valid_url(response.url)
        if (landing.scheme != 'https' or landing.username or landing.password
                or landing.hostname not in self._SITE_HOSTS or not landing_match
                or landing_match.group('creator').lower() != creator.lower()
                or landing_match.group('id') != slug):
            raise ExtractorError('This link did not resolve to the public video page', expected=True)

        headers = {'Accept': 'application/json, text/plain, */*', 'Referer': page_url}
        # The page asks this endpoint whether the visitor's region requires ID-based age verification
        gate = self._download_json(
            f'{self._BASE_URL}/api/v2/age-verification', slug,
            'Checking regional age-verification requirement', headers=headers)
        if traverse_obj(gate, ('ageVerification', 'needToVerify')) is not False:
            raise ExtractorError(
                'LoyalFans requires age verification for visitors from your region', expected=True)

        data = self._download_json(
            f'{self._BASE_URL}/api/v1/social/post/{slug}', slug,
            'Downloading public video metadata', headers=headers)
        post = traverse_obj(data, ('post', {dict})) or {}
        owner = traverse_obj(post, ('owner', {dict})) or {}
        owner_uid = str_or_none(owner.get('uid'))
        if (traverse_obj(data, ('success', {bool})) is not True or post.get('slug') != slug
                or str(owner.get('slug') or '').lower() != creator.lower() or not owner_uid
                or post.get('video') is not True or post.get('blocked')):
            raise ExtractorError('This link did not resolve to a LoyalFans video post', expected=True)

        video = traverse_obj(post, ('video_object', {dict})) or {}
        trailer_url = url_or_none(video.get('video_trailer'))
        media = urllib.parse.urlsplit(trailer_url or '')
        signed_query = urllib.parse.parse_qs(media.query)
        if (video.get('preview_option') != 'trailer' or media.scheme != 'https'
                or media.netloc != self._CDN_HOST or media.fragment
                or not set(signed_query) <= self._SIGNED_QUERY_KEYS
                or not re.fullmatch(rf'/videos/short/{re.escape(owner_uid)}/t/[^/]+\.mp4', media.path)):
            raise ExtractorError('This video does not offer a public trailer', expected=True)

        thumbnail = url_or_none(video.get('poster'))
        if urllib.parse.urlsplit(thumbnail or '').netloc != self._CDN_HOST:
            thumbnail = None
        title = str_or_none(post.get('title'), '').strip() or slug
        return {
            'id': slug,
            'title': f'{title} (Trailer)',
            'description': post.get('content'),
            'uploader': owner.get('name') or owner.get('display_name'),
            'uploader_id': owner.get('slug'),
            'timestamp': unified_timestamp(traverse_obj(post, ('created_at', 'date', {str}))),
            'thumbnail': thumbnail,
            'tags': traverse_obj(post, ('hashtags', ..., {str}, {lambda x: x.lstrip('#')}, filter)) or None,
            'age_limit': 18,
            'availability': 'preview',
            'formats': [{
                'url': trailer_url,
                'format_id': 'trailer',
                'format_note': 'Public trailer',
                'ext': 'mp4',
            }],
            'http_headers': {'Referer': page_url},
        }
