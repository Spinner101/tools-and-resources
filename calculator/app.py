"""SBJ scientific calculators (SBJ-15C, SBJ-35S, SBJ-30XS, SBJ-84+, SBJ-991X) as a Shiny for Python app.
Each follows the key layout of a common classroom calculator (see NAMES below).

Keys sit where they are on the physical calculator, with shifted legends printed where the device prints them.
Press the coloured shift key, then the key under the legend. Legends the engines do not simulate (programming,
graphing menus, cursor editing) say "not simulated" rather than give a wrong answer.

Run locally:  shiny run --launch-browser calculator/app.py      (or open the published page)
"""
import html, os, sys

from shiny import App, reactive, render, ui

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calc  # noqa: E402

MODELS = [m for m in ("HP-15C", "HP 35s", "TI-30XS MultiView", "TI-84 Plus CE", "Casio fx-991EX") if m in calc.CALC_LAYOUTS]
# SBJ names shown to users; the key is the layout each one follows (trademarks of their owners, used only to identify the layout)
NAMES = {"HP-15C": "SBJ-15C", "HP 35s": "SBJ-35S", "TI-30XS MultiView": "SBJ-30XS", "TI-84 Plus CE": "SBJ-84+",
         "Casio fx-991EX": "SBJ-991X"}
KIND = {"HP-15C": "RPN scientific", "HP 35s": "RPN / algebraic scientific", "TI-30XS MultiView": "multi-line scientific",
        "TI-84 Plus CE": "graphing-style scientific", "Casio fx-991EX": "natural-display scientific"}

CSS = """
:root{--bg:#eef1f5;--fg:#16202b;--ac:#0b4f6c}
body{background:var(--bg);color:var(--fg)}
.top{background:var(--ac);color:#fff;padding:12px max(16px,env(safe-area-inset-left));margin:0 -12px 14px}
.top h1{font-size:1.3rem;margin:0}.top div{font-size:.88rem;opacity:.85}
.calcwrap{display:flex;flex-wrap:wrap;gap:20px;align-items:flex-start}
.body{background:#2f3337;border-radius:14px;padding:14px;box-shadow:0 6px 18px rgba(0,0,0,.25);max-width:100%;overflow-x:auto}
.lcd{background:#c9d6b8;color:#111;font-family:ui-monospace,Menlo,monospace;padding:6px 10px;border-radius:6px;
     border:2px solid #555;margin-bottom:12px;min-width:280px}
.lcd .ann{font-size:10px;height:12px}.lcd .st{color:#4b5563;font-size:12px}
.lcd .main{font-size:24px;text-align:right;min-height:28px}.lcd .entry{font-size:15px;min-height:20px;word-break:break-all}
.lcd .msg{font-size:11px;color:#9a3412;min-height:13px}
.grid{display:grid;gap:3px 5px;margin-bottom:10px}
.k{display:flex;flex-direction:column;align-items:stretch}
.k .s1,.k .s2{font:9px/11px system-ui,sans-serif;height:11px;white-space:nowrap;overflow:hidden;text-align:center}
.k button{height:32px;border:0;border-radius:6px;font:600 12px system-ui,sans-serif;cursor:pointer;padding:0 2px;
          box-shadow:0 2px 0 rgba(0,0,0,.45)}
.k button:active{transform:translateY(1px);box-shadow:none}
.k button.unc{outline:2px dashed #f59e0b}
.log{font:11px ui-monospace,monospace;color:#cbd5e1;margin-top:4px;max-width:640px;word-break:break-all}
.help{max-width:420px;font-size:.92rem}
.brand{font:800 14px/1 system-ui,sans-serif;letter-spacing:.12em;color:#e5e7eb;margin:0 0 8px 2px}
.body.hc .brand{color:#111827}
.body.hc{background:#F3F4F6;border:3px solid #111827;box-shadow:0 4px 14px rgba(0,0,0,.25)}
.body.hc .k .s1,.body.hc .k .s2{font:700 11px/13px system-ui,sans-serif;height:13px}
.body.hc .k button{height:38px;font:800 15px system-ui,sans-serif;box-shadow:0 2px 0 rgba(0,0,0,.6)}
.body.hc .k button:focus-visible{outline:3px solid #F59E0B;outline-offset:1px}
.body.hc .k button.unc{outline:none;position:relative}
.body.hc .k button.unc::after{content:"";position:absolute;top:3px;right:3px;width:7px;height:7px;border-radius:50%;
  background:#F59E0B;border:1px solid #000}
.body.hc .lcd{background:#DDE8CC;border:3px solid #111827;color:#000}
.body.hc .lcd .main{font-size:28px;font-weight:700}.body.hc .lcd .st{color:#1F2937;font-size:13px}
.body.hc .log{color:#111827;font-size:12px}
"""

