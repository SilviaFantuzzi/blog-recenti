import asyncio
import sys
from playwright.async_api import async_playwright

BASE = sys.argv[1]
OUT_DIR = sys.argv[2]
W, H = 720, 1280

OVERLAY_JS = """([title, sub]) => {
  let o = document.getElementById('promo-overlay');
  if (!o) { o = document.createElement('div'); o.id = 'promo-overlay'; document.body.appendChild(o); }
  o.style.cssText = 'position:fixed;inset:0;z-index:9999;display:flex;flex-direction:column;align-items:center;justify-content:center;background:rgba(21,19,28,0.82);color:#F3EDE6;text-align:center;padding:40px;opacity:0;transition:opacity .6s;font-family:Cormorant Garamond,serif';
  o.innerHTML = `<div style="font-size:64px;line-height:1.05;font-style:italic">${title}</div><div style="margin-top:22px;font-family:Karla,sans-serif;font-size:26px;letter-spacing:.12em;color:#D9BE9C">${sub}</div>`;
  requestAnimationFrame(() => o.style.opacity = 1);
}"""
HIDE_OVERLAY = "() => { const o = document.getElementById('promo-overlay'); if (o) { o.style.opacity = 0; setTimeout(() => o.remove(), 700); } }"


async def scroll(page, y, wait=1600):
    await page.evaluate(f"window.scrollTo({{top: {y}, behavior: 'smooth'}})")
    await page.wait_for_timeout(wait)


async def visit(page, path, label, depth=700):
    await page.click("[data-testid=mobile-menu-trigger]")
    await page.wait_for_timeout(900)
    await page.click(f"[data-testid=mobile-nav-{label}-link]")
    await page.wait_for_timeout(1800)
    await scroll(page, depth, 2000)
    await scroll(page, 0, 900)


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": W, "height": H}, record_video_dir=OUT_DIR,
                                        record_video_size={"width": W, "height": H})
        page = await ctx.new_page()
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(1500)
        await page.evaluate(OVERLAY_JS, ["Moonlit Archive ☾", "A QUIET PLACE FOR CURIOUS MINDS"])
        await page.wait_for_timeout(2600)
        await page.evaluate(HIDE_OVERLAY)
        await page.wait_for_timeout(1800)
        for y in (900, 1500, 2300, 3200, 4200):
            await scroll(page, y, 1900)
        await scroll(page, 0, 1200)
        for label, depth in (("books", 650), ("cinema", 600), ("writing", 600), ("mind", 600),
                             ("science", 600), ("about", 900)):
            await visit(page, "", label, depth)
        await page.click("[data-testid=mobile-menu-trigger]")
        await page.wait_for_timeout(700)
        await page.click("[data-testid=mobile-nav-books-link]")
        await page.wait_for_timeout(1500)
        await page.click("[data-testid^=shelf-book-]")
        await page.wait_for_timeout(2000)
        await scroll(page, 900, 2200)
        await scroll(page, 1800, 2000)
        await page.goto(BASE, wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.click("[data-testid=theme-toggle-btn]")
        await page.wait_for_timeout(2200)
        await scroll(page, 1200, 2200)
        await scroll(page, 0, 1200)
        await page.evaluate(OVERLAY_JS, ["Stay curious ♡", "MOONLITEARCHIVE.COM"])
        await page.wait_for_timeout(3500)
        await page.click("[data-testid=theme-toggle-btn]", force=True)
        await ctx.close()
        await browser.close()

asyncio.run(main())
