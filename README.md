# iLive

[![CI](https://github.com/hunterMG/ilive/actions/workflows/ci.yml/badge.svg)](https://github.com/hunterMG/ilive/actions/workflows/ci.yml)
[![PyPI Version](https://img.shields.io/pypi/v/ilive?color=%2334D058)](https://pypi.org/project/ilive)
[![PyPI Python Version](https://img.shields.io/pypi/pyversions/ilive?color=%2334D058)](https://pypi.org/project/ilive)

A live recorder for Chinese livestream sites.
Fork of [LiveRecorder](https://github.com/nICEnnnnnnnLee/LiveRecorder).

This fork is independently released as **iLive** (`ilive`) because the upstream project is no longer maintained.

****
## :dolphin:Installation

Install with [uv](https://docs.astral.sh/uv/) and ensure `$HOME/.local/bin` is in your `$PATH`:

```
uv tool install ilive
```

For development, sync the locked environment and install the pre-commit hooks:

```
uv sync
uv run pre-commit install
```

The project supports Python 3.11–3.14 releases.

## :dolphin:Usage
```
ilive [-h] [-qn QN] [-debug] [-check] [-delete] [-save_path SAVE_PATH] [-check_path CHECK_PATH]
                [-format FORMAT] [-time_format TIME_FORMAT] [-cookies COOKIES] [-cookies_path COOKIES_PATH]
                liver id

B站/斗鱼/快手 直播视频录制

positional arguments:
  liver                 要录制的直播源，如 bili,douyu,kuaishou,acfun
  id                    要录制的房间号，可以从url中直接获取

optional arguments:
  -h, --help            show this help message and exit
  -qn QN, -q QN         录制的清晰度，可以后续输入
  -only_url, -ou        仅输出录制链接，然后退出
  -debug                debug模式
  -check                校准时间戳
  -delete, -d           删除原始文件
  -save_path SAVE_PATH, -sp SAVE_PATH
                        源文件保存路径
  -check_path CHECK_PATH, -chp CHECK_PATH
                        校正后的FLV文件保存路径
  -format FORMAT, -f FORMAT
                        文件命名格式
  -time_format TIME_FORMAT, -tf TIME_FORMAT
                        时间格式
  -cookies COOKIES, -c COOKIES
                        cookie, 当cookies_path未指定时生效
  -cookies_path COOKIES_PATH, -cp COOKIES_PATH
                        指定cookie文件位置
```

### Example0
Record a live from <https://live.bilibili.com/6>
```
ilive bili 6
```

#### Bilibili cookies
Bilibili RAW (`qn=10000`) and other high-definition quality levels require a login cookie. When you are not logged in, or the cookie has expired, the server will only return the lowest quality level (usually `qn=150`).

1. Log in to <https://www.bilibili.com>
2. Open the target live room, for example <https://live.bilibili.com/6>
3. Press F12 to open DevTools → Network → filter by `api.live.bilibili.com` → pick any request (such as `getRoomPlayInfo`) → copy the complete `Cookie` from Request Headers
4. The cookie should contain at least `SESSDATA`, `buvid3`, `bili_jct`, and `DedeUserID`

```bash
export bl_cookie='SESSDATA=...; buvid3=...; bili_jct=...; DedeUserID=...'
ilive -c "$bl_cookie" -q 10000 bili 6
```

You can verify whether the cookie is still valid with the following command (it should output `True`):
```bash
curl -s 'https://api.bilibili.com/x/web-interface/nav' -H "Cookie: $bl_cookie" \
  | python3 -c "import json,sys;print(json.load(sys.stdin)['data']['isLogin'])"
```
`SESSDATA` has its own expiration time. Once it expires, you need to log in again to obtain a new one; the program will show a prompt when it detects an expired cookie. Common quality levels: `80` Smooth, `150` High, `250` Ultra, `400` Full HD, `10000` RAW, `20000` 4K, `30000` Dolby.

### Example1
Record a live from <https://www.douyu.com/593392>, correct the timestamp error and delete the origin files.
```
ilive -check -d douyu 593392
```
**Notice**:The record on this site(douyu) uses PyExecJS.  
You may need some extra installation about the JS Environment for linux OS.  
Here’s the guide for [Node.js installation](https://github.com/nodesource/distributions)  

### Example2
Record a live from <https://live.kuaishou.com/u/ZFYS8888>, speicify the file name you want.
```
ilive -format "{name}-{shortId} 的{liver}直播{startTime}" -cookies "clientid=3; did=web_0000000000000000000000000000000; client_key=00000000; xxx=xxx; ..." kuaishou ZFYS8888
```
**Notice**:You must need cookies(may not logged-in, just skip the captha test) to get room detail information


## :dolphin:LICENSE
AGPL-3.0-or-later.

The original `LiveRecorder` code remains available under its upstream MIT
license; see [LICENSE-MIT.txt](LICENSE-MIT.txt). The fork changes and this
distribution are released under AGPL-3.0-or-later; see [LICENSE.txt](LICENSE.txt).
