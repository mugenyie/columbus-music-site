"""Signature songs catalogue, song requests, and the phone country picker."""
import pytest

from conftest import hide_toast, pick, shown


def request_titles(page):
    return page.evaluate("[...document.querySelectorAll('#songs .s-title')].map(i => i.value).filter(Boolean)")


def visible_tracks(page):
    return page.evaluate("[...document.querySelectorAll('.trk')].filter(t => !t.hidden).length")


# ---------- signature songs ----------

def test_catalogue_has_18_songs_in_4_groups(open_page):
    page = open_page(1280, 800)
    groups = page.evaluate("[...document.querySelectorAll('.trk')].map(t => t.dataset.g)")
    assert len(groups) == 18
    assert {g: groups.count(g) for g in set(groups)} == {"jazz": 3, "love": 8, "africa": 5, "worship": 2}


@pytest.mark.parametrize("group,count", [("jazz", 3), ("love", 8), ("africa", 5), ("worship", 2), ("all", 18)])
def test_style_filters(open_page, group, count):
    page = open_page(1280, 800)
    page.locator(f'input[name="trkf"][value="{group}"]').click()
    assert visible_tracks(page) == count


def test_phones_show_6_songs_then_all(open_page):
    page = open_page()
    assert visible_tracks(page) == 6 and shown(page, "#trkMore")
    page.click("#trkMore")
    assert visible_tracks(page) == 18 and not shown(page, "#trkMore")


def test_add_puts_song_in_requests_and_tapping_again_removes_it(open_page):
    page = open_page()
    add = page.locator(".add").first
    add.click()
    assert add.get_attribute("aria-pressed") == "true" and add.inner_text() == "Added"
    assert "Loving You - Kenny G" in request_titles(page)
    assert "Choose Sax Surprise or Live Sax Set" in page.inner_text("#toast")
    hide_toast(page)
    add.click()
    assert add.get_attribute("aria-pressed") == "false"
    assert "Loving You - Kenny G" not in request_titles(page)


def test_no_package_reminder_once_a_sax_package_is_picked(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    page.locator(".add").nth(3).click()
    assert "Choose Sax Surprise" not in page.inner_text("#toast")


def test_song_rows_can_be_added_and_removed(open_page):
    page = open_page()
    pick(page, "Live Sax Set")
    page.click("#addSong")
    assert page.locator("#songs .song").count() == 2
    page.locator("#songs .song .x").last.click()
    assert page.locator("#songs .song").count() == 1


def test_song_request_note_links_to_catalogue(open_page):
    page = open_page()
    pick(page, "Live Sax Set")
    assert page.locator('.fine a[href="#signature"]').count() == 1
    assert "signature songs" in page.inner_text(".fine")


# ---------- phone country picker ----------

def test_phone_defaults_to_uganda(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    assert page.inner_text("#ccShow").endswith("+256")
    assert page.get_attribute("#phone", "placeholder") == "772 123 456"


@pytest.mark.parametrize("query,first", [
    ("uk", "GB"), ("+44", "GB"), ("keny", "KE"), ("dubai", "AE"),
    ("drc", "CD"), ("congo", "CD"), ("usa", "US"), ("uganda", "UG"),
])
def test_country_search_puts_the_right_country_first(open_page, query, first):
    page = open_page()
    pick(page, "Sax Surprise")
    page.click("#ccBtn")
    assert page.evaluate("document.activeElement.id") == "ccSearch", "search box should be ready to type in"
    page.fill("#ccSearch", query)
    assert page.locator("#ccList li[data-cc]").first.get_attribute("data-cc") == first


def test_country_search_with_no_match(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    page.click("#ccBtn")
    page.fill("#ccSearch", "zzz")
    assert page.locator("#ccList li[data-cc]").count() == 0
    assert "No country found" in page.inner_text("#ccList")


def test_country_picker_closes_without_changing(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    for close in ["Escape", "x", "outside"]:
        page.click("#ccBtn")
        page.fill("#ccSearch", "kenya")
        if close == "Escape":
            page.keyboard.press("Escape")
        elif close == "x":
            page.click("#ccClose")
        else:
            page.mouse.click(195, 30)
        assert not shown(page, "#ccPanel"), f"closing with {close} failed"
        assert page.inner_text("#ccShow").endswith("+256")


def test_tapping_a_country_picks_it(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    page.click("#ccBtn")
    page.fill("#ccSearch", "united kingdom")
    page.click('#ccList li[data-cc="GB"]')
    assert page.inner_text("#ccShow").endswith("+44")
    assert page.evaluate("document.activeElement.id") == "phone"


@pytest.mark.parametrize("country,typed,sent", [
    ("UG", "0772 123 456", "+256 772123456"),
    ("UG", "256772123456", "+256 772123456"),
    ("GB", "07911 123456", "+44 7911123456"),
    ("UG", "+1 202 555 0143", "+12025550143"),
])
def test_phone_numbers_are_sent_in_international_format(open_page, country, typed, sent):
    page = open_page()
    pick(page, "Sax Surprise")
    pick(page, "Birthday surprise")
    page.fill("#date", "2027-01-30")
    page.fill("#name", "Test Client")
    page.evaluate("c => { document.getElementById('cc').value = c; }", country)
    page.fill("#phone", typed)
    page.click("button[type=submit]")
    page.wait_for_timeout(150)
    assert f"Phone: {sent}" in page.inner_text("#msg")


def test_too_short_phone_number_is_refused(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    pick(page, "Birthday surprise")
    page.fill("#date", "2027-01-30")
    page.fill("#name", "Test Client")
    page.fill("#phone", "0772")
    page.click("button[type=submit]")
    page.wait_for_timeout(150)
    assert not shown(page, "#review")
    assert "phone or WhatsApp number" in page.inner_text("#e-contact")
