"""Redraw the generated GitHub widgets in the style of the README.

The two workflows fetch the numbers and write plain widgets:
    stats/raw/github-stats.svg, stats/raw/top-languages.svg
    profile-3d-contrib/profile-night-rainbow.svg
This script reads them and writes the versions the README shows:
    stats/github-stats.svg, stats/top-languages.svg, stats/contributions.svg

Standard library only. Run from anywhere: python3 scripts/style_stats.py
"""
import base64
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "stats" / "raw"
CALENDAR = ROOT / "profile-3d-contrib" / "profile-night-rainbow.svg"
OUT = ROOT / "stats"

BG, BONE, TEXT, MUTED = "#0d1117", "#ece7dd", "#b3b8bf", "#808893"
EMBER, LINE = "#d39a62", "#262c35"

# One colour per language, shared by the donut and the language bar.
LANGUAGES = {
    "TypeScript": "#ece7dd", "Luau": "#d39a62", "JavaScript": "#a4483a",
    "CSS": "#6f8199", "HTML": "#8d6a48", "Java": "#e9c46a",
    "Python": "#4f6d6a", "Lua": "#b98a6a", "other": "#3a424e",
}
SPARE = ["#9aa7b5", "#7a4f5a", "#5d6b4f", "#c7b08a", "#56607a"]

# Calendar tiles by activity level, as (top, left, right): cold stone to ember.
TILES = [
    ("#232a34", "#1a2028", "#141920"),
    ("#5a3d2a", "#452e20", "#352318"),
    ("#8a5a35", "#6b4528", "#53351f"),
    ("#c08147", "#966336", "#744c29"),
    ("#f2bd78", "#c98f50", "#9c6c3a"),
]


def colour(name):
    if name in LANGUAGES:
        return LANGUAGES[name]
    return SPARE[sum(map(ord, name)) % len(SPARE)]


