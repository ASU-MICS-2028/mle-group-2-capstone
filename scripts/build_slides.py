"""Build the 12-slide PriceWise Ghana Capstone PowerPoint deck.

Run:
    python -m scripts.build_slides
Writes reports/PriceWise_Ghana_Capstone_Presentation.pptx.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "reports" / "figures"
PHOTO_DIR = FIG_DIR / "photos"
OUT_PPTX = ROOT / "reports" / "PriceWise_Ghana_Capstone_Presentation.pptx"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
TEAL = RGBColor(0x1B, 0x9E, 0x77)
ORANGE = RGBColor(0xD9, 0x5F, 0x02)
CRIMSON = RGBColor(0xC0, 0x39, 0x2B)
SLATE = RGBColor(0x47, 0x55, 0x69)
DARK = RGBColor(0x0F, 0x17, 0x2A)
BG = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)
SOFT_TEAL = RGBColor(0xEC, 0xFD, 0xF5)
SOFT_ORANGE = RGBColor(0xFF, 0xF7, 0xED)
SOFT_NAVY = RGBColor(0xEF, 0xF6, 0xFF)

FONT = "Calibri"


def _set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(slide, left, top, width, height, fill: RGBColor,
              border: RGBColor | None = None, rounded: bool = False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if border is not None:
        shp.line.color.rgb = border
        shp.line.width = Pt(1)
    else:
        shp.line.fill.background()
    return shp


def _add_text(slide, left, top, width, height, text: str, size: int = 14,
              bold: bool = False, color: RGBColor = DARK,
              align: PP_ALIGN = PP_ALIGN.LEFT) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def _add_bullets(slide, left, top, width, height, items: list[tuple[str, str]],
                 size: int = 13, color: RGBColor = DARK, space_after: int = 8) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    for i, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r1 = p.add_run()
        r1.text = f"▸  {lead} "
        r1.font.name = FONT
        r1.font.size = Pt(size)
        r1.font.bold = True
        r1.font.color.rgb = NAVY
        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT
        r2.font.size = Pt(size)
        r2.font.color.rgb = color


def _add_image_fit(slide, path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w, h = iw * ratio, ih * ratio
    x = left + (max_w - w) / 2
    y = top + (max_h - h) / 2
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def _header(slide, section: str, title: str, slide_num: int) -> None:
    _set_bg(slide, BG)
    _add_rect(slide, 0, 0, 13.333, 0.10, NAVY)
    _add_text(slide, 0.55, 0.22, 9.0, 0.28, section.upper(), size=10, bold=True, color=TEAL)
    _add_text(slide, 0.55, 0.46, 12.1, 0.62, title, size=23, bold=True, color=NAVY)
    _add_rect(slide, 0.55, 1.12, 12.23, 0.02, BORDER)
    _add_text(slide, 0.55, 7.15, 9.5, 0.25,
              "PriceWise Ghana · ICS553 Machine Learning Essentials · Group 2 · Ashesi University",
              size=9, color=SLATE)
    _add_text(slide, 11.8, 7.15, 1.0, 0.25, f"{slide_num} / 12", size=9, bold=True,
              color=SLATE, align=PP_ALIGN.RIGHT)


def _kpi_card(slide, left: float, top: float, width: float, height: float,
              value: str, label: str, accent: RGBColor = TEAL, bg: RGBColor = WHITE) -> None:
    _add_rect(slide, left, top, width, height, bg, border=BORDER, rounded=True)
    _add_rect(slide, left, top, 0.08, height, accent)
    _add_text(slide, left + 0.18, top + 0.10, width - 0.24, 0.48, value,
              size=24, bold=True, color=accent)
    _add_text(slide, left + 0.18, top + 0.58, width - 0.24, height - 0.62, label,
              size=11, color=SLATE)


def _notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def build() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ------------------------------------------------------------------ Slide 1: Title
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, NAVY)
    _add_image_fit(s1, PHOTO_DIR / "ghana_maize_farm.jpg", 7.35, 0.0, 6.0, 7.5)
    _add_rect(s1, 0, 0, 7.65, 7.5, NAVY)
    _add_rect(s1, 0.7, 1.15, 1.1, 0.08, TEAL)
    _add_text(s1, 0.7, 1.4, 6.6, 0.4, "ICS553 MACHINE LEARNING ESSENTIALS · CAPSTONE",
              size=12, bold=True, color=TEAL)
    _add_text(s1, 0.7, 1.85, 6.6, 1.5, "PriceWise Ghana", size=44, bold=True, color=WHITE)
    _add_text(s1, 0.7, 2.9, 6.5, 1.2,
              "Predicting Wholesale Staple Prices to Help Ghanaian Farmers Decide When to Sell",
              size=20, color=RGBColor(0xE2, 0xE8, 0xF0))
    _add_rect(s1, 0.7, 4.45, 6.2, 0.02, RGBColor(0x33, 0x4E, 0x73))
    _add_text(s1, 0.7, 4.68, 6.5, 1.4,
              "Group 2 · Ashesi University · December 2026\n"
              "Perfect Elorm Avugla (Data)  ·  Bernard Marfo Adjei (Features, Validation & PM)\n"
              "Henry Kofi Brandoh (Modelling)  ·  Eugene Emmanuel Sewor (App & Fairness)",
              size=12, color=RGBColor(0xCB, 0xD5, 0xE1))
    _add_text(s1, 7.75, 7.12, 5.4, 0.28,
              "Photo: Northern Ghana maize farm (Wikimedia Commons, CC BY-SA 4.0)",
              size=8, color=WHITE, align=PP_ALIGN.RIGHT)
    _notes(s1, "Welcome everyone. Today we present PriceWise Ghana, an end-to-end machine learning "
               "decision aid for Ghanaian farmer cooperatives across 4 staples and 12 wholesale markets.")

    # ------------------------------------------------------------------ Slide 2: Problem & Decision
    s2 = prs.slides.add_slide(blank)
    _header(s2, "1 · The Problem & Decision",
            "Farmers sell at harvest lows—because waiting for higher prices is a costly gamble", 2)
    _add_image_fit(s2, PHOTO_DIR / "ghana_maize_harvest.jpg", 7.65, 1.35, 5.15, 3.35)
    _add_text(s2, 7.65, 4.75, 5.15, 0.28,
              "Post-harvest maize processing in Ghana (Wikimedia Commons, CC BY-SA 4.0)",
              size=8.5, color=SLATE, align=PP_ALIGN.CENTER)

    _add_bullets(s2, 0.55, 1.38, 6.8, 3.4, [
        ("The Decision:", "At the end of every month, should a farmer group sell now or store for 1 month?"),
        ("Two ML Tasks:", "Forecast next month's wholesale price (GHS/kg) and predict if prices will jump >10%."),
        ("Real Money Costs (D-15):", "Holding a 100-kg bag costs 4.3%–13.8%/month in storage, spoilage, and delayed cash."),
        ("Domain Safety Rule (D-16):", "Fresh cassava spoils in 2–3 days (FAO)—so we show its price forecast, never 'Hold'."),
    ], size=14, space_after=12)

    _kpi_card(s2, 0.55, 5.25, 3.85, 1.55, "4 Staples · 12 Markets",
              "Maize, local rice, yam, cassava across 9 Ghanaian regions (42 series)", NAVY, WHITE)
    _kpi_card(s2, 4.7, 5.25, 3.85, 1.55, "22.3% Rise Months",
              "Share of consecutive months with a strict >10% price jump", ORANGE, SOFT_ORANGE)
    _kpi_card(s2, 8.85, 5.25, 3.93, 1.55, "Cost-First Signal",
              "Decision threshold set from GHS holding costs—never raw accuracy or F1", TEAL, SOFT_TEAL)
    _notes(s2, "Every harvest, markets flood and prices drop. Holding can pay off, but a false hold "
               "costs storage, spoilage, and interest. We frame this as supervised forecasting + "
               "cost-sensitive classification, excluding fresh cassava from hold advice.")

    # ------------------------------------------------------------------ Slide 3: Data Exploration
    s3 = prs.slides.add_slide(blank)
    _header(s3, "2 · Data Exploration",
            "18 years of WFP prices, 42 retained series, and a hidden 2019 recording switch", 3)
    _add_image_fit(s3, FIG_DIR / "fig01_panel_coverage_and_regime_switch.png", 0.55, 1.28, 8.2, 5.7)
    _add_rect(s3, 8.95, 1.35, 3.83, 5.5, WHITE, border=BORDER, rounded=True)
    _add_text(s3, 9.15, 1.52, 3.45, 0.4, "What the Data Revealed", size=15, bold=True, color=NAVY)
    _add_bullets(s3, 9.12, 2.0, 3.5, 4.7, [
        ("Raw WFP File:", "39,038 rows (Jan 2006–Jul 2023), 44 markets, 26 foods (HDX, CC BY-IGO)."),
        ("10-Year Filter (D-2):", "Kept 42 wholesale series with ≥120 observed months (7,298 observed, 995 gaps)."),
        ("Missingness:", "0.9% (Techiman maize) to 37.0% (Wa local rice)—flagged, never filled from the future."),
        ("Regime Switch (D-5):", "WFP switched from actual market prices to aggregates in 2019–2020 (orange band)."),
        ("Sealed Holdout (D-4):", "Final 12 months (Aug 2022–Jul 2023) locked away until models were frozen."),
    ], size=12, space_after=9)
    _notes(s3, "Visualizing all 42 series immediately exposed three structural facts: uneven missingness "
               "up to 37%, a 2015 nationwide gap, and WFP's 2019-2020 recording-method switch.")

    # ------------------------------------------------------------------ Slide 4: Forensic Audit
    s4 = prs.slides.add_slide(blank)
    _header(s4, "3 · Forensic Data Investigation",
            "Two major data traps caught before modelling: yam units (D-6) and 2023 spikes (D-7)", 4)
    _add_image_fit(s4, FIG_DIR / "fig02_forensic_yam_and_2023_anomalies.png", 0.55, 1.3, 12.2, 4.15)
    _kpi_card(s4, 0.55, 5.6, 5.95, 1.3, "D-6: 41 / 41 Yam Overlaps Confounded",
              "100% of '100 Tubers' vs '250 KG' overlaps cross actual vs aggregate (CV = 54%). "
              "Sensitivity sweep (1.93–4.54 kg & drop-yam) proved MAE conclusions are invariant (±0.004).",
              ORANGE, SOFT_ORANGE)
    _kpi_card(s4, 6.8, 5.6, 5.98, 1.3, "D-7: Cassava Spikes to 63× Median in 2023",
              "314 wfp_aggregate rows exceed 5× their strictly past median (e.g., Tema cassava 4,719 GHS/91kg). "
              "We never silently edited raw data—we kept holdout raw AND ran a causal quarantine audit.",
              CRIMSON, WHITE)
    _notes(s4, "Before fitting a single model, our forensic audit caught two issues that would silently "
               "corrupt naive pipelines: confounded yam tuber weights and 63x aggregate spikes in 2023.")

    # ------------------------------------------------------------------ Slide 5: Preprocessing & Features
    s5 = prs.slides.add_slide(blank)
    _header(s5, "4 · Preprocessing & Feature Engineering",
            "Zero-leakage log-return features built around Ghana's distinct harvest calendars", 5)
    _add_image_fit(s5, FIG_DIR / "fig03_seasonal_cycles_north_vs_south.png", 0.55, 1.28, 7.65, 5.65)
    _add_rect(s5, 8.45, 1.35, 4.33, 5.5, WHITE, border=BORDER, rounded=True)
    _add_text(s5, 8.65, 1.52, 3.9, 0.4, "Four Anti-Leakage Design Rules", size=15, bold=True, color=NAVY)
    _add_bullets(s5, 8.62, 2.02, 4.0, 4.7, [
        ("Predict Log-Returns:", "Trees cannot extrapolate 2022–2023 inflation in raw GHS; predicting ln(P_t+1 / P_t) makes targets stationary."),
        ("Past-Only Lags:", "Lags 1, 2, 12 + 6-month rolling mean & volatility shifted strictly ≤ month t (automated leak tests fail if tampered)."),
        ("Crop × Region Seasonality:", "North (unimodal) and South (bimodal) peak at different months—adding crop × month & region × month boosted AUC +2.9 pts."),
        ("In-Fold Everything:", "Imputation, scaling, calibration, conformal quantiles, and thresholds are fitted strictly inside each training fold."),
    ], size=12, space_after=10)
    _notes(s5, "Notice how yam peaks sharply in Jun-Jul then plunges in Sep, while maize differs between "
               "North and South. Modeling log-returns solves tree extrapolation under inflation.")

    # ------------------------------------------------------------------ Slide 6: Model Portfolio
    s6 = prs.slides.add_slide(blank)
    _header(s6, "5 · Model Building & Selection Rationale",
            "Every model tests a distinct mathematical hypothesis—backed by forecasting research", 6)

    # Compact styled table
    tbl_shape = s6.shapes.add_table(7, 4, Inches(0.55), Inches(1.35), Inches(7.7), Inches(4.55))
    tbl = tbl_shape.table
    col_widths = [1.85, 2.15, 2.0, 1.7]
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = Inches(w)
    headers = ["Family", "Models Built", "Research Backing", "Walk-Forward Role"]
    rows_data = [
        ["Baselines", "Last Value, Seasonal Naive, Always Sell/Hold, Calendar", "Hyndman & Koehler (2006)", "Tough floor (MAE 0.358)"],
        ["Time Series", "Per-series SARIMA(1,0,0)(1,0,0,12)", "Box-Jenkins; M4 (2018)", "Kalman filter on gaps (0.389)"],
        ["Linear", "Ridge, Lasso, Huber, Logistic Reg.", "Hoerl, Tibshirani, Huber", "Best RMSE (0.711) & PR-AUC (0.362)"],
        ["Bagged Trees", "Regularised Random Forest", "Breiman (2001)", "Cut AUC overfitting gap by 69%"],
        ["Boosted Trees", "LightGBM (L1 loss + early stop)", "Ke et al. (2017); M5 (2020)", "#1 MAE (0.357) & #1 Profit (+1.82)"],
        ["Neural Comp.", "Small (32,16) sklearn MLP", "Grinsztajn et al. (NeurIPS 22)", "Proves classical beats NN at 6k rows"],
    ]
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name, p.font.size, p.font.bold, p.font.color.rgb = FONT, Pt(11), True, WHITE
    for r_idx, row_vals in enumerate(rows_data, 1):
        bg_c = SOFT_TEAL if r_idx == 5 else (WHITE if r_idx % 2 == 1 else BG)
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_c
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name, p.font.size = FONT, Pt(10.5)
            p.font.bold = (c_idx == 0 or r_idx == 5)
            p.font.color.rgb = DARK

    _kpi_card(s6, 8.5, 1.35, 4.28, 1.65, "Why L1 LightGBM?",
              "Native MAE loss targets the conditional median under heavy-tailed food spikes; trains in 139 ms, predicts in 14 ms.",
              TEAL, SOFT_TEAL)
    _kpi_card(s6, 8.5, 3.18, 4.28, 1.65, "Why Platt Calibration?",
              "Tree probabilities are miscalibrated (ICML 2005); inner-block Platt scaling flipped RF from -0.33 loss to +0.92 GHS/bag.",
              NAVY, SOFT_NAVY)
    _kpi_card(s6, 8.5, 5.01, 4.28, 1.85, "Why Not Deep Learning?",
              "6,922 rows (~1 MB) sit well below the DL regime. Lightweight sklearn MLP obeys the course rule without 2.5 GB PyTorch bloat.",
              ORANGE, SOFT_ORANGE)
    _add_text(s6, 0.55, 6.1, 7.7, 0.75,
              "Also rejected: Prophet (no cross-market pooling), redundant XGBoost/CatBoost (same inductive bias across 5 folds), "
              "and synthetic data augmentation (invents fake economic dynamics).",
              size=11, color=SLATE)
    _notes(s6, "We compared 9 regression and 7 classification models across 6 distinct families, grounded "
               "in M4/M5 and NeurIPS 2022 tabular benchmarks.")

    # ------------------------------------------------------------------ Slide 7: Regression & Leakage
    s7 = prs.slides.add_slide(blank)
    _header(s7, "6 · Regression Evaluation & Validation Integrity",
            "Point forecasts match a random walk—and naive random CV hides 55% of real error", 7)
    _add_image_fit(s7, FIG_DIR / "fig04_regression_benchmark_and_leakage.png", 0.55, 1.3, 12.2, 4.2)
    _kpi_card(s7, 0.55, 5.65, 3.85, 1.25, "0.357 vs 0.358 GHS/kg",
              "LightGBM matches Last Value (DM p = 0.539)—we own this honestly; Lasso cuts RMSE by 8.5% (0.711).",
              NAVY, WHITE)
    _kpi_card(s7, 4.7, 5.65, 3.85, 1.25, "55.5% Error Hidden",
              "Random 5-fold CV reports 0.159 MAE vs true 0.357 walk-forward MAE—proving temporal splits are non-negotiable.",
              CRIMSON, WHITE)
    _kpi_card(s7, 8.85, 5.65, 3.93, 1.25, "Irreducible Noise Floor",
              "~15% monthly swings (0.067 USD/kg real MAE) mean 0.01 GHS/kg 30 days ahead is impossible without leakage.",
              ORANGE, SOFT_ORANGE)
    _notes(s7, "Be completely transparent: point price forecasts do not significantly beat a random walk. "
               "Our real ML value is the calibrated Sell/Hold decision engine and 80% uncertainty bands.")

    # ------------------------------------------------------------------ Slide 8: Classification & Profit
    s8 = prs.slides.add_slide(blank)
    _header(s8, "7 · Classification, Calibration & Economic Utility",
            "Optimising F1 loses farmers money; cost-calibrated LightGBM wins all 5 folds", 8)
    _add_image_fit(s8, FIG_DIR / "fig05_pr_curve_calibration_and_confusion.png", 0.55, 1.25, 12.2, 2.75)
    _add_image_fit(s8, FIG_DIR / "fig06_threshold_sweep_and_economic_utility.png", 0.55, 4.05, 8.35, 2.95)
    _kpi_card(s8, 9.1, 4.15, 3.68, 1.3, "+1.82 / +1.50 GHS/bag",
              "Only model with 95% CI > 0 in BOTH cost scenarios ([0.40, 3.51] low; [0.09, 3.15] high).",
              TEAL, SOFT_TEAL)
    _kpi_card(s8, 9.1, 5.6, 3.68, 1.3, "F1 Peak = -2.85 GHS Loss",
              "F1 peaks at 0.20 (349 false holds); cost-optimal (~0.38) cuts false holds to 61 and wins 5/5 folds.",
              ORANGE, SOFT_ORANGE)
    _notes(s8, "This is our core result: maximizing F1 hurts farmers by -2.85 GHS/bag. Calibrating "
               "probabilities and choosing the threshold from GHS costs delivers statistically significant profit.")

    # ------------------------------------------------------------------ Slide 9: Ablation & Spatial v2
    s9 = prs.slides.add_slide(blank)
    _header(s9, "8 · Ablation Studies & Ghanaian Spatial Breakthrough",
            "Producing hubs (Techiman, Tamale, Ejura) predict urban price jumps (+38% profit)", 9)
    _add_image_fit(s9, FIG_DIR / "fig09_v2_upgrades_ablation.png", 0.55, 1.32, 12.2, 3.85)
    _kpi_card(s9, 0.55, 5.35, 3.85, 1.55, "ROC-AUC: 0.643 → 0.683",
              "Post-holdout v2 spatial hub stack (LightGBM + LogReg + lagged hub returns) lifts PR-AUC to 0.367.",
              TEAL, SOFT_TEAL)
    _kpi_card(s9, 4.7, 5.35, 3.85, 1.55, "+2.07 / +2.40 GHS/bag",
              "High-cost profit jumps +38% (+1.50 → +2.07); per-crop thresholds push low-cost profit to +2.40 GHS/bag.",
              NAVY, SOFT_NAVY)
    _kpi_card(s9, 8.85, 5.35, 3.93, 1.55, "FX, Rainfall & USD Test",
              "NASA rainfall lifted LogReg AUC to 0.663; USD-deflation achieved 0.067 USD/kg real MAE & trimmed GHS RMSE.",
              ORANGE, SOFT_ORANGE)
    _notes(s9, "Kept strictly separate from frozen D-20 so we never snoop the holdout: adding lagged "
               "producing-hub returns from Techiman, Tamale, and Ejura produced our biggest jump in skill.")

    # ------------------------------------------------------------------ Slide 10: Sealed Holdout & Uncertainty
    s10 = prs.slides.add_slide(blank)
    _header(s10, "9 · Sealed Holdout & Uncertainty Stress-Test",
            "2022–2023 inflation broke warning skill, but maize & yam conformal bands held", 10)
    _add_image_fit(s10, FIG_DIR / "fig08_conformal_residuals_and_holdout.png", 0.55, 1.3, 12.2, 4.15)
    _kpi_card(s10, 0.55, 5.6, 3.85, 1.3, "84.3% & 83.6% Coverage",
              "80% conformal bands held on clean maize & yam even during 50% inflation (CV: 80.2% / 90.0%).",
              TEAL, SOFT_TEAL)
    _kpi_card(s10, 4.7, 5.6, 3.85, 1.3, "-23.5% MAE w/ D-7 Audit",
              "Causal D-7 quarantine cuts holdout MAE 1.422 → 1.088 without re-tuning (raw holdout AUC: 0.523).",
              NAVY, WHITE)
    _kpi_card(s10, 8.85, 5.6, 3.93, 1.3, "Honest Negative Finding",
              "Pausing Hold during >14.7% cedi drops hurt profit (-0.93 → -1.70)—inflation kept pushing prices up.",
              CRIMSON, WHITE)
    _notes(s10, "We scored the sealed holdout once and reported every weakness honestly. Maize and yam "
                "uncertainty bands stayed valid; cassava and rice collapsed because of D-7 spikes.")

    # ------------------------------------------------------------------ Slide 11: Ethics, Fairness & Regulation
    s11 = prs.slides.add_slide(blank)
    _header(s11, "10 · Ethics, Geographic Fairness & Regulation",
            "Northern markets are 3× less likely to be retained—yet earn higher profit when covered", 11)
    _add_image_fit(s11, FIG_DIR / "fig07_subgroup_fairness_north_vs_south.png", 0.55, 1.3, 12.2, 4.1)
    _add_rect(s11, 0.55, 5.55, 12.23, 1.4, WHITE, border=BORDER, rounded=True)
    _add_bullets(s11, 0.75, 5.68, 5.7, 1.2, [
        ("Selection Bias Caught:", "13.6% of Northern markets retained (3/22: Tamale, Bolga, Wa) vs 40.9% South/Middle, with 1.55× higher missingness."),
        ("Downstream Parity:", "Retained North earns +1.92 GHS/bag with lower false-hold rate (5.2% vs 6.6%), but lower recall (12% vs 21%)."),
    ], size=11.5, space_after=6)
    _add_bullets(s11, 6.7, 5.68, 5.9, 1.2, [
        ("Regulatory Mapping:", "Ghana Data Protection Act 2012 (Act 843) compliant—zero PII (aggregate market prices only)."),
        ("Concrete Mitigations:", "Fresh-cassava exclusion (D-16), calibrated thresholds, 80% uncertainty bands, and local cost overrides."),
    ], size=11.5, space_after=6)
    _notes(s11, "Our fairness audit answered the exact question left open in the datasheet: the 10-year "
                "filter under-represents Northern Ghana, which we flag explicitly in our Model Card.")

    # ------------------------------------------------------------------ Slide 12: Deployment & Next Steps
    s12 = prs.slides.add_slide(blank)
    _header(s12, "11 · Deployment, Live Artefact & Next Steps",
            "Shipped as a 14 ms decision aid—built for field validation, not blind automation", 12)
    _add_image_fit(s12, PHOTO_DIR / "ghana_yam_farm.jpg", 8.1, 1.35, 4.65, 3.55)
    _add_text(s12, 8.1, 4.95, 4.65, 0.28,
              "Yam farm in Northern Ghana (Wikimedia Commons, CC BY-SA 4.0)",
              size=8.5, color=SLATE, align=PP_ALIGN.CENTER)

    _add_rect(s12, 0.55, 1.35, 7.25, 2.55, WHITE, border=BORDER, rounded=True)
    _add_text(s12, 0.75, 1.48, 6.8, 0.35, "What Is Shipped & Verified Today", size=14, bold=True, color=NAVY)
    _add_bullets(s12, 0.72, 1.9, 6.9, 1.95, [
        ("Saved Model Artifact:", "artifacts/pricewise_d20_bundle.joblib (123.5 KB, 13.9 ms/request on CPU)."),
        ("Farmer Streamlit App:", "80% conformal band, Sell/Hold signal, top-3 plain-language reasons & custom local cost sliders."),
        ("Reproducibility:", "79/79 automated tests (leakage, overfitting, figure integrity, artifact), ruff clean, CI on Python 3.11."),
    ], size=12, space_after=7)

    _add_rect(s12, 0.55, 4.1, 7.25, 2.05, SOFT_TEAL, border=TEAL, rounded=True)
    _add_text(s12, 0.75, 4.22, 6.8, 0.35, "What We Would Do Next (Before Live Field Rollout)", size=14, bold=True, color=TEAL)
    _add_bullets(s12, 0.72, 4.62, 6.9, 1.45, [
        ("Weekly Data & Fuel:", "Integrate weekly Esoko/MoFA prices + NPA diesel prices + promote v2 spatial hubs."),
        ("Multi-Horizon Stopping:", "Extend 1-month signals to 1–3 month optimal storage windows with ACI drift alerts."),
        ("Cooperative Pilots:", "Replace 2018 literature cost estimates with live warehouse & spoilage quotes in Northern & Southern hubs."),
    ], size=11.5, space_after=6)

    _add_rect(s12, 0.55, 6.32, 12.23, 0.68, SOFT_NAVY, border=BORDER, rounded=True)
    _add_text(s12, 0.7, 6.4, 11.9, 0.52,
              "AI-use declaration: We used Claude Code and Antigravity for repository scaffolding, code debugging, "
              "statistical test implementation, and figure/slide drafting. All design decisions, analysis, and writing "
              "were reviewed and owned by Group 2. No private or personal data were uploaded to any AI tool.",
              size=9.5, color=SLATE)
    _notes(s12, "Thank you! We are happy to take questions on any part of the pipeline, maths, holdout, or ethics.")

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"Saved {OUT_PPTX.relative_to(ROOT)} ({OUT_PPTX.stat().st_size / 1024:.1f} KB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    build()
