import hashlib
import json

from pricewise.download import sha256_file, write_manifest


def test_sha256_matches_hashlib(tmp_path):
    p = tmp_path / "f.csv"
    p.write_bytes(b"date,price\n2006-01-15,1.0\n")
    assert sha256_file(p) == hashlib.sha256(p.read_bytes()).hexdigest()


def test_manifest_records_hash_size_and_time(tmp_path):
    raw = tmp_path / "f.csv"
    raw.write_bytes(b"abc")
    m = tmp_path / "MANIFEST.json"
    rec = write_manifest(m, "https://example.org/f.csv", raw, "2026-12-03T00:00:00Z")
    on_disk = json.loads(m.read_text())
    assert on_disk == rec
    assert rec["bytes"] == 3
    assert rec["sha256"] == hashlib.sha256(b"abc").hexdigest()
    assert rec["downloaded_utc"] == "2026-12-03T00:00:00Z"
