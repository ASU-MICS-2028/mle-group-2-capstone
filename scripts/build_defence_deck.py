"""Build reports/PriceWise_Ghana_Defence.pptx on the Ashesi template: `pip install python-pptx Pillow` then `python scripts/build_defence_deck.py`."""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

REPO = Path(__file__).resolve().parents[1]
FIG = REPO / "reports/figures"
ASSETS = REPO / "reports/figures/app"  # app screenshots (Playwright, local build)
TEMPLATE = REPO / "reports/templates/ashesi-presentation-formal.pptx"
OUT = REPO / "reports/PriceWise_Ghana_Defence.pptx"

MAROON, DARK, GRAY, GOLD = RGBColor(0x9D, 0x44, 0x44), RGBColor(0x1F, 0x1F, 0x1F), RGBColor(0x5F, 0x5F, 0x5F), RGBColor(0xEF, 0xB0, 0x5C)
TINT, WHITE, LINE = RGBColor(0xF6, 0xEE, 0xEE), RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xC8, 0xC8, 0xC8)
HEAD, BODY = "Poppins", "Candara"

NOTES = [
    # 1 Title (Perfect opens)
    "Good morning. We are Group 2, and our project is PriceWise Ghana. Every harvest, farmers in Ghana face a simple but expensive question: should I sell my bag of maize, rice or yam now, or store it for a month and hope the price goes up? We built a tool that uses 17 years of market prices to help answer that question. We will take you through it step by step: the data, how we prepared it, the models we built and how we tested them, and finally the app and whether it treats all farmers fairly.",
    # 2 Problem
    "Picture a farmer at harvest time. Everyone is selling at once, so prices are low. If she stores her bag for a month, the price might rise. But storing is not free: she pays for storage space, some grain spoils or is eaten by pests, and she waits longer for her money. We estimate that at between 4.3% and 13.8% of the bag's value every month. So our app does two jobs: it predicts next month's price, and it warns when the price is likely to jump by more than 10%, which is roughly when storing starts to pay off.",
    # 3 Data
    "Our data comes from the World Food Programme, which has recorded food prices in Ghanaian markets since 2006: 39,038 rows in total. Many markets have big holes in their records, so we only kept crop-and-market pairs with at least 10 years of prices. That left 42 series across 12 markets. When a month is missing, we mark it as missing; we never fill it with a guess. Before doing anything else, we locked away the last 12 months of data to use as a final, honest exam at the very end.",
    # 4 Data traps
    "Before building any model, we checked the data carefully and found two traps. First, yam is sometimes recorded per 100 tubers and sometimes per 250 kilograms, and there is no reliable way to convert between them. So we tried four different conversions and checked that our results barely changed; they did not. Second, in 2023 some cassava prices suddenly jump to 63 times their normal level and then drop back, which is almost certainly a recording error. We did not quietly delete those numbers; we flagged and reported them. Now I hand over to Bernard.",
    # 5 Features (Bernard)
    "Thank you, Perfect. A model can only learn from the information we give it; we call these inputs features. We followed three rules. One: instead of predicting the price in cedis, we predict the percentage change, because inflation in 2022 and 2023 pushed prices far above anything the model had seen. Two: the model only ever sees the past, such as last month's price, the price two months ago and the price a year ago. Three: we taught it about seasons, because the North has one harvest a year and the South has two. Automatic tests fail if any feature accidentally uses future information.",
    # 6 Validation
    "This slide is about testing fairly. A common shortcut is to shuffle all the months randomly and test on some of them. With prices, that lets the model peek at the future: it might learn from March and then be tested on February. Instead, we trained on the past and tested on the following year, five times over. The difference is large: the shortcut said our average error was 0.159 cedis per kilogram, while the honest test said 0.357. The shortcut would have hidden 55% of the real error.",
    # 7 Ablation
    "We also asked what extra information would help. Exchange rates and rainfall added little. The biggest help came from prices in the big producing markets, Techiman, Tamale and Ejura: when prices move there, city markets tend to follow. Adding them raised the warning's accuracy score from 0.643 to 0.683, and the money farmers would make from 1.50 to 2.07 cedis per bag. One important point: we tried this after the final exam, so it is an idea for the next version, not part of the model we are evaluating. Over to Henry.",
    # 8 Models (Henry)
    "Thanks, Bernard. We tested nine approaches, from very simple ones, like assuming next month's price equals this month's, to machine-learning models such as random forests, LightGBM and a small neural network. The honest result: the best model, LightGBM, is only as good as simply repeating last month's price, 0.357 against 0.358, and a statistical test confirms there is no real difference. That is normal for monthly food prices, which move almost randomly. So we decided the real value had to come from a different question: not what the price will be, but whether to hold or sell.",
    # 9 Threshold
    "Here is where the model earns its keep. It gives the chance of a big price jump, but how high must that chance be before we say hold? Textbooks usually pick the setting that scores best on a measure called F1. We picked the setting that saves farmers the most money, using the real costs of storage. Our approach earns farmers 1.82 cedis more per bag than always selling, or 1.50 with high storage costs, and it won in all five test years. The textbook setting would have lost them 2.85 cedis per bag.",
    # 10 Holdout
    "Finally, the exam we had locked away: August 2022 to July 2023, scored only once. Honestly, the warning failed here. Its accuracy score fell to 0.523, close to a coin toss, because Ghana's inflation shock moved prices in ways the past never had, and some 2023 data was faulty. But the price ranges held up: for maize and yam, about 84% of real prices landed inside our 80% range. We report this as it is. Now over to Eugene for fairness and the app.",
    # 11 Fairness (Eugene)
    "Thanks, Henry. Fairness asks whether the app gives worse advice to some farmers than to others. We compared the North with the South. Bernard's audit found the warning caught 12% of price jumps in the North but 21% in the South. I checked how sure we can be by re-running the comparison 2,000 times on reshuffled copies of our data. The gap could be anywhere from 20 points worse to 2 points better for the North, so we cannot tell whether it is real. The clear problem comes earlier: only 3 of 22 Northern markets had enough data. So the fix is better data, a note in the app, and close monitoring.",
    # 12 Deployment
    "Here is the app. It serves two kinds of users. Aggregators, who buy from many farmers, get a dashboard with every market at once. Farmers on a phone get one clear answer, sell or hold, with the price of their bag now and next month. Because many farmers have weak or expensive internet, all of the app's data is one small download of about 8 kilobytes, and after the first visit it works even with no connection. It is live online now at pricewise-ghana.onrender.com.",
    # 13 Explanations
    "Numbers alone do not help a farmer decide, so for every market the app shows a short explanation in plain English. We used an AI language model, Claude, to write those explanations, with strict checks: every number in the text must match the app's numbers exactly, the advice must match the model's advice, and the text must be short. If any check fails, the app shows a simple standard sentence instead; 35 of 37 passed. The key point: our machine-learning model makes the decision, and the language model only puts it into words.",
    # 14 Conclusions
    "To wrap up, three things. First, careful and honest data work mattered more than fancy models. Second, the real value is in the hold-or-sell decision based on real costs, which made farmers money in every test year. Third, we have been open about our limits: the inflation shock and thin Northern data. Next, we would connect live monthly prices, add the producing-market signals, and pilot the app with farmer cooperatives. Thank you; we are happy to take your questions.",
    # 15 Appendix
    "Reference slide. Show it only if asked about our sources or how we used AI tools.",
]

