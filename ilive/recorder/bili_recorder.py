# coding=utf-8
import hashlib
import re
import time
import urllib.parse

import requests

from ._base_recorder import BaseRecorder, recorder

_WBI_MIXIN_KEY_ENC_TAB = [
    46,
    47,
    18,
    2,
    53,
    8,
    23,
    32,
    15,
    50,
    10,
    31,
    58,
    3,
    45,
    35,
    27,
    43,
    5,
    49,
    33,
    9,
    42,
    19,
    29,
    28,
    14,
    39,
    12,
    38,
    41,
    13,
    37,
    48,
    7,
    16,
    24,
    55,
    40,
    61,
    26,
    17,
    0,
    1,
    60,
    51,
    30,
    4,
    22,
    25,
    54,
    21,
    56,
    59,
    6,
    63,
    57,
    62,
    11,
    36,
    20,
    34,
    44,
    52,
]

_WBI_HEADERS = {
    'Accept': 'application/json, text/plain, */*',
    'Origin': 'https://live.bilibili.com',
    'Referer': 'https://live.bilibili.com/',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:68.0) Gecko/20100101 Firefox/68.0',
}

_wbi_cache: dict[str, object] = {'mixin_key': None, 'expires': 0.0}


def getWbiMixinKey():
    now = time.time()
    cached_key = _wbi_cache['mixin_key']
    cached_expires = _wbi_cache['expires']
    if isinstance(cached_key, str) and isinstance(cached_expires, float) and now < cached_expires:
        return cached_key

    nav = requests.get('https://api.bilibili.com/x/web-interface/nav', headers=_WBI_HEADERS, timeout=10).json()
    wbi_img = nav['data']['wbi_img']
    img_key = wbi_img['img_url'].rsplit('/', 1)[1].split('.')[0]
    sub_key = wbi_img['sub_url'].rsplit('/', 1)[1].split('.')[0]
    raw_key = img_key + sub_key
    mixin_key = ''.join(raw_key[i] for i in _WBI_MIXIN_KEY_ENC_TAB)[:32]

    _wbi_cache['mixin_key'] = mixin_key
    _wbi_cache['expires'] = now + 3600
    return mixin_key


def signWbiParams(params):
    params = dict(params)
    params['wts'] = int(time.time())
    query = urllib.parse.urlencode(sorted(params.items()))
    params['w_rid'] = hashlib.md5((query + getWbiMixinKey()).encode('utf-8')).hexdigest()
    return params


