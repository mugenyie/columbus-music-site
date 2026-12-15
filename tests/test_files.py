"""Checks on the files themselves: intro video compatibility, sizes, SEO and wording."""
import json
import re

from PIL import Image

from conftest import SITE, html, intro_video_path

PAGE_COLOUR = (11, 10, 8)  # #0b0a08


# ---------- intro video: must autoplay on iPhones ----------

def _avc_config(data):
    """Return (profile, level, max_ref_frames) from the H.264 settings stored in an MP4."""
    i = data.find(b"avcC")
    assert i > 0, "intro video is not H.264"
    profile, level = data[i + 5], data[i + 7]
    sps_len = int.from_bytes(data[i + 10:i + 12], "big")
    raw = data[i + 12:i + 12 + sps_len]
    sps = bytearray()  # drop emulation-prevention bytes (00 00 03)
    zeros = 0
    for b in raw:
        if zeros >= 2 and b == 3:
            zeros = 0
            continue
        sps.append(b)
        zeros = zeros + 1 if b == 0 else 0
    bits = "".join(f"{b:08b}" for b in sps[4:])  # skip NAL header, profile, flags, level
    pos = 0

    def ue():
        nonlocal pos
        n = 0
        while bits[pos] == "0":
            n += 1
            pos += 1
        pos += 1
        val = int(bits[pos:pos + n] or "0", 2) + (1 << n) - 1
        pos += n
        return val

    ue()  # seq_parameter_set_id
    if profile in (100, 110, 122, 244, 44, 83, 86, 118, 128, 138, 139, 134, 135):
        if ue() == 3:
            pos += 1
        ue(); ue(); pos += 1
        if bits[pos] == "1":
            raise AssertionError("custom scaling lists are not expected in the intro video")
        pos += 1
    ue()  # log2_max_frame_num_minus4
    poc_type = ue()
    if poc_type == 0:
        ue()
    elif poc_type == 1:
        pos += 1
        ue(); ue()
        for _ in range(ue()):
            ue()
    return profile, level, ue()


def test_intro_video_is_iphone_safe():
    path = intro_video_path()
    assert path.exists(), f"{path.name} is referenced in index.html but missing"
    data = path.read_bytes()
    profile, level, refs = _avc_config(data)
    assert profile in (66, 77), f"profile {profile}: use Baseline (66) or Main (77), not High, so iPhones autoplay it"
    assert level <= 31, f"level {level / 10}: keep it at 3.1 or lower"
    assert refs <= 4, f"{refs} reference frames: keep 4 or fewer"
    assert data.find(b"moov") < data.find(b"mdat"), "encode with -movflags +faststart so it starts streaming at once"
    assert b"soun" not in data[: data.find(b"mdat")], "the intro should have no sound track"


def test_intro_video_is_served_in_pieces():
    """Cloudflare's static hosting can't send part of a file; iPhones need that to play video.
    Videos must live in media/, where functions/media/[[path]].js handles it."""
    assert intro_video_path().parent.name == "media", "keep the intro video in the media/ folder"
    fn = (SITE / "functions" / "media" / "[[path]].js").read_text()
    for must in ("206", "Content-Range", "Accept-Ranges", "env.ASSETS.fetch"):
        assert must in fn, f"the media function no longer handles {must}"


def test_intro_video_is_light():
    size_kb = intro_video_path().stat().st_size / 1024
    assert size_kb < 500, f"intro video is {size_kb:.0f} KB; keep it under 500 KB for mobile data"


def test_intro_still_blends_into_the_page():
    still = re.search(r"vid\.poster = '([^']+)'", html())
    assert still, "no still image set for blocked autoplay"
    im = Image.open(SITE / still.group(1)).convert("RGB")
    w, h = im.size
    for x, y in [(2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)]:
        px = im.getpixel((x, y))
        assert all(abs(a - b) <= 3 for a, b in zip(px, PAGE_COLOUR)), f"still edge {px} doesn't match the page colour"


def test_first_visit_download_budget():
    files = [SITE / "index.html", intro_video_path(), SITE / "logo.jpg", *sorted((SITE / "fonts").glob("*.woff2"))]
    total_kb = sum(f.stat().st_size for f in files) / 1024
    assert total_kb < 650, f"first visit downloads {total_kb:.0f} KB; keep it under 650 KB"


def test_logo_is_small():
    im = Image.open(SITE / "logo.jpg")
    assert im.size[0] <= 128 and (SITE / "logo.jpg").stat().st_size < 15_000


# ---------- fonts: served from the site, nothing from Google ----------

def test_fonts_are_self_hosted():
    page = html()
    assert "fonts.googleapis.com" not in page and "fonts.gstatic.com" not in page
    for name in ("inter-latin-wght.woff2", "manrope-latin-wght.woff2"):
        assert (SITE / "fonts" / name).exists()
        assert f"fonts/{name}" in page


# ---------- search engines and link previews ----------

def test_title_description_and_previews():
    page = html()
    assert re.search(r"<title>[^<]*Kampala[^<]*</title>", page)
    assert 'name="description"' in page
    assert '<link rel="canonical" href="https://columbusmusic.pages.dev/">' in page
    for prop in ("og:title", "og:description", "og:image", "og:url"):
        assert f'property="{prop}"' in page, f"missing {prop}"
    assert (SITE / "og.jpg").exists()
    assert 'name="google-site-verification"' in page


def test_business_details_for_google():
    m = re.search(r'<script type="application/ld\+json" id="ld">(.*?)</script>', html(), re.S)
    data = json.loads(m.group(1))
    assert data["@type"] == "EntertainmentBusiness"
    assert data["telephone"] == "+256787744279"
    assert data["email"] == "columbus.ug@gmail.com"
    services = [o["itemOffered"]["name"] for o in data["hasOfferCatalog"]["itemListElement"]]
    assert services == ["Sax Surprise", "Live Sax Set", "Event Sound (PA)", "Live Event Stream", "Podcast Kit Hire"]
    assert set(data["sameAs"]) == {
        "https://www.instagram.com/c.o.l.u.m.b.u.s",
        "https://www.tiktok.com/@columbusmusic",
        "https://www.youtube.com/@ColumbusMusicOfficial",
    }


def test_robots_and_sitemap():
    assert "Sitemap: https://columbusmusic.pages.dev/sitemap.xml" in (SITE / "robots.txt").read_text()
    assert "<loc>https://columbusmusic.pages.dev/</loc>" in (SITE / "sitemap.xml").read_text()


# ---------- wording decisions that should stay ----------

def test_introductions_are_not_promoted():
    assert "introduction" not in html().lower()


def test_highlight_video_bonus_is_gone():
    assert "highlight" not in html().lower()


def test_music_styles():
    styles = re.findall(r'name="genres" value="([^"]+)"', html())
    assert styles == ["Afrobeat", "Amapiano", "Afro House", "Jazz", "Gospel & worship", "R&B & soul",
                      "Love songs", "Ugandan hits", "Reggae & dancehall", "Old school classics"]


def test_contact_details():
    page = html()
    assert "wa: '256787744279'" in page and "email: 'columbus.ug@gmail.com'" in page
