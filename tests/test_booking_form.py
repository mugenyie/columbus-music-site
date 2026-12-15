"""The 'Request a quote' form: which questions show for which package, and what gets sent."""
from urllib.parse import unquote

import pytest

from conftest import fill_contact, pick, shown, submit

SECTIONS = {
    "event": "#fsEvent",
    "music": "#fsMusic",
    "when": "#fsWhen",
    "how_long": "#lenWrap",
    "guests": "#guestWrap",
    "stream": "#streamBox",
    "podcast": "#podBox",
    "details": "#fsDetails",
}

PACKAGES = {
    "Sax Surprise": dict(
        show={"event", "music", "when", "how_long", "guests", "details"},
        events={"Birthday surprise", "Proposal", "Anniversary", "Private dinner", "Graduation", "Other"},
    ),
    "Live Sax Set": dict(
        show={"event", "music", "when", "how_long", "guests", "details"},
        events={"Birthday surprise", "Proposal", "Wedding / reception", "Anniversary", "Corporate event",
                "Product launch", "Private dinner", "Church / gospel", "Graduation", "Other"},
    ),
    "Event Sound (PA)": dict(
        show={"event", "when", "how_long", "guests", "details"},
        events={"Birthday surprise", "Wedding / reception", "Anniversary", "Corporate event", "Conference / seminar",
                "Product launch", "Private dinner", "Church / gospel", "Graduation", "Other"},
    ),
    "Live Event Stream": dict(
        show={"event", "when", "how_long", "guests", "stream", "details"},
        events={"Birthday surprise", "Wedding / reception", "Anniversary", "Corporate event", "Conference / seminar",
                "Product launch", "Church / gospel", "Graduation", "Other"},
    ),
    "Podcast Kit Hire": dict(show={"when", "podcast", "details"}, events=set()),
}


def visible_events(page):
    return set(page.evaluate(
        "[...document.querySelectorAll('#fsEvent .chip[data-for]')].filter(c => !c.hidden).map(c => c.textContent.trim())"
    ))


def test_starts_with_only_the_packages(open_page):
    page = open_page()
    assert shown(page, "#pickFirst")
    for sel in SECTIONS.values():
        assert not shown(page, sel)
    assert not shown(page, "#actions")
    assert page.locator('input[name="services"]').count() == 5


@pytest.mark.parametrize("package", list(PACKAGES))
def test_each_package_shows_only_its_questions(open_page, package):
    page = open_page()
    pick(page, package)
    expected = PACKAGES[package]
    for name, sel in SECTIONS.items():
        assert shown(page, sel) == (name in expected["show"]), f"{package}: '{name}' section visibility is wrong"
    if expected["events"]:
        assert visible_events(page) == expected["events"]
    assert not shown(page, "#pickFirst") and shown(page, "#actions")


def test_podcast_only_wording(open_page):
    page = open_page()
    pick(page, "Podcast Kit Hire")
    assert page.inner_text("#dateLbl") == "Date you need the kit"
    assert page.inner_text("#venueLbl") == "Where will you record?"
    assert not shown(page, "#consentWrap"), "no filming consent when the client runs the kit"
    pick(page, "Columbus Music runs it")
    assert shown(page, "#consentWrap")
    assert page.inner_text("#consentWhat") == "my recording session"


