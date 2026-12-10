"""Draw the animated walk-forward + sealed-holdout diagram for the README.

    python -m scripts.walk_forward_svg      # writes docs/img/walk_forward.svg

Dates come from configs/config.yaml (holdout start/end, number and length of folds), so the
picture always matches src/pricewise/splits.py. Pure SVG + CSS: no external service. Viewers who
ask for reduced motion see the finished, static diagram.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img" / "walk_forward.svg"

START = pd.Timestamp("2006-01-01")            # first month in the WFP file
W, H = 900, 372
X0, X1 = 150, 872                             # timeline area
ROW0, ROW_H, BAR_H = 92, 34, 18
CYCLE = 15.0                                  # seconds per loop
STEP = 1.5                                    # seconds between rows
TRAIN, TEST, HOLD, INK, MUTED = "#1f4e79", "#d4a72c", "#6a1b9a", "#24292f", "#57606a"


def months(ts: pd.Timestamp) -> int:
    return (ts.year - START.year) * 12 + ts.month - START.month


def splits() -> tuple[list[tuple[pd.Timestamp, pd.Timestamp]], pd.Timestamp, pd.Timestamp]:
    c = yaml.safe_load((ROOT / "configs" / "config.yaml").read_text())["splits"]
    h0, h1 = pd.Timestamp(c["holdout_start"]), pd.Timestamp(c["holdout_end"])
    n, k = c["n_folds"], c["fold_months"]
    folds = []
    for i in range(n):
        s = h0 - pd.DateOffset(months=k * (n - i))
        folds.append((s, s + pd.DateOffset(months=k - 1)))
    return folds, h0, h1


def keyframes(name: str, t_on: float, prop: str, off: str, on: str) -> str:
    """Hidden until t_on, shown until near the end of the cycle, then reset (synchronised loop)."""
    a = 100 * t_on / CYCLE
    b = 100 * (t_on + 0.7) / CYCLE
    return (f"@keyframes {name}{{0%,{a:.2f}%{{{prop}:{off}}}{b:.2f}%,92%{{{prop}:{on}}}"
            f"97%,100%{{{prop}:{off}}}}}")


def build() -> str:
    folds, h0, h1 = splits()
    end = months(h1) + 1
    x = lambda ts: X0 + (X1 - X0) * months(ts) / end
    css, body = [], []

    rows = [(f"Fold {i + 1}", s, e, TEST) for i, (s, e) in enumerate(folds)]
    rows.append(("Holdout", h0, h1, HOLD))
    for i, (label, s, e, colour) in enumerate(rows):
        y = ROW0 + i * ROW_H
        t = 0.6 + i * STEP
        grow, show = f"g{i}", f"s{i}"
        css.append(keyframes(grow, t, "transform", "scaleX(0)", "scaleX(1)"))
        css.append(keyframes(show, t + 0.6, "opacity", "0", "1"))
        css.append(f".{grow}{{animation:{grow} {CYCLE}s ease-out infinite}}"
                   f".{show}{{animation:{show} {CYCLE}s ease-out infinite}}")
        xs, xe = x(s), x(e + pd.DateOffset(months=1))
        bold = "700" if label == "Holdout" else "600"
        body.append(
            f'<text x="20" y="{y + 9}" class="lbl" font-weight="{bold}">{label}</text>'
            f'<text x="20" y="{y + 23}" class="sub">{s:%b %Y} – {e:%b %Y}</text>'
            f'<rect class="bar {grow}" x="{X0}" y="{y}" width="{xs - X0 - 2:.1f}" '
            f'height="{BAR_H}" rx="3" fill="{TRAIN}" opacity="0.85"/>'
            f'<rect class="{show}" x="{xs:.1f}" y="{y}" width="{xe - xs:.1f}" height="{BAR_H}" '
            f'rx="3" fill="{colour}"/>')
        if label == "Holdout":
            cx = xs + (xe - xs) / 2
            css.append(keyframes("pulse", t + 0.9, "opacity", "0", "1"))
            css.append(f".pulse{{animation:pulse {CYCLE}s ease-out infinite}}")
            body.append(
                f'<g class="pulse"><rect x="{xs - 4:.1f}" y="{y - 4}" width="{xe - xs + 8:.1f}" '
                f'height="{BAR_H + 8}" rx="6" fill="none" stroke="{HOLD}" stroke-width="2"/>'
                f'<text x="{cx:.1f}" y="{y - 9}" text-anchor="middle" class="tag">scored once</text>'
                f'</g>')

    axis_y = ROW0 + len(rows) * ROW_H + 6
    ticks = "".join(
        f'<line x1="{x(pd.Timestamp(f"{yr}-01-01")):.1f}" x2="{x(pd.Timestamp(f"{yr}-01-01")):.1f}" '
        f'y1="{axis_y}" y2="{axis_y + 5}" stroke="{MUTED}"/>'
        f'<text x="{x(pd.Timestamp(f"{yr}-01-01")):.1f}" y="{axis_y + 18}" text-anchor="middle" '
        f'class="sub">{yr}</text>'
        for yr in range(START.year, h1.year + 1, 2))

    legend = "".join(
        f'<rect x="{lx}" y="56" width="14" height="14" rx="3" fill="{c}"/>'
        f'<text x="{lx + 20}" y="67" class="sub">{t}</text>'
        for lx, c, t in [(X0, TRAIN, "train: every month before the test year"),
                         (X0 + 290, TEST, "test: the next 12 months"),
                         (X0 + 470, HOLD, "holdout: sealed until models were frozen")])

    caption = ("Train on the past, test on the next year, move forward. No shuffling, no peeking at "
               "the future. The final 12 months were scored once (D-20).")

    style = (
        "<style>"
        f".lbl{{font:13px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:{INK}}}"
        f".sub{{font:11px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:{MUTED}}}"
        f".ttl{{font:700 16px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:{INK}}}"
        f".tag{{font:700 11px -apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:{HOLD}}}"
        ".bar{transform-box:fill-box;transform-origin:left center}"
        + "".join(css)
        + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        "</style>")

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        'role="img" aria-label="Walk-forward validation: five yearly test folds, then a sealed '
        'holdout scored once">'
        f"{style}"
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="10" fill="#ffffff" '
        'stroke="#d0d7de"/>'
        '<text x="20" y="34" class="ttl">How we test: walk-forward folds, then one sealed final '
        "exam</text>"
        f"{legend}{''.join(body)}"
        f'<line x1="{X0}" x2="{X1}" y1="{axis_y}" y2="{axis_y}" stroke="{MUTED}"/>{ticks}'
        f'<text x="20" y="{H - 18}" class="sub">{caption}</text>'
        "</svg>\n")


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