@recorder(liver='bili')
class BiliRecorder(BaseRecorder):
    def __init__(self, short_id, **args):
        BaseRecorder.__init__(self, short_id, **args)

    def getSignedParams(self, params):
        params['web_location'] = '444.8'
        try:
            return signWbiParams(params)
        except (KeyError, IndexError, TypeError, ValueError, requests.RequestException):
            return params

    def warnIfCookieExpired(self):
        if not self.cookies:
            return
        match = re.search(r'SESSDATA=([^;]+)', self.cookies)
        if not match:
            return
        fields = urllib.parse.unquote(match.group(1)).split(',')
        if len(fields) < 2 or not fields[1].isdigit():
            return
        expires = int(fields[1])
        if expires < time.time():
            expired_at = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(expires))
            print('\033[33mcookie 中的 SESSDATA 已于 %s 过期，请重新登录获取 cookie\033[0m' % expired_at)

    def getRoomInfo(self):
        self.warnIfCookieExpired()
        roomInfo = {}
        roomInfo['short_id'] = self.short_id

        headers = {
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2',
            'Origin': 'https://live.bilibili.com',
            'Referer': 'https://live.bilibili.com/blanc/%s' % self.short_id,
            'X-Requested-With': 'ShockwaveFlash/28.0.0.137',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:68.0) Gecko/20100101 Firefox/68.0',
        }
        if self.cookies is not None:
            headers['Cookie'] = self.cookies

        url = 'https://api.live.bilibili.com/room/v1/Room/get_info?id=%s&from=room' % self.short_id
        data_json = requests.get(url, timeout=10, headers=headers).json()['data']
        roomInfo['room_id'] = str(data_json['room_id'])
        roomInfo['live_status'] = str(data_json['live_status'])
        roomInfo['room_title'] = data_json['title']
        roomInfo['room_description'] = data_json['description']
        roomInfo['room_owner_id'] = data_json['uid']

        if roomInfo['live_status'] == '1':
            url = (
                'https://api.live.bilibili.com/live_user/v1/UserInfo/get_anchor_in_room?roomid=%s' % roomInfo['room_id']
            )
            data_json = requests.get(url, timeout=10, headers=headers).json()['data']
            roomInfo['room_owner_name'] = data_json['info']['uname']

            quality = {}
            url = 'https://api.live.bilibili.com/xlive/web-room/v2/index/getRoomPlayInfo'
            params = {
                'room_id': roomInfo['room_id'],
                'protocol': '0,1',
                'format': '0,1,2',
                'codec': '0,1',
                'qn': '0',
                'platform': 'web',
                'ptype': '8',
            }
            playinfo = requests.get(url, params=self.getSignedParams(params), timeout=10, headers=headers).json()
            if playinfo['code'] == 0:
                playurl = playinfo['data']['playurl_info']['playurl']
                if playurl:
                    g_qn_desc = playurl.get('g_qn_desc', [])
                    desc_map = {qn_info['qn']: qn_info['desc'] for qn_info in g_qn_desc}
                    try:
                        accept_qn = playurl['stream'][0]['format'][0]['codec'][0]['accept_qn']
                    except (KeyError, IndexError, TypeError):
                        accept_qn = list(desc_map.keys())
                    for qn_val in accept_qn:
                        quality[str(qn_val)] = desc_map.get(qn_val, str(qn_val))
            roomInfo['live_rates'] = quality
        self.headers = headers
        self.roomInfo = roomInfo
        return roomInfo

    def getLiveUrl(self, qn):
        if not hasattr(self, 'roomInfo'):
            self.getRoomInfo()
        if self.roomInfo['live_status'] != '1':
            print('当前没有在直播')
            return None

        url = 'https://api.live.bilibili.com/xlive/web-room/v2/index/getRoomPlayInfo'
        params = {
            'room_id': self.roomInfo['room_id'],
            'protocol': '0,1',
            'format': '0,1,2',
            'codec': '0,1',
            'qn': qn,
            'platform': 'web',
            'ptype': '8',
        }
        data_json = requests.get(url, params=self.getSignedParams(params), timeout=10, headers=self.headers).json()
        if data_json['code'] == 0:
            try:
                playurl = data_json['data']['playurl_info']['playurl']
                if playurl and playurl.get('stream'):
                    stream = playurl['stream'][0]
                    for fmt in stream['format']:
                        if fmt['format_name'] == 'flv':
                            codec_info = fmt['codec'][0]
                            self.live_qn = codec_info['current_qn']
                            url_info = codec_info['url_info'][0]
                            self.live_url = url_info['host'] + codec_info['base_url'] + url_info['extra']
                            print('申请清晰度 %s 的链接，得到清晰度 %d 的链接' % (qn, self.live_qn))
                            self.download_headers = {
                                'Accept': 'application/json, text/plain, */*',
                                'Accept-Encoding': 'gzip, deflate, br',
                                'Accept-Language': 'zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2',
                                'Origin': 'https://live.bilibili.com',
                                'Referer': 'https://live.bilibili.com/%s' % self.short_id,
                                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:68.0) Gecko/20100101 Firefox/68.0',
                            }
                            if self.cookies is not None:
                                self.download_headers['Cookie'] = self.cookies
                            return self.live_url
            except (KeyError, IndexError, TypeError):
                pass

        url = 'https://api.live.bilibili.com/room/v1/Room/playUrl?cid=%s&quality=%s&platform=web' % (
            self.roomInfo['room_id'],
            qn,
        )
        data_json = requests.get(url, timeout=10, headers=self.headers).json()
        data = data_json.get('data')
        if not data or not data.get('durl'):
            return None
        self.live_url = data['durl'][0]['url']
        self.live_qn = data['current_qn']
        print('申请清晰度 %s 的链接，得到清晰度 %d 的链接' % (qn, self.live_qn))
        self.download_headers = {
            'Accept': 'application/json, text/plain, */*',
            'Accept-Encoding': 'gzip, deflate, br',
            'Accept-Language': 'zh-CN,zh;q=0.8,zh-TW;q=0.7,zh-HK;q=0.5,en-US;q=0.3,en;q=0.2',
            'Origin': 'https://live.bilibili.com',
            'Referer': 'https://live.bilibili.com/%s' % self.short_id,
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:68.0) Gecko/20100101 Firefox/68.0',
        }
        if self.cookies is not None:
            self.download_headers['Cookie'] = self.cookies
        return self.live_url
