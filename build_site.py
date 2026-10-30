"""Build the in-browser (Shinylive) site for this repository into docs/ (GitHub Actions runs this on every push).

    pip install shiny shinylive
    python build_site.py
"""
import html, os, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "docs")
TOOLS = [  # (folder, title, one-line description)
    ("calculator", "SBJ scientific calculators",
     "SBJ-15C, SBJ-35S (RPN), SBJ-30XS, SBJ-84+ and SBJ-991X (algebraic), with high-contrast keys laid out as on common classroom calculators."),
]


def main():
    os.makedirs(DOCS, exist_ok=True)
    for folder, _, _ in TOOLS:
        dest = os.path.join(DOCS, folder)
        shutil.rmtree(dest, ignore_errors=True)
        subprocess.run([shutil.which("shinylive") or "shinylive", "export", os.path.join(HERE, folder), DOCS,
                        "--subdir", folder], check=True)
    open(os.path.join(DOCS, ".nojekyll"), "w").close()
    rows = "".join('<li><a href="%s/">%s</a><br><span>%s</span></li>' % (f, html.escape(t), html.escape(d)) for f, t, d in TOOLS)
    open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8").write(INDEX.replace("@@ROWS@@", rows))
    print("Site written to", DOCS)


INDEX = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tools & Resources</title>
<style>:root{--bg:#f6f8fb;--fg:#16202b;--mut:#4b5563;--ac:#0b4f6c}
@media (prefers-color-scheme: dark){:root{--bg:#11161c;--fg:#e6edf3;--mut:#9aa7b4;--ac:#5fb3d6}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif}
header{background:#0b4f6c;color:#fff;padding:22px max(16px,env(safe-area-inset-left))}h1{margin:0;font-size:1.5rem}
main{max-width:720px;margin:0 auto;padding:20px max(16px,env(safe-area-inset-left))}ul{padding-left:1.1em}
li{margin:.8em 0;font-size:1.1rem}li span{font-size:.92rem;color:var(--mut)}a{color:var(--ac)}</style></head>
<body><header><h1>Tools &amp; Resources</h1><div>Sidney Bolden, Jr., Ph.D.</div></header>
<main><p>Interactive tools that run entirely in your browser: nothing to install and nothing sent anywhere. The first load
takes 10–30 seconds.</p><ul>@@ROWS@@</ul></main></body></html>"""

if __name__ == "__main__":
    main()
