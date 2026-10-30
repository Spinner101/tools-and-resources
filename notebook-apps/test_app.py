"""Exhaustive browser test of a notebook app served by Shinylive.

    python test_app.py http://127.0.0.1:8008/apps/S16/ /tmp/shots/S16

Visits every tab, changes every control, solves every card, answers every check, downloads the reports.
Run apps one at a time (parallel runs slow Pyodide and cause false failures)."""
import asyncio, sys
from playwright.async_api import async_playwright
URL = sys.argv[1]; SHOT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/claude-0/full"
async def main():
    probs, stats = [], dict(tabs=0, tools=0, inputs=0, changed=0, cards=0, questions=0, figs=0)
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 1400, "height": 1000}, accept_downloads=True)
        cons = []; pg.on("console", lambda m: cons.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: cons.append(str(e)))
        await pg.goto(URL)
        ctx = None
        for _ in range(180):
            for f in pg.frames:
                try:
                    if await f.locator(".nav-pills .nav-link").count(): ctx = f; break
                except Exception: pass
            if ctx: break
            await pg.wait_for_timeout(1000)
        await pg.wait_for_timeout(4000)
        async def idle():
            await pg.wait_for_timeout(700)
            for _ in range(60):
                busy = await ctx.evaluate("document.documentElement.classList.contains('shiny-busy')")
                if not busy: break
                await pg.wait_for_timeout(250)
            await pg.wait_for_timeout(300)
        tabs = await ctx.locator(".nav-pills .nav-link").all_inner_texts()
        for t in tabs:
            stats["tabs"] += 1
            await ctx.locator(".nav-pills .nav-link", has_text=t).first.click(); await idle()
            act = ctx.locator(".tab-pane.active")
            stats["figs"] += await act.locator("img.nbfig").count()
            # tools
            for k in range(await act.locator(".nbtool").count()):
                tool = act.locator(".nbtool").nth(k); title = (await tool.locator("h4").inner_text())[:50]
                out = tool.locator(".shiny-html-output").first
                base = await out.inner_html()
                if await tool.locator(".nberr").count(): probs.append("ERROR at load: %s: %s" % (title, await tool.locator(".nberr").inner_text()))
                ins = tool.locator("input.js-range-slider, input[type=number], input[type=text], input[type=checkbox], select")
                n = await ins.count()
                if n: stats["tools"] += 1
                for j in range(n):
                    el = ins.nth(j); stats["inputs"] += 1
                    cls = await el.get_attribute("class") or ""; typ = await el.get_attribute("type") or ""
                    tag = await el.evaluate("e => e.tagName")
                    iid = await el.get_attribute("id")
                    try:
                        if "js-range-slider" in cls:
                            await ctx.evaluate("""id => { const s=$('#'+id).data('ionRangeSlider'); const o=s.options;
                                 const v = Math.min(o.max, Math.max(o.min, (o.from + (o.max-o.min)*0.37))); 
                                 const st=o.step||1; s.update({from: Math.round(v/st)*st}); $('#'+id).trigger('change'); }""", iid)
                        elif tag == "SELECT":
                            opts = await el.locator("option").all_inner_texts(); cur = await el.input_value()
                            alt = next((o for o in opts if o != cur), None)
                            if alt is None: continue
                            await ctx.evaluate("([id,v]) => { const s=document.getElementById(id); if (s.selectize) s.selectize.setValue(v); else { s.value=v; $(s).trigger('change'); } }", [iid, alt])
                        elif typ == "checkbox":
                            await el.click()
                        elif typ == "number":
                            v = await el.input_value(); nv = str(round(float(v or 0) * 1.25 + (1 if float(v or 0) == 0 else 0), 4))
                            await el.fill(nv); await el.press("Tab")
                        else:
                            v = await el.input_value(); await el.fill(v); await el.press("Tab"); continue
                    except Exception as e:
                        probs.append("could not drive input %s in %s: %s" % (iid, title, str(e)[:80])); continue
                    await idle()
                    new = await out.inner_html()
                    for _ in range(40):
                        if new != base: break
                        await pg.wait_for_timeout(500); new = await out.inner_html()
                    if new != base: stats["changed"] += 1
                    else: probs.append("output unchanged after %s (%s) in '%s'" % (iid, typ or tag, title))
                    if await tool.locator(".nberr").count():
                        probs.append("ERROR after %s in '%s': %s" % (iid, title, (await tool.locator(".nberr").inner_text())[:160]))
                    base = new
            # cards
            for k in range(await act.locator(".nbcard").count()):
                c = act.locator(".nbcard").nth(k); stats["cards"] += 1
                await c.locator("button").click(); await idle()
                txt = await c.inner_text()
                for _ in range(40):
                    if "Step-by-step" in txt: break
                    await pg.wait_for_timeout(500); txt = await c.inner_text()
                if "Step-by-step" not in txt: probs.append("card did not solve: %s" % (await c.locator("h4").inner_text())[:60])
            # questions
            for k in range(await act.locator(".nbq").count()):
                q = act.locator(".nbq").nth(k); stats["questions"] += 1
                await q.locator("input[type=radio]").nth(1).check(); await q.locator("button").click(); await idle()
                fb = ""
                for _ in range(40):
                    fb = (await q.locator(".fb").inner_text()) if await q.locator(".fb").count() else ""
                    if fb.strip(): break
                    await pg.wait_for_timeout(500)
                if not fb.strip(): probs.append("no feedback: %s" % (await q.locator("h4").inner_text()))
            # math left unrendered (visible $...$)
            txt = await act.inner_text()
            if txt.count("$") >= 2: probs.append("unrendered math ($) on tab '%s'" % t[:40])
            if await act.locator(".katex-error").count(): probs.append("KaTeX error on tab '%s': %s" % (t[:40], (await act.locator(".katex-error").first.inner_text())[:80]))
            await pg.screenshot(path="%s_%02d.png" % (SHOT, stats["tabs"]), full_page=True)
        if not await ctx.locator("#summary").count():
            print("STATS", stats); print("CONSOLE ERRORS", cons[:5]); print("PROBLEMS (%d)" % len(probs))
            for x in probs: print(" -", x)
            await b.close(); return
        await ctx.locator("#summary").click(); await idle()
        s = await ctx.locator("#summary_out").inner_text()
        if len(s.strip()) < 40 or "Error" in s: probs.append("summary failed")
        await ctx.fill("#rep_name", "Test"); 
        for bid in ("rep_docx", "rep_html"):
            async with pg.expect_download() as d: await ctx.locator("#" + bid).click()
            dl = await d.value; pth = await dl.path()
            import os
            if os.path.getsize(pth) < 5000: probs.append("tiny report %s" % bid)
        await b.close()
    print("STATS", stats); print("CONSOLE ERRORS", cons[:5]); print("PROBLEMS (%d)" % len(probs))
    for x in probs: print(" -", x)
asyncio.run(main())
