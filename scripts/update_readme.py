"""Rebuild the README's status sections from live GitHub issues and pull requests.

    python -m scripts.update_readme            # rewrite README.md in place
    python -m scripts.update_readme --check    # exit 1 if README.md is out of date

Only text between the HTML comment markers is replaced:
    <!-- status:badge -->     issues-closed badge in the header
    <!-- status:progress -->  progress per capstone workstream
    <!-- status:people -->    "What's left, by person" issue cards (from docs/issue_cards.yaml)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
CARDS = ROOT / "docs" / "issue_cards.yaml"
REPO = "ASU-MICS-2028/mle-group-2-capstone"
URL = f"https://github.com/{REPO}"

STATUS = {
    "review": ("in_review", "1f4e79", "a pull request for it is open"),
    "merged": ("merged,_verify_%26_close", "2e7d32", "work is on main; owner verifies and closes"),
    "partly": ("partly_done", "d4a72c", "evidence exists, owner must finish"),
    "todo": ("to_do", "9aa0a6", "not started"),
    "urgent": ("start_now", "b03a2e", "priority blocker"),
}

PARTS = [
    ("part-data", "Data & Quality (D-6, D-7)"),
    ("part-features", "Features, Splits & Diagnostics"),
    ("part-models", "Models, Calibration & Uncertainty"),
    ("part-fairness", "Fairness & Subgroup Audit"),
    ("part-app", "App & Figures"),
    ("part-docs", "Model Card, Holdout & Report"),
]

LINK = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?)\s+#(\d+)", re.IGNORECASE)


def gh_json(*args: str) -> list[dict]:
    out = subprocess.run(
        ["gh", *args, "-R", REPO], capture_output=True, text=True, check=True
    ).stdout
    return json.loads(out)


def fetch() -> tuple[dict[int, dict], list[dict]]:
    issues = gh_json(
        "issue", "list", "--state", "all", "--limit", "500",
        "--json", "number,title,state,labels,assignees",
    )
    prs = gh_json("pr", "list", "--state", "open", "--limit", "100", "--json", "number,title,body")
    return {i["number"]: i for i in issues}, prs


def referenced_issues(prs: list[dict]) -> dict[int, list[int]]:
    refs: dict[int, list[int]] = {}
    for pr in prs:
        text = f"{pr.get('title', '')}\n{pr.get('body') or ''}"
        for n in {int(m) for m in LINK.findall(text)}:
            if n != pr["number"]:
                refs.setdefault(n, []).append(pr["number"])
    return refs


def badge(status: str) -> str:
    label, colour, meaning = STATUS[status]
    return f'<img alt="{meaning}" src="https://img.shields.io/badge/-{label}-{colour}?style=flat-square">'


def labels_of(issue: dict) -> set[str]:
    return {lab["name"] for lab in issue.get("labels", [])}


def render_badge(issues: dict[int, dict]) -> str:
    if not issues:
        return '<img alt="Issues" src="https://img.shields.io/badge/issues-not_seeded-9aa0a6?style=flat-square">'
    closed = sum(i["state"] == "CLOSED" for i in issues.values())
    colour = "2e7d32" if closed == len(issues) else "d4a72c"
    return (
        f'<img alt="Issues" src="https://img.shields.io/badge/issues-{closed}_of_{len(issues)}'
        f'_closed-{colour}?style=flat-square">'
    )


def render_progress(issues: dict[int, dict], refs: dict[int, list[int]], today: str) -> str:
    rows = [
        f"Generated from GitHub on **{today}** by `scripts/update_readme.py`.\n\n",
        "| Workstream | Closed | Still open |\n| --- | :---: | --- |\n",
    ]
    for label, name in PARTS:
        part = sorted((n, i) for n, i in issues.items() if label in labels_of(i))
        if not part:
            continue
        closed = sum(i["state"] == "CLOSED" for _, i in part)
        colour = "2e7d32" if closed == len(part) else ("9aa0a6" if closed == 0 else "d4a72c")
        open_links = " ".join(
            f"[#{n}]({URL}/issues/{n}){' ⏳' if n in refs else ''}"
            for n, i in part if i["state"] == "OPEN"
        )
        rows.append(
            f"| **{name}** | ![{closed}/{len(part)}]"
            f"(https://img.shields.io/badge/{closed}%2F{len(part)}-closed-{colour}?style=flat-square) "
            f"| {open_links or '—'} |\n"
        )
    return "".join(rows).rstrip()


def render_people(cards_cfg: dict, issues: dict[int, dict], refs: dict[int, list[int]]) -> str:
    people = cards_cfg["people"]
    cards = cards_cfg["cards"]
    open_cards = [c for c in cards if issues.get(c["issue"], {}).get("state", "OPEN") == "OPEN"]

    lines = [
        "| Person | Open | Priority blockers | Jump to |\n",
        "| --- | :---: | :---: | --- |\n",
    ]
    for handle, info in people.items():
        mine = [c for c in open_cards if c["owner"] == handle]
        urgent = sum(c["status"] == "urgent" for c in mine)
        lines.append(
            f"| **{info['name']}** · {info['role']} | {len(mine)} | {urgent} | "
            f"[{info['name'].split()[0]}](#{handle.lower()}) |\n"
        )

    for handle, info in people.items():
        mine = [c for c in open_cards if c["owner"] == handle]
        lines.append(f"\n<h3 id=\"{handle.lower()}\">{info['name']}</h3>\n\n")
        if not mine:
            lines.append("All assigned issues closed.\n")
            continue
        for c in mine:
            st = "review" if c["issue"] in refs else c["status"]
            lines.append(
                f"<details>\n<summary>{badge(st)} <b>#{c['issue']} · {c['title']}</b></summary>\n\n"
                f"| | |\n| --- | --- |\n"
                f"| **What** | {c['what']} |\n"
                f"| **Why** | {c['why']} |\n"
                f"| **Already done** | {c['done']} |\n"
                f"| **Where** | `{c['where']}` |\n"
                f"| **Run** | `{c['run']}` |\n"
                f"| **Done when** | {c['done_when']} |\n\n"
                f"</details>\n"
            )
    return "".join(lines).rstrip()


def replace_block(text: str, marker: str, body: str) -> str:
    pat = re.compile(rf"(<!-- {marker} -->).*?(<!-- /{marker} -->)", re.DOTALL)
    return pat.sub(rf"\1\n{body}\n\2", text)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--offline", action="store_true", help="Render from docs/issue_cards.yaml only")
    args = parser.parse_args()

    cards_cfg = yaml.safe_load(CARDS.read_text(encoding="utf-8"))
    if args.offline:
        issues, refs = {c["issue"]: {"state": "OPEN", "labels": [{"name": c["part"]}]} for c in cards_cfg["cards"]}, {}
    else:
        issues, prs = fetch()
        refs = referenced_issues(prs)

    today = dt.date.today().strftime("%d %b %Y")
    original = README.read_text(encoding="utf-8")
    updated = replace_block(original, "status:badge", render_badge(issues))
    updated = replace_block(updated, "status:progress", render_progress(issues, refs, today))
    updated = replace_block(updated, "status:people", render_people(cards_cfg, issues, refs))

    if args.check:
        if updated != original:
            print("README.md status sections are out of date; run python -m scripts.update_readme")
            sys.exit(1)
        print("README.md status sections are up to date.")
        return

    README.write_text(updated, encoding="utf-8")
    print("Updated README.md status sections.")


if __name__ == "__main__":
    main()
