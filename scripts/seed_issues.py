"""One-time helper to create labels and GitHub issues from docs/issue_cards.yaml.

Dry-run by default. Pass --apply to actually create issues on GitHub:
    python -m scripts.seed_issues           # preview commands
    python -m scripts.seed_issues --apply   # create labels and issues via gh CLI
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO = "ASU-MICS-2028/mle-group-2-capstone"

LABEL_COLOURS = {
    "part-data": "1f4e79",
    "part-features": "2e7d32",
    "part-models": "6a1b9a",
    "part-fairness": "d4a72c",
    "part-app": "00838f",
    "part-docs": "546e7a",
}


def run(cmd: list[str], apply: bool) -> None:
    if not apply:
        print("[DRY-RUN]", " ".join(cmd))
        return
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Create labels and issues on GitHub")
    args = parser.parse_args()

    cfg = yaml.safe_load((ROOT / "docs" / "issue_cards.yaml").read_text(encoding="utf-8"))

    for label, colour in LABEL_COLOURS.items():
        run(
            ["gh", "label", "create", label, "--color", colour, "--force", "-R", REPO],
            args.apply,
        )

    for c in cfg["cards"]:
        body = (
            f"**What:** {c['what']}\n\n"
            f"**Why:** {c['why']}\n\n"
            f"**Already done:** {c['done']}\n\n"
            f"**Where to work:** `{c['where']}`\n\n"
            f"**How to run:** `{c['run']}`\n\n"
            f"**Done when:** {c['done_when']}\n"
        )
        cmd = [
            "gh", "issue", "create", "-R", REPO,
            "--title", c["title"],
            "--body", body,
            "--label", c["part"],
        ]
        if c["owner"] != "everyone":
            cmd.extend(["--assignee", c["owner"]])
        run(cmd, args.apply)


if __name__ == "__main__":
    main()
