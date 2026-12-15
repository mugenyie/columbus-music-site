# Columbus Music website

One-page website for Columbus Music: live saxophone, event sound (PA), live event streaming and podcast kit hire, with a booking form that sends requests to WhatsApp or email.

Live site: https://columbusmusic.pages.dev

## Files

| File | What it is |
|---|---|
| `index.html` | The whole site: layout, styles, packages, signature songs and booking form |
| `media/intro-v3.mp4` | Logo reveal intro at the top of the page (rename it, e.g. to `intro-v4.mp4`, whenever you replace it, so phones fetch the new one) |
| `media/intro-v3.jpg` | Still of the finished logo, shown when a phone blocks autoplay |
| `functions/media/[[path]].js` | Sends files in `media/` in pieces when asked. iPhones need this to play the video: keep videos in `media/` |
| `logo.jpg` | Logo used in the header and footer |
| `og.jpg` | Preview image shown when the link is shared on WhatsApp, Facebook etc. |
| `favicon-32.png`, `apple-touch-icon.png` | Browser tab and phone home-screen icons |
| `fonts/` | Manrope (headings) and Inter (text), served from the site itself for speed |
| `_headers` | Cloudflare caching and security headers |
| `robots.txt` | Lets search engines index the site |

There is no build step. The files are served exactly as they are.

## Common edits (all in `index.html`)

- **WhatsApp number and email:** search for `const CFG` near the bottom. WhatsApp is in international format with no `+` or spaces, e.g. `256787744279`.
- **Signature songs:** search for `const TRACKS`. Each line is `[title, artist, style, group, video link]`. Groups are `jazz`, `love`, `africa`, `worship`. Put a YouTube/TikTok link in the last slot to show a "Watch" link for that song.
- **Packages:** search for `id="services"` for the cards, and `name="services"` for the booking form options.

## Deploying

The site is deployed with Cloudflare Pages, connected to this GitHub repository. Every push to `main` goes live automatically.

Cloudflare Pages settings:

- Framework preset: **None**
- Build command: *(empty)*
- Build output directory: `/`

## Custom domain (later)

In Cloudflare: Workers & Pages → the `columbusmusic` project → Custom domains → Set up a custom domain. After the domain is live, replace `https://columbusmusic.pages.dev` in the `<head>` of `index.html` (canonical and `og:` tags) with the new address.

## Tests

`tests/` holds about 100 automated checks that open the site in a real browser (Chromium) and confirm the details that must always work:

- **Intro:** autoplays muted on phones; shows the finished logo with a play button when a phone blocks autoplay; replay button at the end; the video file stays iPhone-safe and under 500 KB.
- **Layout:** no sideways scrolling from small phones (320px) to desktop and phones held sideways; header on one line; nothing smaller than 13px; buttons big enough to tap; no underlined links; gold scrollbars; back-to-top button.
- **Booking form:** each package shows only its own questions; party theme follows the event type; hidden answers aren't sent; the WhatsApp and email messages are complete and go to the right number and address; unfinished requests are remembered.
- **Songs and phone:** the 18 signature songs, filters and Add buttons; country search ("uk", "+44", "dubai"...); numbers sent in international format.
- **Search and content:** title, description, link previews, Google business details, sitemap, Search Console tag; no "introduction" or highlight-video wording; music style list.

They run automatically on GitHub after every change (Actions tab). To run them on a computer:

```
pip install -r tests/requirements.txt
python -m playwright install chromium
pytest tests
```

After every change, GitHub also checks the live site (`tests/test_live.py`): that Cloudflare published the new version, and that the intro video is served in pieces, which iPhones need to play it. To run that yourself: `BASE_URL=https://columbusmusic.pages.dev pytest tests/test_live.py`.