def font(family, file):
    data = base64.b64encode((ROOT / "assets" / "fonts" / file).read_bytes()).decode()
    return (f"@font-face{{font-family:'{family}';"
            f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")


FONTS = font("Fell", "fell.woff2") + font("Hanken", "hanken.woff2")
BASE = FONTS + f"""
text{{font-family:Hanken,'Segoe UI',Helvetica,Arial,sans-serif;fill:{TEXT}}}
.h{{font-family:Fell,Georgia,serif;fill:{BONE}}}
.k{{fill:{EMBER}}}.m{{fill:{MUTED}}}
"""


def esc(value):
    return html.escape(str(value), quote=True)


def need(match, what):
    if not match:
        sys.exit(f"style_stats: could not read {what}; the generated widget has changed")
    return match


def card(title, body, extra=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="700" '
            f'viewBox="0 0 540 350" role="img" aria-label="{esc(title)}">'
            f"<style>{BASE}{extra}</style>"
            f'<rect width="540" height="350" fill="{BG}"/>{body}</svg>\n')


def stats_card():
    src = (RAW / "github-stats.svg").read_text(encoding="utf-8")
    desc = need(re.search(r'<desc id="descId">(.*?)</desc>', src, re.S), "the totals")[1]
    rank = need(re.search(r"Rank:\s*([^<\s]+)", src), "the rank")[1]
    full = need(re.search(r"from\s*{\s*stroke-dashoffset:\s*([\d.]+)", src), "the ring")
    rest = need(re.search(r"to\s*{\s*stroke-dashoffset:\s*([\d.]+)", src), "the ring")
    share = 1 - float(rest[1]) / float(full[1])

    def total(label):
        return need(re.search(label + r"[^:]*:\s*([\d.,]+[kKmM]?)", desc), label)[1].rstrip(",.")

    rows = [("Stars earned", total("Total Stars")),
            ("Commits, past year", total("Total Commits")),
            ("Pull requests", total("Total PRs")),
            ("Issues", total("Total Issues")),
            ("Contributed to", total("Contributed to"))]
    body = ('<text class="k" x="54" y="34" font-size="22">All repositories</text>'
            '<text class="h" x="54" y="80" font-size="41">GitHub stats</text>')
    y = 128
    for label, value in rows:
        body += (f'<text x="54" y="{y}" font-size="22">{label}</text>'
                 f'<text class="n" x="336" y="{y}" font-size="23" text-anchor="end">{esc(value)}</text>')
        y += 42
    r, length = 54, 2 * 3.14159265 * 54
    body += (f'<g transform="translate(446 208)">'
             f'<circle r="{r}" fill="none" stroke="{LINE}" stroke-width="5"/>'
             f'<circle class="ring" r="{r}" fill="none" stroke="{EMBER}" stroke-width="5" '
             f'stroke-linecap="round" transform="rotate(-90)" '
             f'stroke-dasharray="{length * share:.1f} {length:.1f}"/>'
             f'<text class="h" y="17" font-size="50" text-anchor="middle">{esc(rank)}</text>'
             f'<text class="m" y="88" font-size="18" text-anchor="middle">Rank</text></g>')
    extra = (f".n{{fill:{BONE}}}"
             f"@keyframes draw{{from{{stroke-dasharray:0 {length:.1f}}}}}"
             ".ring{animation:draw 1.2s ease-out}"
             "@media(prefers-reduced-motion:reduce){.ring{animation:none}}")
    return card("GitHub stats", body, extra)


def languages_card():
    src = (RAW / "top-languages.svg").read_text(encoding="utf-8")
    found = re.findall(r"""data-testid="lang-name"[^>]*>\s*(.+?)\s+([\d.]+)%""", src, re.S)
    need(found, "the languages")
    langs = [(html.unescape(n), float(p)) for n, p in found][:8]
    body = ('<text class="k" x="27" y="34" font-size="22">By code size</text>'
            '<text class="h" x="27" y="80" font-size="41">Languages</text>'
            '<clipPath id="bar"><rect x="27" y="108" width="459" height="10" rx="5"/></clipPath>'
            f'<g clip-path="url(#bar)"><rect x="27" y="108" width="459" height="10" fill="{LINE}"/>')
    x, whole = 27.0, sum(p for _, p in langs) or 1
    for name, share in langs:
        w = 459 * share / whole
        body += f'<rect x="{x:.2f}" y="108" width="{w:.2f}" height="10" fill="{colour(name)}"/>'
        x += w
    body += "</g>"
    for i, (name, share) in enumerate(langs):
        left, y = (27, 270)[i // 4], 170 + (i % 4) * 42
        body += (f'<circle cx="{left + 6}" cy="{y - 7}" r="6" fill="{colour(name)}"/>'
                 f'<text x="{left + 24}" y="{y}" font-size="21">{esc(name)}</text>'
                 f'<text class="m" x="{left + 216}" y="{y}" font-size="19" text-anchor="end">{share:.{1 if share >= 0.1 else 2}f}%</text>')
    return card("Most used languages by code size", body)


def calendar():
    src = CALENDAR.read_text(encoding="utf-8")
    need(re.search(r"rb-l\d-top", src), "the calendar")
    css = BASE + (f".fill-fg{{fill:{TEXT}}}.stroke-fg{{stroke:{TEXT}}}"
                  f".fill-bg{{fill:{BG}}}.stroke-bg{{stroke:{BG}}}"
                  f".fill-strong{{fill:{EMBER}}}"
                  f".fill-weak{{fill:{MUTED}}}.stroke-weak{{stroke:#3a424e}}"
                  f".radar{{stroke-width:3px;stroke:{EMBER};fill:{EMBER};fill-opacity:.28}}")
    for level, faces in enumerate(TILES):
        for face, fill in zip(("top", "left", "right"), faces):
            css += f".rb-l{level}-{face}{{fill:{fill}}}"
    # The busiest days glow like the brazier in the header.
    css += ("@keyframes glow{50%{fill:#ffdca6}}"
            ".rb-l4-top{animation:glow 5s ease-in-out infinite}"
            "@media(prefers-reduced-motion:reduce){.rb-l4-top{animation:none}}")
    out = re.sub(r"<style>.*?</style>", lambda _: f"<style>{css}</style>", src, count=1, flags=re.S)

    # Line the drawing up with the 5% margins of the rest of the README.
    out = re.sub(r'(<rect x="0" y="0" width="1280"[^>]*class="fill-bg"></rect>)(.*)</svg>',
                 lambda m: m[1] + '<g transform="translate(44.8 0) scale(.96)">' + m[2] + "</g></svg>",
                 out, count=1, flags=re.S)
    out = out.replace('x="1260" y="20"', 'x="1220" y="20"')

    # Language colours: legend and donut list the same names in the same order.
    names = re.findall(r"<title>([^<]+?) \d+</title>", out)
    legend = iter(names)
    out = re.sub(r'(height="21\.6+\d*" fill=")#[0-9a-fA-F]{6}',
                 lambda m: m[1] + colour(html.unescape(next(legend, "other"))), out)
    out = re.sub(r'(style="fill: )#[0-9a-fA-F]{6}(;"[^>]*><title>)([^<]+?)( \d+</title>)',
                 lambda m: m[1] + colour(html.unescape(m[3])) + m[2] + m[3] + m[4], out)
    return out


def main():
    results = {"github-stats.svg": stats_card(), "top-languages.svg": languages_card(),
               "contributions.svg": calendar()}
    for name, svg in results.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"stats/{name}: {len(svg) // 1024} KB")


if __name__ == "__main__":
    main()