JS = """
<script>
document.addEventListener('click', e => {
  const b = e.target.closest('button[data-k]'); if (!b) return;
  Shiny.setInputValue('key', {i: +b.dataset.k, t: Date.now()}, {priority: 'event'});
});
document.addEventListener('keydown', e => {   // computer keyboard: digits, operators, Enter, Backspace
  if (e.target.matches('input,select,textarea')) return;
  Shiny.setInputValue('kbd', {k: e.key, t: Date.now()}, {priority: 'event'});
});
</script>
"""


def _lum(hexc):
    h = hexc.lstrip("#")
    if len(h) == 3:
        h = "".join(x * 2 for x in h)
    r, g, b = (int(h[j:j + 2], 16) / 255 for j in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hc_key(bg):
    """High-contrast key colours: dark keys -> black/white, light or grey keys -> white/black,
    coloured keys keep their hue with whichever of black/white text reads best (>= 7:1 where possible)."""
    h = bg.lstrip("#").upper()
    r, g, b = (int(h[j:j + 2], 16) for j in (0, 2, 4))
    grey = max(r, g, b) - min(r, g, b) < 24
    if grey:
        return ("#000000", "#FFFFFF", "#FFFFFF") if _lum(bg) < 0.18 else ("#FFFFFF", "#000000", "#000000")
    txt = "#000000" if contrast(bg, "#000000") >= contrast(bg, "#FFFFFF") else "#FFFFFF"
    tgt = "#FFFFFF" if txt == "#000000" else "#000000"          # push the key colour away from its text until >= 7:1
    for _ in range(20):
        if contrast(bg, txt) >= 7:
            break
        bg = "#%02X%02X%02X" % tuple(round(int(bg.lstrip("#")[j:j + 2], 16) + (int(tgt[1 + j:3 + j], 16) - int(bg.lstrip("#")[j:j + 2], 16)) * 0.08)
                                     for j in (0, 2, 4))
    return (bg, txt, "#000000")


HC_LEGEND = {"s1": "#704400", "s2": "#0B4C9A", "alpha": "#0D5A27"}   # >= 7.5:1 on the light faceplate


def key_cell(i, k, r, c, layout, hc=True):
    sk = layout.get("shift_keys", {})
    pick = lambda names, d: next((sk[n]["color"] for n in names if n in sk), d)
    s1c, s2c, ac = pick(("f", "left_shift", "2nd", "SHIFT"), "#d4a017"), pick(("g", "right_shift"), "#3b82c4"), pick(("alpha", "ALPHA"), "#16a34a")
    if hc:
        s1c, s2c, ac = HC_LEGEND["s1"], HC_LEGEND["s2"], HC_LEGEND["alpha"]
    kbg, ktx, kbd = k.get("key_color", "#2b2b2b"), k.get("text_color", "#fff"), "transparent"
    if hc:
        kbg, ktx, kbd = hc_key(kbg)
    top = ""
    if k.get("shift1"):
        top += '<span style="color:%s">%s</span>' % (s1c, html.escape(k["shift1"]))
    if k.get("alpha"):
        top += ' <span style="color:%s">%s</span>' % (ac, html.escape(k["alpha"]))
    bot = ('<span style="color:%s">%s</span>' % (s2c, html.escape(k["shift2"]))) if k.get("shift2") else ""
    tip = "; ".join("%s: %s" % (a, k[a]) for a in ("shift1", "shift2", "alpha") if k.get(a))
    if k.get("uncertain"):
        tip += ("; " if tip else "") + "position not yet confirmed against a physical unit"
    return ('<div class="k" style="grid-row:%d / span %d;grid-column:%d / span %d"><div class="s1">%s</div>'
            '<button data-k="%d" class="%s" title="%s" style="background:%s;color:%s;border:2px solid %s">%s</button><div class="s2">%s</div></div>'
            % (r + 1, k.get("rowspan", 1), c + 1, k.get("colspan", 1), top, i, "unc" if k.get("uncertain") else "",
               html.escape(tip, quote=True), kbg, ktx, kbd, html.escape(k.get("main", "")), bot))


def faceplate_html(model, hc=True):
    layout = calc.CALC_LAYOUTS[model]
    idx = {id(k): i for i, k in enumerate(layout["keys"])}
    out = []
    for R, Cn, items in calc.blocks(model, layout):
        cells = "".join(key_cell(idx[id(k)], k, r, c, layout, hc) for k, r, c in items)
        out.append('<div class="grid" style="grid-template-columns:repeat(%d,%dpx)">%s</div>' % (Cn, 64 if hc else 56, cells))
    return "".join(out)


app_ui = ui.page_fluid(
    ui.head_content(ui.tags.title("SBJ calculators"), ui.tags.style(CSS), ui.HTML(JS)),
    ui.div(ui.h1("SBJ scientific calculators"), ui.div(" · ".join(NAMES[m] for m in MODELS)), class_="top"),
    ui.div(
        ui.div(ui.input_select("model", "Calculator", {m: "%s  (%s)" % (NAMES[m], KIND[m]) for m in MODELS}, selected=MODELS[0]),
               ui.output_ui("layoutnote"),
               ui.input_checkbox("hc", "High-contrast keys (easier to read)", value=True),
               ui.input_action_button("reset", "Reset this calculator", class_="btn-sm btn-outline-secondary"),
               ui.div(ui.HTML(
                   "<p><b>How to use.</b> Click the keys, or type digits, + − × ÷ ( ), Enter and Backspace on your keyboard. "
                   "For a shifted function press the coloured shift key (gold/yellow f, 2nd or SHIFT; blue g), then the key "
                   "under that legend. The display shows the keys you pressed.</p>"
                   "<p><b>RPN (SBJ-15C, SBJ-35S):</b> enter the first number, press ENTER, enter the second, then the operation. "
                   "The stack shows T, Z and Y above the X display.</p>"
                   "<p><b>RPN models:</b> SBJ-15C and SBJ-35S. <b>Algebraic models:</b> SBJ-30XS, SBJ-84+ and SBJ-991X.</p>"
                   "<p>Functions the simulator does not cover (programming, graphing, cursor editing) say <i>not simulated</i> "
                   "instead of giving a wrong answer. A small orange dot (or, in device colours, a dashed orange outline) "
                   "marks a key whose position is not yet confirmed against a physical calculator.</p>"), class_="help")),
        ui.output_ui("bodywrap"),
        class_="calcwrap"),
    title="Scientific calculators")

KBD = {"Enter": None, "Backspace": "BSP", "+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "(": "LP", ")": "RP",
       ".": ".", "^": "YX", "=": "EQ", "Escape": None}


def server(input, output, session):
    plates = {}
    tick = reactive.value(0)

    def fp():
        m = input.model()
        if m not in plates:
            plates[m] = calc.Faceplate(m, calc.CALC_LAYOUTS[m])
        return plates[m]

    @reactive.effect
    @reactive.event(input.key)
    def _press():
        f = fp()
        i = int(input.key()["i"])
        f.press(f.keys[i])
        tick.set(tick() + 1)

    @reactive.effect
    @reactive.event(input.kbd)
    def _type():
        f, k = fp(), input.kbd()["k"]
        if k.isdigit():
            f.engine.press(k)
        elif k == "Enter":
            f.engine.press("ENTER" if f.rpn else "EQ")
        elif k == "Escape":
            f.engine.press("CLX" if f.rpn else "CLEAR")
        elif KBD.get(k):
            f.engine.press(KBD[k])
        else:
            return
        f.log.append(k)
        tick.set(tick() + 1)

    @reactive.effect
    @reactive.event(input.reset)
    def _reset():
        plates.pop(input.model(), None)
        tick.set(tick() + 1)

    @render.ui
    def plate():
        hc = input.hc()
        return ui.HTML('<div class="%s">%s</div>' % ("hcplate" if hc else "", faceplate_html(input.model(), hc)))

    @render.ui
    def screen():
        tick()
        f = fp()
        s = f.screen()
        if f.rpn:
            st = "".join('<div class="st">%s: %s</div>' % (n, calc.fmt_number(v, "ALL", 10)) for n, v in s["stack"])
            body = '%s<div class="main">%s</div>' % (st, html.escape(s["main"]))
        else:
            body = '<div class="entry">%s</div><div class="main">%s</div>' % (html.escape(s["entry"] or "") or "&nbsp;",
                                                                            html.escape(s["main"] or "") or "&nbsp;")
        return ui.HTML('<div class="lcd"><div class="ann">%s</div>%s</div>' % (html.escape(s["ann"]), body))

    @render.ui
    def layoutnote():
        m = input.model()
        return ui.p(ui.HTML("<small><b>%s</b> uses the key layout of the %s, so the keystrokes are the same as on "
                            "that calculator.</small>" % (NAMES[m], m)), style="margin:-6px 0 8px")

    @render.ui
    def bodywrap():
        return ui.div(ui.div(NAMES[input.model()], class_="brand"), ui.output_ui("screen"), ui.output_ui("plate"),
                      ui.output_ui("keylog"), class_="body hc" if input.hc() else "body")

    @render.ui
    def keylog():
        tick()
        return ui.HTML('<div class="log">Keys: %s</div>' % html.escape(" ".join(str(x) for x in fp().log[-30:])))


app = App(app_ui, server)
