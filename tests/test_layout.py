"""Page-wide checks in a real browser: loading, layout on every screen size, links, buttons."""
import pytest

from conftest import shown

SCREENS = [(320, 640), (360, 780), (390, 844), (414, 896), (768, 1024), (1280, 800), (844, 390)]


def test_loads_cleanly_without_other_websites(open_page):
    page = open_page()
    page.wait_for_timeout(800)
    assert page.errors == []
    assert page.external == [], f"page contacted other websites: {page.external[:3]}"
    fonts = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
    assert "Inter" in fonts and "Manrope" in fonts


@pytest.mark.parametrize("width,height", SCREENS)
def test_no_sideways_scrolling(open_page, width, height):
    page = open_page(width, height)
    for value in ["Live Sax Set", "Live Event Stream", "Podcast Kit Hire"]:
        page.locator(f'input[value="{value}"]').click()
    assert page.evaluate("document.documentElement.scrollWidth") == width
    sticking_out = page.evaluate("""() => {
        const W = document.documentElement.clientWidth;
        return [...document.querySelectorAll('body *')]
          .filter(e => !e.closest('[hidden]') && !e.closest('#ccPanel') && e.getClientRects().length)
          .filter(e => { const r = e.getBoundingClientRect(); return r.right > W + 1 || r.left < -1; })
          .map(e => e.id || e.className || e.tagName).slice(0, 5);
    }""")
    assert sticking_out == []


@pytest.mark.parametrize("width", [360, 375, 390, 414])
def test_header_stays_on_one_line(open_page, width):
    page = open_page(width, 800)
    assert page.locator("header .wm").bounding_box()["height"] < 24, "wordmark wrapped onto two lines"
    assert page.locator("header .btn").bounding_box()["height"] <= 48, "'Get a quote' wrapped onto two lines"


@pytest.mark.parametrize("width", [320, 340, 360, 375, 390, 414, 768])
def test_header_text_never_runs_into_the_button(open_page, width):
    page = open_page(width, 800)
    clash = page.evaluate("""() => {
        const wm = document.querySelector('header .wm'), btn = document.querySelector('header .btn');
        if (getComputedStyle(wm).display === 'none') return null;
        const r = document.createRange(); r.selectNodeContents(wm);
        const text = r.getBoundingClientRect(), b = btn.getBoundingClientRect();
        return text.right > b.left - 4 ? {textEnds: Math.round(text.right), buttonStarts: Math.round(b.left)} : null;
    }""")
    assert clash is None, f"'COLUMBUS MUSIC' overlaps 'Get a quote' at {width}px: {clash}"


def test_smallest_phones_show_logo_and_button_only(open_page):
    page = open_page(320, 640)
    assert not page.locator("header .wm").is_visible()
    assert page.locator("header .btn").bounding_box()["height"] <= 48


def test_buttons_are_big_enough_to_tap(open_page):
    page = open_page()
    pick = page.locator('input[value="Live Sax Set"]')
    pick.click()
    small = page.evaluate("""() => [...document.querySelectorAll('button, a.btn, .chip span, .add, .cc, .social a')]
        .filter(e => !e.closest('[hidden]') && e.getClientRects().length && e.getBoundingClientRect().height < 40)
        .map(e => e.textContent.trim().slice(0, 20))""")
    assert small == []


def test_no_text_smaller_than_13px(open_page):
    page = open_page()
    tiny = page.evaluate("""() => [...document.querySelectorAll('p, span, small, label, li, b, a, button, legend, h1, h2, h3')]
        .filter(e => !e.closest('[hidden]') && e.getClientRects().length
                  && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
                  && parseFloat(getComputedStyle(e).fontSize) < 13)
        .map(e => e.textContent.trim().slice(0, 20))""")
    assert tiny == []


def test_links_have_no_underlines(open_page):
    page = open_page()
    underlined = page.evaluate("""() => [...document.querySelectorAll('a, button')]
        .filter(e => getComputedStyle(e).textDecorationLine.includes('underline'))
        .map(e => e.textContent.trim().slice(0, 20))""")
    assert underlined == []


def test_contacts_work_without_javascript(open_page):
    """Search bots and link previews don't run scripts: contacts must be plain links."""
    page = open_page(js=False)
    assert page.get_attribute("#heroWa", "href") == "https://wa.me/256787744279"
    assert page.get_attribute("#ftWa a", "href") == "https://wa.me/256787744279"
    assert page.get_attribute("#ftMail a", "href") == "mailto:columbus.ug@gmail.com"
    assert "coming soon" not in page.inner_text("footer").lower()


def test_social_links_in_footer(open_page):
    page = open_page()
    links = page.evaluate("[...document.querySelectorAll('footer .social a')].map(a => a.href)")
    assert links == [
        "https://www.instagram.com/c.o.l.u.m.b.u.s",
        "https://www.tiktok.com/@columbusmusic",
        "https://www.youtube.com/@ColumbusMusicOfficial",
    ]
    assert page.locator(".follow").count() == 0, "social links belong in the footer only"


def test_back_to_top(open_page):
    page = open_page()
    assert not shown(page, "#toTop"), "back-to-top should be hidden at the top of the page"
    page.evaluate("window.scrollTo(0, 2500)")
    page.wait_for_timeout(150)
    assert shown(page, "#toTop")
    box = page.locator("#toTop").bounding_box()
    assert box["x"] + box["width"] > 390 - 30 and box["y"] + box["height"] > 844 - 40, "should sit in the bottom-right corner"
    page.click("#toTop")
    page.wait_for_function("window.scrollY === 0", timeout=3000)
    page.wait_for_timeout(150)
    assert not shown(page, "#toTop")


def test_scrollbars_are_gold(open_page):
    page = open_page()
    css = page.evaluate("[...document.styleSheets].flatMap(s => [...s.cssRules].map(r => r.cssText)).join(' ')")
    assert "::-webkit-scrollbar-thumb" in css and "220, 170, 72" in css