def test_two_packages_show_both_sets_of_questions(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    pick(page, "Podcast Kit Hire")
    assert shown(page, "#fsMusic") and shown(page, "#podBox")
    assert page.inner_text("#dateLbl") == "Event date"


def test_company_stream_extras_only_for_company_events(open_page):
    page = open_page()
    pick(page, "Live Event Stream")
    pick(page, "Wedding / reception")
    assert not shown(page, "#corpWrap")
    for event in ["Corporate event", "Conference / seminar", "Product launch"]:
        pick(page, event)
        assert shown(page, "#corpWrap"), f"{event} should ask about slides and panels"


@pytest.mark.parametrize("event,theme", [
    ("Birthday surprise", "Birthday"),
    ("Proposal", "Love & romance"),
    ("Wedding / reception", "Love & romance"),
    ("Anniversary", "Love & romance"),
    ("Private dinner", "Relaxed dinner"),
    ("Church / gospel event", "Thanksgiving"),
    ("Graduation", "Graduation"),
])
def test_party_theme_is_picked_from_the_event(open_page, event, theme):
    page = open_page()
    pick(page, "Live Sax Set")
    pick(page, event)
    assert page.evaluate("document.querySelector('[name=ptheme]:checked').value") == theme
    assert shown(page, "#themeAuto")


def test_clients_own_theme_choice_is_never_overwritten(open_page):
    page = open_page()
    pick(page, "Live Sax Set")
    pick(page, "Birthday surprise")
    pick(page, "Party & dance")
    pick(page, "Wedding / reception")
    assert page.evaluate("document.querySelector('[name=ptheme]:checked').value") == "Party & dance"
    assert not shown(page, "#themeAuto")


def test_other_theme_asks_for_their_own(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    assert not shown(page, "#themeOtherWrap")
    page.locator('input[name="ptheme"][value="Other"]').click()
    assert shown(page, "#themeOtherWrap")
    page.fill("#themeOther", "Welcome home")
    pick(page, "Birthday surprise")
    page.fill("#date", "2027-03-06")
    fill_contact(page)
    assert "Party theme: Welcome home" in submit(page)


def test_form_refuses_incomplete_requests(open_page):
    page = open_page()
    page.evaluate("document.getElementById('actions').hidden = false")
    assert submit(page) == ""
    pick(page, "Live Sax Set")
    assert submit(page) == ""
    for err in ["#e-event", "#e-date", "#e-contact"]:
        assert page.inner_text(err).strip(), f"{err} should explain what's missing"


def test_podcast_only_does_not_require_an_event_type(open_page):
    page = open_page()
    pick(page, "Podcast Kit Hire")
    page.fill("#date", "2027-01-10")
    fill_contact(page)
    assert "Packages: Podcast Kit Hire" in submit(page)


def test_full_request_message_and_send_buttons(open_page):
    page = open_page()
    pick(page, "Live Sax Set")
    pick(page, "Wedding / reception")
    for value in ["Afro House", "Jazz", "2 hours", "Outdoor", "100 to 300"]:
        pick(page, value)
    page.fill("#songs .s-title", "Perfect - Ed Sheeran")
    page.select_option("#songs .s-moment", "First dance")
    page.fill("#date", "2027-02-13")
    page.fill("#time", "18:30")
    page.fill("#venue", "Munyonyo")
    fill_contact(page)
    page.check("#consent")
    msg = submit(page)
    for line in [
        "Packages: Live Sax Set",
        "Event: Wedding / reception",
        "Party theme: Love & romance",
        "Music styles: Afro House, Jazz",
        "1. Perfect - Ed Sheeran (for first dance)",
        "Date: Sat, 13 Feb 2027, starting 6:30 pm",
        "Time needed: 2 hours",
        "Venue: Munyonyo (outdoor)",
        "Guests: 100 to 300",
        "Name: Test Client",
        "Phone: +256 772123456",
        "Photos and videos for promotion: Allowed",
    ]:
        assert line in msg, f"missing from message: {line}"
    wa = page.get_attribute("#sendWa", "href")
    assert wa.startswith("https://wa.me/256787744279?text=")
    assert unquote(wa.split("text=", 1)[1]).strip() == msg.strip()
    mail = page.get_attribute("#sendMail", "href")
    assert mail.startswith("mailto:columbus.ug@gmail.com?subject=")
    assert "Wedding" in unquote(mail)


def test_answers_for_hidden_sections_are_not_sent(open_page):
    page = open_page()
    pick(page, "Sax Surprise")
    pick(page, "Birthday surprise")
    pick(page, "Afrobeat")
    pick(page, "Sax Surprise")      # untick
    pick(page, "Podcast Kit Hire")
    page.fill("#date", "2027-01-10")
    fill_contact(page)
    msg = submit(page)
    assert "Event:" not in msg and "Music styles" not in msg and "Party theme" not in msg


def test_unfinished_request_is_remembered(open_page):
    page = open_page()
    pick(page, "Live Sax Set")
    pick(page, "Wedding / reception")
    pick(page, "Party & dance")
    page.fill("#songs .s-title", "Test song")
    page.click("#ccBtn")
    page.fill("#ccSearch", "uk")
    page.keyboard.press("Enter")
    page.fill("#phone", "07911 123456")
    page.reload()
    assert page.is_checked('input[value="Live Sax Set"]')
    assert page.is_checked('input[value="Wedding / reception"]')
    assert page.is_checked('input[name="ptheme"][value="Party & dance"]')
    assert page.input_value("#songs .s-title") == "Test song"
    assert page.inner_text("#ccShow").endswith("+44")
    assert page.input_value("#phone") == "07911 123456"


def test_clear_form_starts_over(open_page):
    page = open_page()
    pick(page, "Live Sax Set")
    page.click("#ccBtn")
    page.fill("#ccSearch", "kenya")
    page.keyboard.press("Enter")
    page.click("#clear")
    assert not page.is_checked('input[value="Live Sax Set"]')
    assert shown(page, "#pickFirst")
    assert page.inner_text("#ccShow").endswith("+256")


def test_hand_hint_shows_once_form_is_reached_and_stops_on_tap(open_page):
    page = open_page()
    assert not shown(page, "#hand")
    page.evaluate("document.getElementById('book').scrollIntoView()")
    page.wait_for_timeout(1300)
    assert shown(page, "#hand"), "the tapping hand should play when the form comes into view"
    assert page.evaluate("[...document.querySelectorAll('input[name=services]:checked')].length") == 0, \
        "the hand must never select anything"
    pick(page, "Sax Surprise")
    assert not shown(page, "#hand")


def test_hand_hint_skipped_for_reduce_motion(open_page):
    page = open_page(reduced_motion="reduce")
    page.evaluate("document.getElementById('book').scrollIntoView()")
    page.wait_for_timeout(1300)
    assert not shown(page, "#hand")
