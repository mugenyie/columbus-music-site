"""Checks on the live website. Skipped unless BASE_URL points at it, e.g.:
    BASE_URL=https://columbusmusic.pages.dev pytest tests/test_live.py
GitHub runs these a few minutes after every change, once Cloudflare has published it.
"""
import os
import re
import time
import urllib.request

import pytest

from conftest import INDEX, html

LIVE = os.environ.get("BASE_URL", "")
pytestmark = pytest.mark.skipif(not LIVE.startswith("https://"), reason="set BASE_URL to the live site to run")


def _get(path, headers=None):
    req = urllib.request.Request(LIVE.rstrip("/") + "/" + path, headers={"User-Agent": "columbus-music-tests", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.headers, r.read()


def test_live_site_is_the_latest_version():
    """Cloudflare has published exactly the page in this commit (waits up to ~6 minutes)."""
    expected = INDEX.read_bytes()
    for _ in range(12):
        _, _, body = _get("?check=" + str(time.time()))
        if body == expected:
            return
        time.sleep(30)
    pytest.fail("the live page is not the version in this commit; check Cloudflare > Workers & Pages > columbusmusic > Deployments")


def test_live_video_is_served_in_pieces_for_iphones():
    """Safari on iPhone asks for the first 2 bytes and refuses to play unless it gets exactly those."""
    src = re.search(r'<video[^>]*\ssrc="([^"]+)"', html()).group(1)
    status, headers, body = _get(src, {"Range": "bytes=0-1"})
    assert status == 206, f"got {status}: the video function in functions/media/ isn't running"
    assert len(body) == 2
    assert headers.get("Content-Range", "").startswith("bytes 0-1/")
    assert headers.get("Content-Type") == "video/mp4"
