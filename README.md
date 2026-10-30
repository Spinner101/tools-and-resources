# Tools & Resources

Interactive teaching tools by Sidney Bolden, Jr., Ph.D. They run entirely in the browser (Shiny for Python via
Shinylive): nothing to install, nothing sent anywhere.

**Site:** https://spinner101.github.io/tools-and-resources/

| Tool | Link | What it is |
|---|---|---|
| SBJ scientific calculators | https://spinner101.github.io/tools-and-resources/calculator/ | SBJ-15C and SBJ-35S (RPN), SBJ-30XS, SBJ-84+ and SBJ-991X (algebraic). High-contrast keys (≥ 7:1, switchable to device colours); keys, shifted legends and keystrokes follow the layouts of common classroom calculators. Type on the keyboard or click the keys. |

## SBJ calculators
| Name | Key layout of | Entry |
|---|---|---|
| SBJ-15C | HP-15C | RPN |
| SBJ-35S | HP 35s | RPN / algebraic |
| SBJ-30XS | TI-30XS MultiView | algebraic, multi-line |
| SBJ-84+ | TI-84 Plus CE | algebraic |
| SBJ-991X | Casio fx-991EX | algebraic |

Model names identify the key layouts only; they are trademarks of their owners, and this project is not affiliated with
them. Functions the simulator does not cover (programming, graphing, cursor editing) say *not simulated* instead of
giving a wrong answer. Run locally: `pip install shiny`, then `shiny run --launch-browser calculator/app.py`.

## notebook-apps/ (kit for course notebooks)
The engine that turns a course Colab notebook into a Shiny app: one tab per notebook Part with its live tools, figures,
calculation cards, concept checks and lab-report download. Copy `nbapp/`, `build_site.py` and `apps_workflow.yml` into a
course repo (see the header of `build_site.py`). `test_app.py` drives every control, card and question in a headless
browser (`pip install playwright`).

## Publishing
GitHub Actions (`.github/workflows/pages.yml`) builds the site on every push. One-time setup: **Settings → Pages →
Build and deployment → Source: GitHub Actions**.
