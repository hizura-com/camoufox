"""Standalone page-read bench for any OS (made for Linux runners): only the public `camoufox`
package, no Hizura code. Reads every URL in urls.txt, 8 at a time, each in its own context, and
prints one line per page. Browser prefs come from BLAZAR_BROWSER_PREFS (a JSON object), the
same variable the Blood service reads, so both benches test the same settings.

  python3 linux_read.py urls.txt
"""
import asyncio, json, os, sys, time
from camoufox.async_api import AsyncCamoufox
from camoufox import DefaultAddons

async def read(browser, url, sem):
    async with sem:
        t0 = time.time()
        ctx = await browser.new_context()
        try:
            page = await ctx.new_page()
            r = await page.goto(url, wait_until="load", timeout=45000)
            text = await page.evaluate("document.body ? document.body.innerText.length : 0")
            return f"== {url} status={r.status if r else 0} access=ok text={text} load={int((time.time()-t0)*1000)}ms"
        except Exception as e:
            return f"!! {url} {type(e).__name__}: {str(e)[:120]}"
        finally:
            await ctx.close()

async def main():
    urls = open(sys.argv[1]).read().split()
    prefs = json.loads(os.environ.get("BLAZAR_BROWSER_PREFS") or "{}")
    kw = {"headless": True, "firefox_user_prefs": prefs, "geoip": False}
    if os.environ.get("BLAZAR_BROWSER_UBLOCK", "0") == "0": kw["exclude_addons"] = [DefaultAddons.UBO]  # as the services run
    if os.environ.get("CAMOUFOX_EXECUTABLE"): kw["executable_path"] = os.environ["CAMOUFOX_EXECUTABLE"]
    async with AsyncCamoufox(**kw) as browser:
        sem = asyncio.Semaphore(8)
        for line in await asyncio.gather(*(read(browser, u, sem) for u in urls)): print(line, flush=True)

asyncio.run(main())
