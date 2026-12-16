"""The logo reveal intro at the top of the page."""
from conftest import shown


def _state(page):
    return page.evaluate("({t: vid.currentTime, paused: vid.paused, ended: vid.ended})")


def test_intro_is_set_up_to_autoplay_on_phones(open_page):
    page = open_page()
    attrs = page.evaluate("['muted', 'playsinline', 'autoplay'].filter(a => vid.hasAttribute(a))")
    assert attrs == ["muted", "playsinline", "autoplay"]
    assert page.evaluate("vid.muted")


def test_intro_autoplays(open_page):
    page = open_page()
    page.wait_for_timeout(1500)
    s = _state(page)
    assert not s["paused"] and s["t"] > 0
    assert not shown(page, "#replay"), "no button while the intro plays"


def test_replay_appears_at_the_end_and_restarts(open_page):
    page = open_page()
    page.wait_for_timeout(500)
    page.evaluate("vid.playbackRate = 8")  # fast-forward to the end (works on any web server)
    page.wait_for_function("vid.ended", timeout=8000)
    assert shown(page, "#replay")
    assert page.get_attribute("#replay", "aria-label") == "Replay intro"
    assert page.locator("#replay").inner_text().strip() == "", "replay is an icon-only button"
    page.evaluate("vid.playbackRate = 1")
    page.click("#replay")
    page.wait_for_timeout(500)
    s = _state(page)
    assert not s["paused"] and s["t"] < 2
    assert not shown(page, "#replay")


def test_first_tap_does_not_restart_a_playing_intro(open_page):
    page = open_page()
    page.wait_for_timeout(1500)
    before = _state(page)["t"]
    page.tap("h1")
    page.wait_for_timeout(300)
    assert _state(page)["t"] > before


def test_blocked_autoplay_shows_logo_and_starts_on_first_tap(open_page):
    """iPhone in Low Power Mode, or a link opened inside WhatsApp/Instagram."""
    page = open_page(block_autoplay=True)
    page.wait_for_timeout(1200)
    assert _state(page)["paused"]
    assert shown(page, "#replay") and page.get_attribute("#replay", "aria-label") == "Play intro"
    assert page.evaluate("vid.poster").endswith(".jpg"), "the finished logo should show instead of a blank box"
    assert shown(page, "#introStill") and "rev" in page.get_attribute("#introStill", "class"), \
        "the finished logo should animate in when the video can't autoplay"
    assert shown(page, "#introSweep"), "the gold light sweep should play over the logo"
    page.wait_for_timeout(1000)
    assert page.evaluate("getComputedStyle(document.getElementById('introStill')).opacity") == "1"
    page.tap("h1")
    page.wait_for_timeout(800)
    s = _state(page)
    assert not s["paused"] and s["t"] > 0
    assert not shown(page, "#introStill") and not shown(page, "#introSweep"), "the logo reveal should give way to the video"


def test_reduce_motion_shows_still_logo(open_page):
    page = open_page(reduced_motion="reduce")
    page.wait_for_timeout(1000)
    assert _state(page)["paused"]
    assert shown(page, "#replay") and shown(page, "#introStill")
    assert page.evaluate("getComputedStyle(document.getElementById('introStill')).animationName") == "none", \
        "no animation for people who turned on Reduce Motion"


def test_no_logo_overlay_when_the_video_autoplays(open_page):
    page = open_page()
    page.wait_for_timeout(1500)
    assert not shown(page, "#introStill") and not shown(page, "#introSweep")
