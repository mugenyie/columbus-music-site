# Columbus Music website

One-page website for Columbus Music: live saxophone, event sound (PA), live event streaming and podcast kit hire, with a booking form that sends requests to WhatsApp or email.

Live site: https://columbusmusic.pages.dev

## Files

| File | What it is |
|---|---|
| `index.html` | The whole site: layout, styles, packages, signature songs and booking form |
| `intro-v3.mp4` | Logo reveal intro at the top of the page (rename it, e.g. to `intro-v4.mp4`, whenever you replace it, so phones fetch the new one) |
| `intro-v3.jpg` | Still of the finished logo, shown when a phone blocks autoplay |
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
