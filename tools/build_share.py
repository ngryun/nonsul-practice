"""Redraw the pictures a link to the site shows: the tab icon's PNG copies and the share card.

    python3 tools/build_share.py

assets/icon.svg is drawn by hand. This turns it into assets/icon-192.png and assets/apple-touch-icon.png
(a full square, because a phone rounds the corners itself) and sets it beside the site's name over the
banner painting as assets/share.jpg, the 1200 x 630 picture that messengers show for the address.
Run it after changing the icon, the painting or the words below. It needs Playwright and fetches nothing.
The card names only what the public address offers, so it leaves out the teacher-interview courses for now.
"""
import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

ASSETS = Path(__file__).resolve().parents[1] / "assets"
CARD = """<!doctype html><meta charset="utf-8"><style>
* { margin: 0; box-sizing: border-box; }
body { font-family: 'Apple SD Gothic Neo', 'Noto Sans KR', 'Malgun Gothic', sans-serif; }
.card { position: relative; width: 1200px; height: 630px; overflow: hidden; background: url(%s) no-repeat 100%% 62%% / auto 118%%; }
.veil { position: absolute; inset: 0; background: linear-gradient(90deg, #f5f8fc 0, #f5f8fcf5 34%%, #f5f8fcd0 50%%, #f5f8fc55 64%%, #f5f8fc00 78%%); }
.text { position: absolute; left: 84px; top: 0; bottom: 0; display: flex; flex-direction: column; justify-content: center; gap: 26px; }
.eyebrow { display: flex; align-items: center; gap: 16px; font-size: 30px; font-weight: 700; color: #00517e; letter-spacing: -.01em; }
.eyebrow svg { width: 58px; height: 58px; }
h1 { font-size: 86px; line-height: 1.12; letter-spacing: -.045em; font-weight: 800; color: #0b3a5c; }
p { font-size: 35px; line-height: 1.42; font-weight: 600; color: #2c4760; letter-spacing: -.02em; }
</style><div class="card"><div class="veil"></div><div class="text">
<div class="eyebrow">%s<span>2027 강원교육 · 35일 공부</span></div>
<h1>강원교육을<br>생각하다</h1>
<p>교육전문직 논술 · 기획 · 면접<br>문제와 예시답안으로 연습하기</p></div></div>"""


def main():
    icon = (ASSETS / "icon.svg").read_text(encoding="utf-8")
    painting = "data:image/webp;base64," + base64.b64encode((ASSETS / "gangwon-window.webp").read_bytes()).decode()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for name, size, drawing in (("icon-192.png", 192, icon), ("apple-touch-icon.png", 180, icon.replace('rx="14"', 'rx="0"'))):
            page = browser.new_page(viewport={"width": size, "height": size}, device_scale_factor=1)
            page.set_content("<style>* { margin: 0 } svg { display: block; width: 100vw; height: 100vh }</style>" + drawing)
            page.screenshot(path=str(ASSETS / name), omit_background=True)
            page.close()
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        page.set_content(CARD % (painting, icon))
        page.wait_for_function("document.fonts.status === 'loaded'")
        page.screenshot(path=str(ASSETS / "share.jpg"), type="jpeg", quality=86)
        browser.close()
    for name in ("icon-192.png", "apple-touch-icon.png", "share.jpg"):
        print(f"wrote assets/{name} ({(ASSETS / name).stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
