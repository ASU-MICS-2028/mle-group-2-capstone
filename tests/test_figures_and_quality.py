"""Tests verifying all 8 defence figures, report quality gates, and Model Card completeness."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "reports" / "figures"

EXPECTED_FIGURES = [
    "fig01_panel_coverage_and_regime_switch.png",
    "fig02_forensic_yam_and_2023_anomalies.png",
    "fig03_seasonal_cycles_north_vs_south.png",
    "fig04_regression_benchmark_and_leakage.png",
    "fig05_pr_curve_calibration_and_confusion.png",
    "fig06_threshold_sweep_and_economic_utility.png",
    "fig07_subgroup_fairness_north_vs_south.png",
    "fig08_conformal_residuals_and_holdout.png",
]


def test_all_eight_defence_figures_exist_and_are_valid_high_res_pngs():
    index_text = (ROOT / "reports" / "FIGURES.md").read_text(encoding="utf-8")
    for name in EXPECTED_FIGURES:
        path = FIG_DIR / name
        assert path.exists(), f"Missing defence figure: {name}"
        raw = path.read_bytes()
        assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"{name} is not a valid PNG"
        assert len(raw) > 40_000, f"{name} is unexpectedly small ({len(raw)} bytes)"
        assert name in index_text, f"{name} missing from reports/FIGURES.md"


def test_model_card_and_selection_docs_are_complete():
    mc = (ROOT / "docs" / "model_card.md").read_text(encoding="utf-8")
    assert "TODO" not in mc, "docs/model_card.md still contains TODO placeholders"
    for section in ("Intended Use", "Quantitative Performance", "Fairness", "Mitigations"):
        assert section in mc, f"docs/model_card.md missing section: {section}"

    ms = (ROOT / "docs" / "model_selection.md").read_text(encoding="utf-8")
    for section in ("Feature & Leakage Audit", "Literature Grounding", "Derivations"):
        assert section in ms, f"docs/model_selection.md missing section: {section}"


def test_walkforward_quality_gates_pass():
    bench = (ROOT / "reports" / "benchmarks.md").read_text(encoding="utf-8")
    m_lgb = re.search(r"\| lightgbm \(change\) \| ([0-9.]+) \|", bench)
    m_last = re.search(r"\| last value \(reference\) \| ([0-9.]+) \|", bench)
    assert m_lgb and m_last
    assert float(m_lgb.group(1)) <= float(m_last.group(1))

    # Calibrated LightGBM must have strictly positive 95% CI lower bound in low & high scenarios
    ci_matches = re.findall(r"\| lightgbm \|[^\n]*\| \[([0-9.-]+), ([0-9.-]+)\] \|", bench)
    assert len(ci_matches) >= 2
    for lo, hi in ci_matches[:2]:
        assert float(lo) > 0.0 and float(hi) > float(lo)

    # Single-prediction CPU latency for LightGBM must be under 50 ms
    m_lat = re.search(r"\| lightgbm \(clf\) \| [0-9.]+ \| ([0-9.]+) \|", bench)
    assert m_lat and float(m_lat.group(1)) < 50.0

    # Regularised Random Forest classifier overfitting gap must be under 0.15
    diag = (ROOT / "reports" / "diagnostics.md").read_text(encoding="utf-8")
    m_rf = re.search(r"\| random forest \| [0-9.]+ \| [0-9.]+ \| [0-9.]+ \| [0-9.]+ \| ([0-9.]+) \|", diag)
    assert m_rf and float(m_rf.group(1)) < 0.15

    # Walk-forward 80% conformal coverage for LightGBM must sit near 80%
    inter = (ROOT / "reports" / "intervals.md").read_text(encoding="utf-8")
    m_cov = re.search(r"\| lightgbm \(change\) \| 1487 \| ([0-9.]+) \|", inter)
    assert m_cov and 0.75 <= float(m_cov.group(1)) <= 0.85
