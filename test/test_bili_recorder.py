# coding=utf-8
import hashlib
import io
import time
import unittest
import urllib.parse
from contextlib import redirect_stdout
from unittest.mock import patch

from ilive.recorder import bili_recorder


class BiliRecorderTest(unittest.TestCase):
    def makeRecorder(self, cookies=None):
        return bili_recorder.BiliRecorder('55', cookies=cookies)

    def captureWarn(self, recorder):
        output = io.StringIO()
        with redirect_stdout(output):
            recorder.warnIfCookieExpired()
        return output.getvalue()

    def test_warnsWhenSessdataExpired(self):
        recorded = time.time()
        expires = int(recorded) - 3600
        cookie = 'SESSDATA=abc%%2C%d%%2Cxyz; buvid3=buvid' % expires

        output = self.captureWarn(self.makeRecorder(cookie))

        self.assertIn('SESSDATA', output)
        self.assertIn('过期', output)
        self.assertIn(time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(expires)), output)

    def test_silentWhenSessdataValid(self):
        expires = int(time.time()) + 3600
        cookie = 'SESSDATA=abc%%2C%d%%2Cxyz; buvid3=buvid' % expires

        self.assertEqual(self.captureWarn(self.makeRecorder(cookie)), '')

    def test_silentWithoutCookie(self):
        self.assertEqual(self.captureWarn(self.makeRecorder()), '')

    def test_silentWhenSessdataIsMalformed(self):
        for cookie in ('buvid3=buvid', 'SESSDATA=abc', 'SESSDATA=abc%2Cnot-a-timestamp%2Cxyz'):
            with self.subTest(cookie=cookie):
                self.assertEqual(self.captureWarn(self.makeRecorder(cookie)), '')

    def test_signWbiParams(self):
        mixin_key = '0123456789abcdef0123456789abcdef'
        bili_recorder._wbi_cache['mixin_key'] = mixin_key
        bili_recorder._wbi_cache['expires'] = float('inf')

        params = {'room_id': '55', 'qn': '10000'}
        with patch.object(bili_recorder.time, 'time', return_value=1700000000):
            signed = bili_recorder.signWbiParams(params)

        expected_query = urllib.parse.urlencode(sorted({**params, 'wts': 1700000000}.items()))
        expected_rid = hashlib.md5((expected_query + mixin_key).encode('utf-8')).hexdigest()

        self.assertEqual(signed['wts'], 1700000000)
        self.assertEqual(signed['w_rid'], expected_rid)
        self.assertNotIn('wts', params)
        self.assertNotIn('w_rid', params)

    def test_getSignedParamsAddsWebLocation(self):
        bili_recorder._wbi_cache['mixin_key'] = '0123456789abcdef0123456789abcdef'
        bili_recorder._wbi_cache['expires'] = float('inf')

        params = {'room_id': '55'}
        signed = self.makeRecorder().getSignedParams(params)

        self.assertEqual(signed['web_location'], '444.8')
        self.assertIn('w_rid', signed)

    def test_getSignedParamsFallsBackWhenSigningFails(self):
        params = {'room_id': '55'}
        with patch.object(bili_recorder, 'signWbiParams', side_effect=ValueError('boom')):
            signed = self.makeRecorder().getSignedParams(params)

        self.assertEqual(signed, {'room_id': '55', 'web_location': '444.8'})


if __name__ == '__main__':
    unittest.main()
