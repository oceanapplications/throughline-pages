#!/usr/bin/env python3
"""Stamp App Store conversion pieces onto the site. Idempotent; run from the repo root
after gen_guides.py / apply_nav.py (both rewrite the pages this touches).

1. Smart App Banner (<meta name="apple-itunes-app">) on every page: Safari on iPhone/iPad
   shows Apple's native "Open / Get" banner. No-op in every other browser.
2. Early app card right under the verdict box (.answer) on English guides. Most readers
   leave after the answer, long before the bottom CTA band, so the card repeats that
   page's band headline where they actually are.
3. Device-aware install path. Roughly half of real visitors are on Windows or Android and
   can't install from the page: Windows/Linux desktops get a QR code to scan with their
   iPhone (card and band), Android gets an honest "Apple devices only" line instead of a
   dead-end badge. Classes come from a tiny inline UA check, so there is no flash.
4. Click tracking: the existing app_store_click handler learns placement=answer_card.
"""
import glob
import re
import sys

STORE = "https://apps.apple.com/us/app/travelers-vpn/id6764288591"
BANNER = '<meta name="apple-itunes-app" content="app-id=6764288591">'

CSS_MARK = "/* app-card */"
CSS_END = "/* /app-card */"
CSS = CSS_MARK + """
    .app-card { display: flex; align-items: center; gap: 16px; margin: -14px 0 34px; padding: 16px 18px;
      background: linear-gradient(135deg, rgba(125,224,242,0.10), rgba(125,224,242,0.03));
      border: 1px solid rgba(125,224,242,0.28); border-radius: 12px; }
    .app-card > img { width: 52px; height: 52px; border-radius: 12px; flex: none; }
    .app-card .copy { flex: 1; min-width: 0; }
    .app-card .t { margin: 0; font-size: 16.5px; font-weight: 700; color: var(--text); line-height: 1.35; }
    .app-card .t .accent { color: var(--cyan); }
    .app-card .s { margin: 4px 0 0; font-size: 14px; color: var(--text-dim); }
    .app-card .go { flex: none; display: flex; flex-wrap: wrap; align-items: center; gap: 14px; }
    .app-card .store-badge img { height: 44px; display: block; }
    .qr-alt { display: none; align-items: center; gap: 10px; text-align: left; }
    .qr-alt img { width: 84px; height: 84px; border-radius: 8px; background: #fff; padding: 4px; display: block; }
    .qr-alt span { font-size: 12.5px; color: var(--text-dim); max-width: 92px; line-height: 1.35; }
    .cta-band .qr-alt { justify-content: center; margin: 18px auto 0; }
    .cta-band .qr-alt span { max-width: 190px; }
    .android-note { display: none; font-size: 13.5px; color: var(--text-dim); max-width: 200px; }
    html.tv-desk .qr-alt { display: flex; }
    html.tv-android .app-card .store-badge { display: none; }
    html.tv-android .android-note { display: block; }
    @media (max-width: 640px) {
      .app-card { flex-wrap: wrap; }
      .app-card .copy { flex-basis: calc(100% - 68px); }
      .app-card .go { width: 100%; justify-content: flex-start; padding-left: 68px; }
      .android-note { max-width: none; }
    }
    /* /app-card */
"""

UA_SCRIPT = (
    "<script>(function(){var u=navigator.userAgent,c=document.documentElement.classList;"
    "if(/Android/i.test(u))c.add('tv-android');"
    "else if(!/iPhone|iPad|iPod|Macintosh/.test(u)&&!/Mobi/i.test(u))c.add('tv-desk');})();</script>"
)

QR = ('<div class="qr-alt"><img src="/assets/app-store-qr.svg" alt="QR code for Traveler\'s VPN on the App Store" '
      'width="84" height="84" loading="lazy"><span>On your computer? Scan with your iPhone camera.</span></div>')

CARD_MARK = "<!-- app-card -->"
CARD_END = "<!-- /app-card -->"


def card(headline: str) -> str:
    return f"""{CARD_MARK}
    {UA_SCRIPT}
    <aside class="app-card">
      <img src="/assets/icon-512.png" alt="">
      <div class="copy">
        <p class="t">{headline}</p>
        <p class="s">Traveler's VPN: smart split tunneling for iPhone, iPad, and Mac. Free 3-day trial, no account.</p>
      </div>
      <div class="go">
        <a class="store-badge" href="{STORE}"><img src="/assets/app-store-badge.svg" alt="Download on the App Store"></a>
        {QR}
        <p class="android-note">Traveler's VPN is for iPhone, iPad, and Mac. On Android? <a href="/guides/best-vpn-for-china.html">See our honest ranking</a>.</p>
      </div>
    </aside>
    {CARD_END}"""


TRACK_OLD = "a.closest('.cta-band') ? 'cta_band' : 'body';"
TRACK_NEW = "a.closest('.cta-band') ? 'cta_band' : a.closest('.app-card') ? 'answer_card' : 'body';"


def stamp(path: str) -> list[str]:
    html = open(path, encoding="utf-8").read()
    orig = html
    did = []

    if BANNER not in html:
        html, n = re.subn(r'(<meta name="viewport"[^>]*>)', r"\1\n  " + BANNER, html, count=1)
        if n:
            did.append("banner")

    is_en_guide = (path.startswith("guides/") and path != "guides/index.html") or path.startswith("research/")
    band = re.search(r'<div class="cta-band">\s*<h2>(.*?)</h2>', html, re.S)

    if is_en_guide and band and 'class="answer"' in html:
        html = re.sub(re.escape(CSS_MARK) + r".*?" + re.escape(CSS_END) + r"\n  ", "", html, flags=re.S)
        html = html.replace("</style>", CSS + "  </style>", 1)
        did.append("css")
        html = re.sub(r"\n    " + re.escape(CARD_MARK) + r".*?" + re.escape(CARD_END) + r"\n", "", html, flags=re.S)
        headline = " ".join(band.group(1).split())
        html, n = re.subn(r'(<div class="answer">.*?</div>\n)', lambda m: m.group(1) + "\n    " + card(headline) + "\n", html, count=1, flags=re.S)
        if n:
            did.append("card")
        if 'class="qr-alt"' not in html.split('<div class="cta-band">', 1)[1].split("</div>", 1)[0]:
            html = re.sub(r'(<div class="cta-band">.*?<a class="store-badge"[^>]*>.*?</a>)', lambda m: m.group(1) + "\n    " + QR, html, count=1, flags=re.S)
            did.append("band-qr")
        if TRACK_OLD in html and TRACK_NEW not in html:
            html = html.replace(TRACK_OLD, TRACK_NEW)
            did.append("track")

    if html == orig:
        return []
    open(path, "w", encoding="utf-8").write(html)
    return did


def main():
    pages = sorted(p for p in glob.glob("**/*.html", recursive=True) if not p.startswith("_partials/"))
    touched = 0
    for p in pages:
        did = stamp(p)
        if did:
            touched += 1
            if "-v" in sys.argv:
                print(p, ",".join(did))
    print(f"apply_cta: {touched} of {len(pages)} pages updated")


if __name__ == "__main__":
    main()
