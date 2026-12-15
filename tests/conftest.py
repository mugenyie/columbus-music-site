"""Shared setup for the Columbus Music UI tests.

Runs the site from this repository on a local web server and opens it in
Chromium. Set BASE_URL to test another copy instead, for example:
    BASE_URL=https://columbusmusic.pages.dev pytest tests
"""
import functools
import http.server
import os
import pathlib
import re
import threading

import pytest
from playwright.sync_api import sync_playwright

SITE = pathlib.Path(__file__).resolve().parent.parent
INDEX = SITE / "index.html"

# Behaves like an iPhone in Low Power Mode: no autoplay, and play() is refused
# until the visitor has tapped the page.
BLOCK_AUTOPLAY = """
const realPlay = HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play = function () {
  if (!navigator.userActivation.isActive) return Promise.reject(new DOMException('blocked', 'NotAllowedError'));
  return realPlay.call(this);
};
new MutationObserver(() => {
  for (const v of document.querySelectorAll('video[autoplay]')) v.removeAttribute('autoplay');
}).observe(document, { childList: true, subtree: true });
"""


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def base_url():
    env = os.environ.get("BASE_URL")
    if env:
        yield env.rstrip("/") + "/"
        return
    handler = functools.partial(_QuietHandler, directory=str(SITE))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        yield b
        b.close()


@pytest.fixture
def open_page(browser, base_url):
    """open_page(width=390, height=844, ...) -> a loaded page with .errors and .external lists."""
    contexts = []

    def _open(width=390, height=844, reduced_motion="no-preference", block_autoplay=False, js=True):
        mobile = width < 800
        ctx = browser.new_context(
            viewport={"width": width, "height": height},
            is_mobile=mobile,
            has_touch=mobile,
            reduced_motion=reduced_motion,
            java_script_enabled=js,
        )
        if block_autoplay:
            ctx.add_init_script(BLOCK_AUTOPLAY)
        contexts.append(ctx)
        page = ctx.new_page()
        page.errors = []
        page.external = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.on(
            "request",
            lambda r: page.external.append(r.url)
            if not r.url.startswith(base_url) and not r.url.startswith(("data:", "blob:"))
            else None,
        )
        page.goto(base_url)
        page.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
        return page

    yield _open
    for ctx in contexts:
        ctx.close()


# ---------- helpers used by several test files ----------

def pick(page, value, nth=0):
    """Tap a chip (package, event type, theme, music style...) by its value."""
    page.locator(f'input[value="{value}"]').nth(nth).click()


def shown(page, selector):
    """True when the element is on the page and not inside anything hidden."""
    return page.evaluate(
        "s => { const e = document.querySelector(s); return !!e && !e.closest('[hidden]') && !!e.getClientRects().length; }",
        selector,
    )


def fill_contact(page, name="Test Client", phone="0772 123 456"):
    page.fill("#name", name)
    page.fill("#phone", phone)


def submit(page):
    """Press 'Review my request' and return the ready-made message (or '' if the form refused)."""
    page.click("button[type=submit]")
    page.wait_for_timeout(150)
    return page.inner_text("#msg") if shown(page, "#review") else ""


def hide_toast(page):
    page.evaluate("document.getElementById('toast').hidden = true")


def html():
    return INDEX.read_text(encoding="utf-8")


def intro_video_path():
    m = re.search(r'<video[^>]*\ssrc="([^"]+)"', html())
    assert m, "no intro video found in index.html"
    return SITE / m.group(1)
