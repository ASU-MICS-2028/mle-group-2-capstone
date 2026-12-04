"""Download the WFP Ghana food prices CSV from HDX and record where/when/what we got.

Writes the raw file to data/raw/ (gitignored) and a committed record to data/MANIFEST.json
(url, UTC download time, SHA-256, size). The raw file is never edited after download.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(manifest_path: Path, url: str, raw_path: Path, downloaded_utc: str) -> dict:
    record = {
        "source": "WFP Ghana - Food Prices (HDX)",
        "licence": "CC BY-IGO",
        "url": url,
        "raw_file": raw_path.name,
        "downloaded_utc": downloaded_utc,
        "sha256": sha256_file(raw_path),
        "bytes": raw_path.stat().st_size,
    }
    manifest_path.write_text(json.dumps(record, indent=2) + "\n")
    return record


def download(url: str, raw_path: Path, timeout: int = 120) -> str:
    """Stream url to raw_path (via a temp file) and return the UTC download timestamp."""
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = raw_path.with_suffix(".part")
    with requests.get(url, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            f.writelines(r.iter_content(1 << 20))
    tmp.replace(raw_path)
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    cfg = yaml.safe_load((ROOT / "configs" / "config.yaml").read_text())["data"]
    raw_path = ROOT / cfg["raw_path"]
    stamp = download(cfg["source_url"], raw_path)
    manifest = ROOT / "data" / "MANIFEST.json"
    if manifest.exists() and json.loads(manifest.read_text())["sha256"] == sha256_file(raw_path):
        # Same bytes as the recorded download: keep the original record (no noisy diffs).
        print(f"Saved {raw_path.relative_to(ROOT)}; identical to MANIFEST.json, record kept")
        return
    rec = write_manifest(manifest, cfg["source_url"], raw_path, stamp)
    print(f"Saved {raw_path.relative_to(ROOT)}  sha256={rec['sha256']}  bytes={rec['bytes']}")


if __name__ == "__main__":
    main()