prs = Presentation(TEMPLATE)
L = {l.name: l for l in prs.slide_layouts}
for sid in list(prs.slides._sldIdLst):  # start from the template's layouts only
    prs.part.drop_rel(sid.rId)
    prs.slides._sldIdLst.remove(sid)

N = [0]


def text(slide, x, y, w, h, runs, size=18, color=DARK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space=6):
    """runs: str, or list of paragraphs; a paragraph is str or list of (text, {opts})."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    paras = [runs] if isinstance(runs, str) else runs
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.space_after = align, Pt(space)
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = t
            f = r.font
            f.size, f.name = Pt(o.get("size", size)), o.get("font", font)
            f.bold, f.color.rgb = o.get("bold", bold), o.get("color", color)
    return tb


def title(slide, t, size=26, color=DARK, w=9.4):
    text(slide, 0.7, 0.55, w, 1.3, t, size=size, color=color, font=HEAD, anchor=MSO_ANCHOR.TOP)


def footer(slide, who, x=0.7, y=0.13):
    """Small 'Presented by …' tab at the top of a content slide (page number comes from the layout)."""
    N[0] += 1
    if not who.startswith("Presented by"):
        return
    w = 0.5 + 0.085 * len(who)
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.34))
    pill.adjustments[0] = 0.5
    pill.fill.solid()
    pill.fill.fore_color.rgb = TINT
    pill.line.fill.background()
    pill.shadow.inherit = False
    text(slide, x, y, w, 0.34, [[("Presented by ", {"color": GRAY}), (who.removeprefix("Presented by "), {"bold": True, "color": MAROON})]],
         size=12, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, space=0)


def picture(slide, path, x, y, w, h, align="center"):
    """Place an image contained in the box (keeps aspect ratio)."""
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    px = x + (w - pw) / 2 if align == "center" else x
    return slide.shapes.add_picture(str(path), Inches(px), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def card(slide, x, y, w, h, big, label, fill=MAROON, fg=WHITE, big_size=28):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    text(slide, x + 0.25, y + 0.18, w - 0.5, h - 0.3,
         [[(big, {"font": HEAD, "size": big_size, "color": fg})], [(label, {"size": 14, "color": fg})]],
         space=2)


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = NOTES[len(prs.slides) - 1]


def blank():
    return prs.slides.add_slide(L["Blank Page"])


def divider(num, name, person, role):
    s = prs.slides.add_slide(L["Title Slide"])
    for ph in s.placeholders:
        idx = ph.placeholder_format.idx
        if idx in (10, 11):
            ph.left, ph.width = Inches(1.2), Inches(10.9)
            ph.top, ph.height = (Inches(3.35), Inches(1.3)) if idx == 10 else (Inches(5.2), Inches(0.9))
            ph.text = f"{num} · {name}" if idx == 10 else f"{person}  ·  {role}"
            for r in ph.text_frame.paragraphs[0].runs:
                r.font.size = Pt(48 if idx == 10 else 22)
    N[0] += 1
    notes(s, f"Hand over to {person}.")
    return s


# ---------------------------------------------------------------- 1. Title
s = prs.slides.add_slide(L["Title Slide 1"])
for ph in s.placeholders:
    if ph.placeholder_format.idx == 10:
        ph.text = "PriceWise Ghana"
    elif ph.placeholder_format.idx == 11:
        ph.text = "Sell now, or store for a month?"
text(s, 0.72, 6.0, 11.5, 1.2, [
    "A machine-learning decision aid for Ghana's staple markets",
    "ICS553 Machine Learning Essentials · Group 2 · Ashesi University · December 2026",
    "Perfect Elorm Avugla · Bernard Marfo Adjei · Henry Kofi Brandoh · Eugene Emmanuel Sewor"],
    size=14, color=WHITE, space=2)
N[0] += 1
notes(s, "Open: every harvest, Ghanaian farmers face the same question — sell now, or store and hope prices rise? "
         "PriceWise answers it from 17 years of market prices. Four of us will walk you through it in order: "
         "data, features and validation, models and evaluation, then fairness and deployment.")

# ================================================================ PERFECT
WHO = "Presented by Perfect Elorm Avugla"

s = prs.slides.add_slide(L["Text + Image 3"])
for ph in list(s.placeholders):
    idx = ph.placeholder_format.idx
    if idx == 10:
        ph.insert_picture(str(FIG / "photos/ghana_maize_harvest.jpg"))
    else:
        ph._element.getparent().remove(ph._element)
text(s, 6.0, 1.5, 6.6, 1.6, "Farmers sell at harvest lows because waiting is a costly gamble", size=28, font=HEAD)
text(s, 6.0, 3.45, 6.6, 3.0, [
    [("The decision  ", {"bold": True, "color": MAROON}), ("Sell the bag now, or store it for one month?", {})],
    [("Two ML tasks  ", {"bold": True, "color": MAROON}), ("Forecast next month's price; warn when it may jump more than 10%.", {})],
    [("The stakes  ", {"bold": True, "color": MAROON}), ("Storing costs 4.3–13.8% of the bag's value each month, so a wrong \"hold\" loses real money.", {})],
], size=19, space=14)
text(s, 6.0, 6.55, 6.6, 0.3, "Photo: post-harvest maize processing in Ghana (Wikimedia Commons, CC BY-SA 4.0)", size=10, color=GRAY)
footer(s, WHO, x=6.0, y=0.55)
notes(s, "Frame the decision, not the algorithm. At the end of each month a farmer group chooses: sell now, or store. "
         "Storing costs storage, spoilage and the cost of waiting for cash — 4.3% to 13.8% of the bag's value a month "
         "(our cost assumptions, D-15). So we built two models: a price forecast and a 'big rise' warning.")

s = blank()
title(s, "18 years of WFP prices shrink to 42 series we can trust")
picture(s, FIG / "fig01_panel_coverage_and_regime_switch.png", 0.7, 1.75, 7.6, 4.95)
card(s, 8.75, 1.85, 3.9, 1.45, "39,038", "raw WFP price rows, Jan 2006 – Jul 2023")
card(s, 8.75, 3.5, 3.9, 1.45, "42 series", "crop–market pairs with 10+ years of data (12 markets)")
card(s, 8.75, 5.15, 3.9, 1.45, "12 months", "sealed away until every model was frozen", fill=TINT, fg=MAROON)
text(s, 0.7, 6.72, 7.6, 0.25, "Source: WFP Ghana Food Prices via HDX (CC BY-IGO). Orange band: WFP's 2019–20 switch to aggregate prices.", size=10, color=GRAY)
footer(s, WHO)
notes(s, "Of 39,038 raw rows we kept 42 wholesale series with at least 120 observed months. Gaps are flagged, never "
         "filled with future values. Note the orange band: in 2019–20 WFP switched from real market prices to "
         "aggregates — that matters later. The last 12 months were locked away until the very end.")

s = blank()
title(s, "Two data traps were caught before any model was trained")
picture(s, FIG / "fig02_forensic_yam_and_2023_anomalies.png", 0.7, 1.7, 11.95, 3.75)
text(s, 0.7, 5.65, 5.7, 1.3, [
    [("Yam units (D-6)", {"bold": True, "color": MAROON, "font": HEAD, "size": 17})],
    "\"100 tubers\" and \"250 kg\" cannot be reconciled. We tested four weight assumptions: conclusions held (MAE moved ±0.004)."],
    size=16, space=4)
text(s, 6.95, 5.65, 5.7, 1.3, [
    [("2023 price spikes (D-7)", {"bold": True, "color": MAROON, "font": HEAD, "size": 17})],
    "Cassava prices jumped to 63× their usual level. We flag and report them; we never edit the raw data."],
    size=16, space=4)
footer(s, WHO)
notes(s, "Before modelling we audited the data. Yam is recorded in tubers and in kilograms, and the two can't be "
         "reconciled — so we ran a sensitivity sweep; results barely moved. In 2023 the WFP aggregates contain "
         "impossible spikes, up to 63 times the usual cassava price. Our rule: report, flag, never silently edit.")

# ================================================================ BERNARD
WHO = "Presented by Bernard Marfo Adjei"

s = blank()
title(s, "Features use only the past and follow Ghana's harvest calendars")
picture(s, FIG / "fig03_seasonal_cycles_north_vs_south.png", 0.7, 1.75, 7.3, 4.85)
text(s, 8.45, 1.95, 4.2, 4.6, [
    [("1  ", {"font": HEAD, "color": MAROON, "size": 22}), ("Predict the % change, not the price, so the model still works under inflation", {})],
    [("2  ", {"font": HEAD, "color": MAROON, "size": 22}), ("Only past months: prices 1, 2 and 12 months back, 6-month average and volatility", {})],
    [("3  ", {"font": HEAD, "color": MAROON, "size": 22}), ("Crop × region seasons: the North has one harvest peak, the South two", {})],
], size=18, space=16)
text(s, 8.45, 6.15, 4.2, 0.5, "Automated tests fail if any feature peeks at the future.", size=13, color=GRAY)
footer(s, WHO)
notes(s, "Three design rules. One: we predict the log-return, the percentage change, because tree models can't "
         "extrapolate the 2022-23 inflation in raw cedis. Two: every feature uses only months up to t; tests break "
         "if anyone leaks the future. Three: seasons differ — the North peaks once a year, the South twice.")

s = blank()
title(s, "Random cross-validation would have hidden 55% of the real error")
picture(s, FIG / "fig04_regression_benchmark_and_leakage.png", 0.7, 1.7, 11.95, 3.6)
card(s, 0.7, 5.5, 3.75, 1.3, "0.159", "MAE with random 5-fold CV (GHS/kg)", fill=TINT, fg=MAROON)
card(s, 4.8, 5.5, 3.75, 1.3, "0.357", "MAE walk-forward: train on the past, test on the next year")
card(s, 8.9, 5.5, 3.75, 1.3, "55.5%", "of the true error hidden by shuffling time")
footer(s, WHO)
notes(s, "Validation design. Prices are a time series, so we used five expanding walk-forward folds, Aug 2017 to "
         "Jul 2022: train on the past, test on the following year. Shuffled 5-fold CV reports an error of 0.159; "
         "the honest walk-forward error is 0.357. Random CV would have hidden 55.5% of the real error.")

s = blank()
title(s, "Prices in producing hubs are the strongest extra signal")
picture(s, FIG / "fig09_v2_upgrades_ablation.png", 0.7, 1.7, 11.95, 3.65)
card(s, 0.7, 5.5, 3.75, 1.3, "0.643 → 0.683", "warning ROC-AUC with Techiman, Tamale & Ejura hub prices", big_size=24)
card(s, 4.8, 5.5, 3.75, 1.3, "+1.50 → +2.07", "GHS per bag in the high-cost scenario", big_size=24)
card(s, 8.9, 5.5, 3.75, 1.3, "Research only", "run after the holdout; kept out of the frozen model", fill=TINT, fg=MAROON, big_size=24)
footer(s, WHO)
notes(s, "Ablation: what each extra signal adds. Lagged price moves in the producing hubs — Techiman, Tamale, Ejura — "
         "lift the warning's ROC-AUC from 0.643 to 0.683 and the high-cost profit from 1.50 to 2.07 GHS per bag. "
         "Exchange-rate and rainfall features added little. Important: this ran after the holdout, so it is "
         "research for the next version, not part of the model we evaluated. Hand over to Henry.")

# ================================================================ HENRY
WHO = "Presented by Henry Kofi Brandoh"

s = blank()
title(s, "Nine models tested — the best forecaster only ties last month's price")
cd = CategoryChartData()
rows = [("Seasonal naive", 0.836), ("Small MLP", 0.418), ("Ridge", 0.390), ("SARIMA", 0.389), ("Random forest", 0.388),
        ("Lasso", 0.375), ("Huber", 0.372), ("Last value (baseline)", 0.358), ("LightGBM", 0.357)]
cd.categories = [r[0] for r in rows]
cd.add_series("Walk-forward MAE (GHS/kg)", [r[1] for r in rows])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.7), Inches(1.7), Inches(7.4), Inches(5.0), cd)
ch = gf.chart
ch.has_legend = False
ch.font.name, ch.font.size, ch.font.color.rgb = BODY, Pt(14), GRAY
pl = ch.plots[0]
pl.gap_width = 45
pl.has_data_labels = True
pl.data_labels.number_format, pl.data_labels.number_format_is_linked = "0.000", False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.data_labels.font.size, pl.data_labels.font.color.rgb = Pt(13), DARK
ser = pl.series[0]
for i, (name, _) in enumerate(rows):
    pt = ser.points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = MAROON if name == "LightGBM" else GOLD if name.startswith("Last value") else LINE
va = ch.value_axis
va.visible, va.has_major_gridlines = False, False
va.maximum_scale = 1.0
ch.category_axis.format.line.fill.background()
ch.category_axis.tick_labels.font.size = Pt(14)
text(s, 8.55, 1.95, 4.1, 0.9, "0.357 vs 0.358", size=34, font=HEAD, color=MAROON)
text(s, 8.55, 2.85, 4.1, 3.6, [
    "LightGBM vs \"repeat last month's price\": not significantly different (Diebold–Mariano p = 0.539).",
    [("Monthly prices are close to a random walk. The value is in the decision, not the point forecast.", {"bold": True})],
], size=17, space=14)
text(s, 0.7, 6.72, 7.4, 0.25, "Walk-forward folds Aug 2017 – Jul 2022, 1,487 test rows. Lower is better.", size=10, color=GRAY)
footer(s, WHO)
notes(s, "We tested baselines, SARIMA per series, linear models, random forest, LightGBM and a small neural net as a "
         "comparator. The honest headline: the best model, LightGBM, ties simply repeating last month's price — "
         "0.357 vs 0.358, Diebold-Mariano p = 0.539. Food prices month to month are close to a random walk. "
         "So the real value had to come from the sell-or-hold decision.")

s = blank()
title(s, "Setting the threshold by cost, not F1, is what makes farmers money")
picture(s, FIG / "fig06_threshold_sweep_and_economic_utility.png", 0.7, 1.7, 11.95, 3.65)
card(s, 0.7, 5.5, 3.75, 1.3, "+1.82 / +1.50", "GHS per bag vs always selling (low / high costs)", big_size=24)
card(s, 4.8, 5.5, 3.75, 1.3, "5 of 5", "test years beat \"always sell\" in both cost cases", big_size=24)
card(s, 8.9, 5.5, 3.75, 1.3, "−2.85", "GHS per bag if the threshold maximises F1 instead", fill=TINT, fg=MAROON, big_size=24)
footer(s, WHO)
notes(s, "The decision engine: a calibrated LightGBM gives the chance of a >10% rise, and we pick the hold threshold "
         "that minimises real GHS losses, not F1. Result: +1.82 GHS per bag (low costs) and +1.50 (high costs) "
         "versus always selling, with 95% intervals above zero, winning all 5 test years. Maximising F1 instead "
         "would lose 2.85 GHS per bag.")

s = blank()
title(s, "Sealed 2022–23 test: inflation broke the warning; maize and yam ranges held")
picture(s, FIG / "fig08_conformal_residuals_and_holdout.png", 0.7, 1.7, 11.95, 3.65)
card(s, 0.7, 5.5, 3.75, 1.3, "0.523", "warning ROC-AUC on Aug 2022 – Jul 2023: near chance", fill=TINT, fg=MAROON)
card(s, 4.8, 5.5, 3.75, 1.3, "84% · 84%", "of maize and yam prices fell inside the 80% range")
card(s, 8.9, 5.5, 3.75, 1.3, "Scored once", "nothing was re-tuned after seeing the holdout")
footer(s, WHO)
notes(s, "We froze the models (D-20) and scored the sealed final year once. Ghana's 2022-23 inflation shock and the "
         "suspect 2023 prices broke the warning — ROC-AUC 0.523, close to chance. But the 80% price ranges stayed "
         "honest for maize and yam: 84.3% and 83.6% coverage. We report the failure as it is. Hand over to Eugene.")

# ================================================================ EUGENE
WHO = "Presented by Eugene Emmanuel Sewor"

s = blank()
title(s, "The North–South gap can't be confirmed: thin Northern data is the finding")
# forest plot: North minus South/Middle, percentage points, 95% series-bootstrap CI
X0, X1, LO, HI = 3.4, 8.2, -25.0, 10.0
def px(v): return X0 + (v - LO) / (HI - LO) * (X1 - X0)
rows = [("Rises caught (recall)", -9.3, -20.3, 1.9), ("Told to hold", -3.2, -7.6, 0.7), ("Wrong holds", -1.4, -5.2, 2.0)]
text(s, 0.7, 1.95, 7.5, 0.4, "North minus South/Middle, percentage points · 95% confidence interval", size=13, color=GRAY)
for i, (lab, mid, lo, hi) in enumerate(rows):
    y = 2.9 + i * 1.05
    text(s, 0.7, y - 0.2, 2.6, 0.45, lab, size=16)
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(px(lo)), Inches(y), Inches(px(hi)), Inches(y))
    ln.line.color.rgb, ln.line.width = MAROON, Pt(3)
    d = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(px(mid) - 0.11), Inches(y - 0.11), Inches(0.22), Inches(0.22))
    d.fill.solid(); d.fill.fore_color.rgb = MAROON; d.line.fill.background()
    text(s, px(hi) + 0.15, y - 0.17, 2.4, 0.4, f"{mid:+.1f}  [{lo:+.1f}, {hi:+.1f}]", size=13, color=GRAY)
z = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(px(0)), Inches(2.45), Inches(px(0)), Inches(5.55))
z.line.color.rgb, z.line.width, z.line.dash_style = DARK, Pt(1.5), 4
text(s, px(0) - 0.6, 5.6, 1.2, 0.3, "no gap (0)", size=12, color=DARK, align=PP_ALIGN.CENTER)
text(s, 0.7, 6.05, 7.6, 0.6, "Every interval crosses zero: with 9 Northern series we cannot tell a real gap from chance.", size=15, bold=True)
card(s, 9.1, 1.95, 3.55, 1.5, "3 of 22", "Northern markets had enough data (9 of 22 elsewhere)")
text(s, 9.1, 3.75, 3.55, 2.8, [
    [("What we do about it", {"bold": True, "color": MAROON, "font": HEAD, "size": 16})],
    "• Collect more Northern prices", "• Reliability note in the app", "• Monitor recall by zone", "• No zone-specific thresholds on 9 series"],
    size=15, space=6)
footer(s, WHO)
notes(s, "Fairness. Bernard's audit found the warning catches 12% of real rises in the North vs 21% elsewhere. I added "
         "confidence intervals by resampling whole market series: the recall gap is -9.3 points with a 95% interval "
         "of -20.3 to +1.9. Every interval crosses zero — we cannot confirm or rule out a gap. The real finding is "
         "upstream: only 3 of 22 Northern markets had enough data. So we fix the data, flag it, and monitor it — "
         "and we don't tune a special threshold on nine series, which would just fit noise.")

s = blank()
title(s, "Deployed as a phone-first app that works on weak networks and offline")
picture(s, ASSETS / "app-dashboard.png", 0.7, 1.75, 7.9, 4.95)
picture(s, ASSETS / "app-phone-hold.png", 8.85, 1.75, 2.35, 4.95)
text(s, 11.35, 1.95, 1.4, 4.6, [
    [("8 KB", {"font": HEAD, "size": 24, "color": MAROON})], [("all advice, one request", {"size": 12})],
    [("83 KB", {"font": HEAD, "size": 24, "color": MAROON})], [("app code", {"size": 12})],
    [("Offline", {"font": HEAD, "size": 22, "color": MAROON})], [("after first visit", {"size": 12})],
], size=12, space=6)
text(s, 0.7, 6.72, 11.9, 0.25, "Live: pricewise-ghana.onrender.com   ·   React PWA + FastAPI · aggregator dashboard (left) and farmer view (right)", size=11, color=GRAY)
footer(s, WHO)
notes(s, "Deployment. Two audiences, one app: aggregators get a dashboard across all markets; farmers on a phone get one "
         "clear verdict. Everything the app needs is one 8 KB request, the app code is 83 KB, and after the first "
         "visit it works offline. Charts never fill missing months, and suspect 2023 prices are shaded amber.")

s = blank()
title(s, "Every number is explained in plain words, and the words are checked")
picture(s, ASSETS / "app-phone-simple.png", 0.7, 1.7, 2.45, 5.1)
steps = [("Model output", "verdict, prices, chance of a rise"), ("Claude writes the \"why\"", "offline, once per data update"),
         ("Checker", "every number must match the app · verdict must match · ≤ 90 words"), ("App shows it", "or a fixed template if rejected")]
for i, (h, d) in enumerate(steps):
    x = 3.6 + i * 2.3
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.0), Inches(2.0), Inches(2.25))
    b.adjustments[0] = 0.08
    b.fill.solid(); b.fill.fore_color.rgb = MAROON if i == 2 else TINT; b.line.fill.background()
    fg = WHITE if i == 2 else DARK
    text(s, x + 0.15, 2.15, 1.7, 2.0, [[(h, {"font": HEAD, "size": 15, "color": WHITE if i == 2 else MAROON})], [(d, {"size": 13, "color": fg})]], space=4)
    if i < 3:
        a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 2.02), Inches(3.0), Inches(0.26), Inches(0.26))
        a.fill.solid(); a.fill.fore_color.rgb = GOLD; a.line.fill.background()
card(s, 3.6, 4.65, 4.3, 1.45, "35 of 37", "explanations written by Claude passed the checker")
card(s, 8.2, 4.65, 4.45, 1.45, "Simple / Technical", "farmers read the why; experts switch to the numbers", fill=TINT, fg=MAROON, big_size=22)
text(s, 3.6, 6.3, 9.0, 0.45, "The model decides. The language model only words the result — it can never add a number.", size=15, bold=True)
footer(s, WHO)
notes(s, "Farmers need the why, not a probability. For each market, Claude writes a short plain-English explanation "
         "once per data update — offline, so the app stays free and fast. A checker rejects any text containing a "
         "number the app doesn't show, a different verdict, or more than 90 words; rejected ones fall back to a "
         "fixed template. 35 of 37 passed. The machine-learning model decides; the language model only words it.")

# ================================================================ CONCLUSION (team)
s = prs.slides.add_slide(L["End Slide"])
text(s, 0.9, 2.3, 11.5, 1.0, "PriceWise turns noisy prices into an honest, cost-aware sell-or-hold signal", size=28, font=HEAD, color=WHITE)
for i, (h, d) in enumerate([("Data first", "Clean, leak-free data mattered more than model choice: forecasts only tie a random walk."),
                            ("Value in the decision", "Cost-set thresholds earn +1.82 / +1.50 GHS per bag, winning 5 of 5 years."),
                            ("Honest limits", "The 2022–23 inflation shock and thin Northern data, both reported, not hidden.")]):
    x = 0.9 + i * 3.95
    text(s, x, 3.75, 3.6, 1.7, [[(h, {"font": HEAD, "size": 18, "color": GOLD})], [(d, {"size": 16, "color": WHITE})]], space=6)
text(s, 0.9, 5.75, 11.5, 0.9, [
    [("Next: ", {"bold": True, "color": GOLD}), ("monthly data refresh · producing-hub signals · cooperative pilots with real storage costs", {"color": WHITE})],
    [("App  pricewise-ghana.onrender.com   ·   Code  github.com/ASU-MICS-2028/mle-group-2-capstone", {"color": WHITE, "size": 14})]],
    size=16, space=8)
N[0] += 1
notes(s, "Close together. Three takeaways: data discipline beat model choice; the value is in the cost-aware decision; "
         "and we report our limits. Leave this slide up during questions.")

# ================================================================ APPENDIX
s = blank()
title(s, "Appendix · References and AI use")
text(s, 0.7, 1.65, 11.9, 4.4, [
    "WFP (2023). Ghana – Food Prices. Humanitarian Data Exchange, CC BY-IGO.",
    "Hyndman, R. & Koehler, A. (2006). Another look at measures of forecast accuracy. Int. J. Forecasting.",
    "Diebold, F. & Mariano, R. (1995). Comparing predictive accuracy. J. Business & Economic Statistics.",
    "Ke, G. et al. (2017). LightGBM: a highly efficient gradient boosting decision tree. NeurIPS.",
    "Breiman, L. (2001). Random forests. Machine Learning.",
    "Niculescu-Mizil, A. & Caruana, R. (2005). Predicting good probabilities with supervised learning. ICML.",
    "Lei, J. et al. (2018). Distribution-free predictive inference for regression. J. American Statistical Association.",
    "Grinsztajn, L. et al. (2022). Why do tree-based models still outperform deep learning on tabular data? NeurIPS.",
    "Photos: Wikimedia Commons (CC BY-SA 4.0).",
], size=14, space=6)
text(s, 0.7, 5.75, 11.9, 1.0, [[("AI use  ", {"bold": True, "color": MAROON}),
    (("We used Claude Code and Antigravity for scaffolding, debugging, tests and figure/slide drafting, and Claude Opus 5.5 "
      "to word the app's plain-English explanations (numbers checked automatically). All design decisions and analysis were "
      "reviewed and owned by Group 2; no personal data was shared. Full log: AI_USE_LOG.md."), {})]], size=13)
notes(s, "")
footer(s, "Group 2 · Appendix")

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides))
