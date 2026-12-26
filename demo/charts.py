#!/usr/bin/env python3
"""Render the comparison tables in README.md as light and dark SVG bar charts."""

from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = ("Serif", "Sans")
RENDERERS = ("HarfBuzz", "Skrifa", "FreeType")


def comparisons(markdown):
    """Keep the order of renderers consistent even if a table is sorted by time."""
    browser = {}
    outlines = {font: {} for font in FONTS}
    for line in markdown.splitlines():
        if not line.startswith("|"):
            continue
        row = [c.strip() for c in line.replace("**", "").strip("|").split("|")]
        if row[0] in ("WOFF2 download", "Load + first draw", "First draw alone"):
            browser[row[0]] = [
                (font, *cell.rsplit(" ", 1)[0].split(" → "))
                for font, cell in zip(FONTS, row[1::2], strict=True)
            ]
        elif row[0] in FONTS and row[1] in RENDERERS:
            outlines[row[0]][row[1]] = (row[4].split()[0], row[2].split()[0])
    yield "browser", "First page in Chromium", [
        ("WOFF2 download · MiB", browser["WOFF2 download"]),
        ("Load + first draw · ms", browser["Load + first draw"]),
        ("First draw alone · ms", browser["First draw alone"]),
    ]
    yield "outlines", "CPU time for 1,000 Han outlines", [
        (f"{font} · ms", [(name, *outlines[font][name]) for name in RENDERERS])
        for font in FONTS
    ]


def chart(title, panels, dark, *, shared_scale):
    ink, muted, rule, plain, shared = (
        ("#e6edf3", "#a9b9c5", "#35414b", "#8193a6", "#49cdb4")
        if dark
        else ("#172936", "#495e6b", "#d8e0e5", "#93a5b6", "#087969")
    )
    width, height = 880, 290
    baseline, plot_height = 250, 147
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" fill="{ink}" '
        'font-family="system-ui, sans-serif">',
        f"<title>{escape(title)}</title>",
    ]
    details = []

    def text(x, y, label, size=15, color=ink, anchor="middle", weight=500):
        svg.append(
            f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" fill="{color}" '
            f'font-size="{size}" font-weight="{weight}">{escape(label)}</text>'
        )

    def square(x, y, color):
        svg.append(
            f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{color}"/>'
        )

    text(8, 24, title, 18, anchor="start", weight=650)
    text(466, 24, "Shorter is better", color=muted, anchor="start")
    for x, label, color in [(650, "Unshared", plain), (778, "VARC", shared)]:
        square(x, 11, color)
        text(x + 21, 24, label, anchor="start")

    gap = 28
    panel_width = (width - 16 - gap * (len(panels) - 1)) / len(panels)
    for i, (heading, rows) in enumerate(panels):
        left = 8 + i * (panel_width + gap)
        text(left + panel_width / 2, 68, heading, 16, weight=650)
        for j in range(4):
            y = baseline - j * plot_height / 3
            svg.append(f'<path d="M{left:g} {y:g}h{panel_width:g}" stroke="{rule}"/>')
        scale = panels if shared_scale else [(heading, rows)]
        peak = max(float(v) for _, group in scale for _, a, b in group for v in (a, b))
        for j, (label, a, b) in enumerate(rows):
            center = left + (j + 0.5) * panel_width / len(rows)
            text(center, baseline + 25, label, color=muted)
            details.append(f"{heading}, {label}, unshared {a}, VARC {b}.")
            for offset, value, color in [(-25, a, plain), (25, b, shared)]:
                x = center + offset
                y = baseline - plot_height * float(value) / peak
                text(x, y - 7, value, 14, weight=600)
                svg.append(
                    f'<path d="M{x-22:g} {baseline}V{y+3:.2f}q0 -3 3 -3h38q3 0 3 3'
                    f'V{baseline}Z" fill="{color}"/>'
                )

    svg.insert(2, f'<desc>{escape(" ".join(details))}</desc>')
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    for name, title, panels in comparisons((ROOT / "README.md").read_text()):
        for dark in (False, True):
            suffix = "-dark" if dark else ""
            path = ROOT / "proofs" / f"{name}{suffix}.svg"
            path.write_text(chart(title, panels, dark, shared_scale=name == "outlines"))
