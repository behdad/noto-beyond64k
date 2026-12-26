#!/usr/bin/env python3
"""Render the timing tables in README.md as light and dark SVG bar charts."""

from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = ("Sans", "Serif")
BROWSER = ("Font load", "Canvas draw", "Load + draw")
RENDERERS = ("HarfBuzz", "Skrifa", "FreeType")


def timings(markdown):
    """Look up columns by family so the legend stays correct if columns move."""
    result = {}
    columns = {}
    for line in markdown.splitlines():
        if not line.startswith("|"):
            continue
        row = [c.strip() for c in line.replace("**", "").strip("|").split("|")]
        if row[0] in ("Metric", "Renderer"):
            columns = {font: row.index(f"{font} total ↓") for font in FONTS}
        elif row[0] in BROWSER + RENDERERS:
            result[row[0]] = [row[columns[font]].split()[0] for font in FONTS]
    return result


def chart(title, labels, data, dark, unit):
    ink, muted, rule, sans, serif = (
        ("#e6edf3", "#a9b9c5", "#35414b", "#49cdb4", "#8cb5fc")
        if dark
        else ("#172936", "#495e6b", "#d8e0e5", "#087969", "#466bb1")
    )
    width, height = 880, 250
    baseline, plot_height = 209, 139
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" fill="{ink}" '
        'font-family="system-ui, sans-serif">',
        f"<title>{escape(title)}</title>",
    ]
    details = []

    def text(x, y, label, size=16, color=ink, anchor="middle", weight=500):
        svg.append(
            f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" fill="{color}" '
            f'font-size="{size}" font-weight="{weight}">{escape(label)}</text>'
        )

    text(8, 24, title, 18, anchor="start", weight=650)
    text(500, 24, "Shorter is better", color=muted, anchor="start")
    colors = (sans, serif)
    for x, font, color in zip((688, 790), FONTS, colors, strict=True):
        svg.append(
            f'<rect x="{x}" y="11" width="14" height="14" rx="3" fill="{color}"/>'
        )
        text(x + 21, 24, font, anchor="start")

    for j in range(4):
        y = baseline - j * plot_height / 3
        svg.append(f'<path d="M8 {y:g}h{width - 16}" stroke="{rule}"/>')
    peak = max(float(v) for label in labels for v in data[label])
    for i, label in enumerate(labels):
        center = 8 + (i + 0.5) * (width - 16) / len(labels)
        text(center, baseline + 28, label, weight=600)
        for offset, font, value, color in zip(
            (-33, 33), FONTS, data[label], colors, strict=True
        ):
            x = center + offset
            bar = plot_height * float(value) / peak
            y = baseline - bar
            text(x, y - 8, value, weight=600)
            svg.append(
                f'<rect x="{x-30:g}" y="{y:.2f}" width="60" height="{bar:.2f}" fill="{color}"/>'
            )
            details.append(f"{label}, {font} {value} {unit}.")

    svg.insert(2, f'<desc>{escape(" ".join(details))}</desc>')
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    data = timings((ROOT / "README.md").read_text())
    for name, title, labels, unit in [
        ("browser", "Chromium · all mapped characters · seconds", BROWSER, "s"),
        ("outlines", "Outlines · all mapped characters · CPU ms", RENDERERS, "ms"),
    ]:
        for dark in (False, True):
            suffix = "-dark" if dark else ""
            path = ROOT / "proofs" / f"{name}{suffix}.svg"
            path.write_text(chart(title, labels, data, dark, unit))
