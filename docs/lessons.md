# PriceWise lessons

Plain-language notes so every team member can explain the system without AI. Each lesson is
dated and numbers come from code in this repo unless marked *background*. Add new lessons at the
bottom. The history of what we did is in `../JOURNEY.md`; decisions are in `decision_log.md`.

| Lesson | Date | Topic | Code | Built? |
|---|---|---|---|---|
| 0 | 2026-11-27 | The problem | - | - |
| 1 | 2026-12-04 | The data | `download.py` | yes |
| 2 | 2026-12-04 | Cleaning and data problems | `clean.py`, `data_check.py` | yes |
| 3 | 2026-12-04 | Inflation | - | open decision |
| 4 | 2026-12-04 | Features and leakage | `features.py` | yes |
| 5 | 2026-12-04 | Testing fairly | `splits.py` | yes |
| 6 | 2026-12-04 | Baseline and error measures | `evaluate.py` | yes |
| 7 | 2026-12-04 | Models and what they achieved | `train.py`, `models/` | yes |
| 8 | 2026-12-06 | The sell-or-hold warning and its cost | `costs.py`, `warning.py` | yes |
| 9 | 2026-12-06 | The app | `predict.py`, `app/app.py` | yes |
| 10 | 2026-12-06 | The datasheet | `docs/datasheet.md`, `data/README.md` | yes |
| 11 | 2026-12-09 | Price ranges and honest chances | `intervals.py` | yes |
| 16 | 2026-12-10 | Closing the data decisions | `docs/decision_log.md` D-26, D-27 | yes |

---

## Lesson 0 - The problem (2026-11-27)
A farmer group asks each month: sell now, or store and sell later? We forecast next month's
wholesale price (GHS/kg) of maize, local rice, cassava and yam, and warn when a rise of more than
10% looks likely.
- **Regression** = predicting a number (the price).
- **Classification** = predicting yes/no (will it rise more than 10%?).
- Mistakes are not equal: telling someone to hold when the price does not rise costs storage,
  spoilage and delayed cash. We will price both mistakes in GHS per 100 kg bag before choosing
  the warning threshold (not done yet).

## Lesson 1 - The data (2026-12-04)
WFP Ghana food prices (HDX, licence CC BY-IGO): 39,038 rows, Jan 2006 - Jul 2023, 44 markets,
26 commodities. One row is one price report. Real rows, Kumasi, Jan 2006, wholesale:

| Crop | Sold as | GHS | GHS per kg |
|---|---|---|---|
| Cassava | 91 kg | 10.31 | 0.113 |
| Maize | 100 kg | 25.40 | 0.254 |
| Local rice | 50 kg | 33.06 | 0.661 |

Bag sizes differ, so compare per kilo only. One crop in one market over time is a **series**.

## Lesson 2 - Cleaning and data problems (2026-12-04)
- Kept wholesale only, four crops, series with at least 120 observed months: **42 series, 12
  markets**, 8,293 monthly rows, 995 missing months (flagged, never filled).
- Each row records how WFP collected it (`source_method`).
- Differences from our proposal: 39,038 vs 39,037 rows; 9 regions vs 8. We report them.
- **Yam** is often priced per "100 Tubers". We estimated 2.39 kg per tuber from 41 months with
  both units. The spread is wide (middle half 1.93-4.54), so this is weak; rows are flagged.
- **Suspect 2023 prices:** some cassava and rice aggregates are implausibly high (Tema cassava,
  Feb 2023: 4,718.95 GHS per "91 KG"). Not edited; the team must decide (D-7).

## Lesson 3 - Inflation (2026-12-04)
Median maize price, GHS/kg: 2006 0.18, 2010 0.42, 2015 1.37, 2020 1.60, 2022 4.11, 2023 5.56.
*Background:* besides inflation, Ghana's 2007 redenomination removed four zeros from the cedi.
- A model trained on cheap years can struggle with expensive ones. Proposed (not agreed, not
  built): predict percentage change and convert back to cedis.
- The ">10% rise" flag includes inflation. It means the cedi price jumps, not that a farmer is
  better off in real terms.

## Lesson 4 - Features and leakage (2026-12-04)
A **feature** is a clue the model may see. We stand at the end of May to predict June:
prices 1, 2 and 12 months back; average and volatility over the last 6 months; month, region,
crop. **Leakage** is any clue that contains the answer or the future: great test scores, failure
in real life.
- 7,298 rows have a known answer; 5,799 have every clue. 22.3% of 6,935 scorable months rose
  more than 10%.
- Two tests guard against leakage. We removed a one-month shift on purpose and both failed.
- Say it: "The model only sees information available before the month it predicts, and we have
  a test that proves it."

## Lesson 5 - Testing fairly (2026-12-04)
Never shuffle time: that lets the model learn from the future. **Walk-forward** testing repeats
the exam five times, moving one year each time. From `python -m pricewise.splits`:

| Round | Learns from before | Tested on | Training rows | Test rows | Rises in test |
|---|---|---|---|---|---|
| 1 | Aug 2017 | Aug 2017 - Jul 2018 | 5,072 | 332 | 22.3% |
| 2 | Aug 2018 | Aug 2018 - Jul 2019 | 5,404 | 331 | 16.6% |
| 3 | Aug 2019 | Aug 2019 - Jul 2020 | 5,735 | 434 | 22.1% |
| 4 | Aug 2020 | Aug 2020 - Jul 2021 | 6,169 | 395 | 25.1% |
| 5 | Aug 2021 | Aug 2021 - Jul 2022 | 6,564 | 358 | 16.0% |

The **holdout** (Aug 2022 - Jul 2023, 376 rows) is the sealed final exam, opened once.
Blank clues are filled with the middle value of the **training** months only; scaling is learned
the same way.
- Say it: "We always train on the past and test on the future, five times, and keep the last
  year sealed."
- Likely question: "Why five rounds?" One year could be lucky or unlucky; five show how steady
  the model is, and each covers all seasons.

## Lesson 6 - Baseline and error measures (2026-12-04)
A **baseline** is the simplest sensible guess; a clever model must beat it.
- **Seasonal naive:** next June equals last June.
- **Last value (reference):** June equals May.

Scores: **MAE** is the average miss in GHS/kg. **RMSE** is similar but punishes big misses.
**MASE** divides each miss by the typical miss of a naive forecast on that series' *past*
(here the seasonal one, m=12); below 1 is better than that past level, above 1 worse.

Results over the five walk-forward rounds, 1,487 test rows (`reports/baseline.md`):

| Forecast | MAE | RMSE | MASE (m=12) |
|---|---|---|---|
| Seasonal naive | 0.836 | 1.321 | 2.866 |
| Last value | 0.358 | 0.777 | 1.242 |

- **Last value beats seasonal naive by a wide margin.** Prices have risen so much that last
  year's price is badly out of date; last month's is much closer.
- MASE above 1: recent misses are bigger than past ones, as expected when prices (and so misses
  in cedis) grow.
- RMSE well above MAE: some very large misses.
- Cassava is hardest for seasonal naive (MASE 4.771).
- Say it: "Our required baseline misses by about 0.84 cedis per kilo; simply repeating last
  month misses by 0.36, so that is the real bar our models must beat."
- Likely question: "Why report a baseline that loses?" It is the agreed starting point, and
  showing a tougher reference keeps us honest.
- Limits: the final year has not been scored. 363 test rows were left out because they lack the
  price 1 or 12 months earlier. No rise-warning scores or cedi costs yet.

## Lesson 7 - Models (2026-12-04)
- **Ridge regression:** a weighted sum of the clues, with weights kept from getting extreme.
- **Random forest:** many yes/no question trees, averaged. It cannot predict above the values it
  was trained on.
- Each was tried two ways: predict the **price**, or predict the **change** from last month.

Same 1,487 rows for all, five walk-forward rounds (`reports/models.md`), GHS/kg:

| Forecast | MAE | RMSE |
|---|---|---|
| Last value | 0.358 | 0.777 |
| Ridge (change) | 0.400 | 0.731 |
| Ridge (price) | 0.401 | 0.738 |
| Random forest (change) | 0.420 | 0.758 |
| Random forest (price) | 0.427 | 0.766 |
| Seasonal naive | 0.836 | 1.321 |

- **Every model beats the seasonal baseline; none beats last value on average miss.**
- Ridge has a lower RMSE than last value (0.731 vs 0.777): it makes the large misses somewhat
  smaller, while being a little worse on typical months.
- Ridge (change) beats last value in one round of five (2017-18) and for yam only.
- Predicting the change helped only slightly; the simpler model (ridge) did better than the forest.
- Say it: "Next month's price is very hard to beat with price history alone. Our models halve the
  seasonal baseline's error but do not yet beat repeating last month."
- Likely question: "So is the model useless?" Last value always says "no change", so it can never
  warn of a rise. The warning (classification) is where a model can add value; that is not yet
  tested.

## Lesson 8 - The sell-or-hold warning and its cost (2026-12-06)
- **The question:** each month, should a farmer sell now or hold the bag for a month? The model
  gives the **chance** that next month's price is more than 10% higher. A **threshold** turns
  that chance into advice: hold if the chance reaches it.
- **Holding costs money** even if the price rises: storage, spoilage, and interest on cash not
  yet received. Per month we assume a share of the bag's value (`configs/costs.yaml`).
- **Two mistakes:** a *false hold* (warned, no rise) costs the holding cost; a *missed rise*
  (said sell, price jumped) costs the gain given up minus the holding cost.
- **Prices first, threshold second:** the costs were fixed before the threshold was chosen. A
  low threshold warns often (more false holds, fewer misses); a high one the reverse. The
  threshold with the lowest total cedi cost on past data is used (inside each training window).
- **The numbers are assumptions.** The data holds only prices. Our figures come from the Bank of
  Ghana and two 2018 studies; where they were silent (monthly rates, informal interest, a current
  storage fee) we assumed, and run a **low** and a **high** set to show how much it matters.
- **Cassava gets no hold advice:** fresh roots spoil within days (FAO).

Results, 1,346 walk-forward decisions (maize, local rice, yam), GHS per 100-kg bag per decision
(`reports/warning.md`):

| Advice | Cost, low | Cost, high | AUC |
|---|---|---|---|
| Always sell | 11.39 | 10.28 | - |
| Always hold | 15.68 | 20.71 | - |
| Calendar rule | 11.79 | 10.28 | 0.586 |
| Logistic regression | 9.65 | 9.06 | 0.630 |
| Random forest | 10.37 | 9.97 | 0.644 |

- **Logistic regression is the best**: about 15% (low) and 12% (high) cheaper than always selling,
  and gains about GHS 1 per bag per decision over always selling. It beats always selling in 3
  of 5 rounds in both scenarios, so the evidence is modest.
- **AUC** (0.5 is a coin flip, 1.0 perfect) is 0.63-0.64: the models are only a little better
  than guessing at which months will rise.
- **Surprise:** the brief says a false hold costs more than a missed rise. With our assumptions a
  missed rise costs 1.8 to 4.2 times as much on average, because rises are large. We report it
  and do not change the numbers (decision log, mismatches).
- Say it: "We priced both mistakes in cedis first, then picked the warning threshold that
  loses least. The gain is small and rests on assumed costs, so we show a low and a high case."
- Likely question: "Where do your costs come from?" Published figures plus clearly labelled
  assumptions; the team should replace them with local quotes if any can be found.
- Limits: the final year has not been scored; prices are nominal; yam and rice use one spoilage
  figure for both scenarios.

## Lesson 9 - The app (2026-12-06)
- **What it does:** pick a crop and market; see the latest price, the forecast for next month,
  the chance of a rise of more than 10%, and a sell-or-hold signal with its cedi holding cost.
- **How the forecast row is made:** `predict.py` takes each series' latest observed month
  (July 2023) and builds the clues for August 2023. The answer does not exist yet, so nothing can
  leak. Series that stopped earlier are left out.
- **Which models:** ridge for the price, logistic regression for the warning (threshold from
  lesson 8). Both are fitted on months **before August 2022**, so the sealed final year is still
  unused. The cost is that the models are a year old.
- **Cassava:** the forecast is shown but there is no hold advice (D-16), and 2023 cassava prices
  are suspect (D-7): one Sekondi/Takoradi series jumps between 1.4, 13.5 and 32 GHS/kg.
- **What it says today:** for August 2023, every maize, rice and yam market gets **sell**; the
  chance of a rise is 5% to 21%, below the 0.30 threshold. That is a valid answer, not a bug.
- Say it: "The app shows the model's view and its cost, and says how weak the evidence is. It
  never uses the sealed final year."
- Likely question: "Why never 'hold'?" The warning only says hold when the chance of a rise
  reaches 0.30; none did this month. Earlier months do reach it (the warning scored holds on 12% to
  22% of past decisions).
- Limits: not tested with real users; no farm-gate prices; costs are assumptions (D-15).

## Lesson 10 - The datasheet (2026-12-06)
- **What it is:** a short document that tells a stranger what a dataset is, where it came from,
  what is wrong with it and what it should not be used for. Ours follows Gebru et al.'s sections:
  motivation, composition, collection, preprocessing, uses, distribution, maintenance.
- **Why we need it:** our results depend on choices in the data (which crops, which series, how
  yam is converted to kilos, what we do about gaps). A reader cannot judge the forecasts without them.
- **What it says that matters most:**
  1. The data are WFP market prices, recorded two different ways that overlap (D-5).
  2. Yam weight per tuber is an estimate (D-6), and some 2023 cassava and rice prices look wrong
     (D-7). Both are still open team votes, and the datasheet says so.
  3. Prices are nominal cedis, so a "rise" includes inflation.
- **Rule we follow:** every number comes from our own reports; where a fact is background we
  say it was not verified here.
- Say it: "The datasheet is the data's label. It tells you what is in it, what we changed, and
  what we could not check."
- Likely question: "Is the data reliable?" Mostly, with named exceptions: the yam conversion
  and the 2023 aggregates. We report them rather than hide or silently edit them.

## Lesson 11 - Price ranges and honest chances (2026-12-09)
- **What it is:** instead of one number ("GHS 5.00 next month"), the forecast also gives a range
  ("between X and Y"), with a promise like "80% of the time the real price lands inside".
- **How we build it (split conformal prediction):** inside the training window, hide the last
  12 months, forecast them from the months before, and see how far off each forecast was (as a
  percentage). Sort those misses; the miss that 80% of them are smaller than becomes the half-width
  of the range. Different crops get different widths, because cassava jumps around more than maize.
- **Why it is leak-safe:** the widths come only from months inside the training window, so the
  test months never shape their own ranges (`tests/test_intervals.py` checks this).
- **The catch:** the 80% promise is only guaranteed when every month behaves like a random draw
  from the same pot. Prices do not (shocks, inflation), so we measure coverage on every fold and
  report it in `reports/intervals.md`. Overall it is close to 80%; in rough years such as
  2017-18 it falls to about two thirds.
- **Honest chances (calibration):** the warning says "30% chance of a rise". Calibrated means that
  among all the times it said about 30%, prices really rose about 30% of the time. We check it
  with the Brier score (lower is better) and a table of predicted chance against what happened,
  at the end of `reports/warning.md`.
- Say it: "The range shows how unsure the forecast is. We learned its width from past mistakes
  inside the training window and then checked that it really caught the price about 80% of the time."
- Likely question: "Why are the ranges so wide?" Because next month's price is genuinely hard to
  predict: our best models barely beat repeating this month's price. A narrow range would be a lie.

## Lesson 12 - Is the gap real? Bootstrap confidence intervals (2026-12-10)
- **The question:** the fairness audit shows the Sell/Hold warning catches fewer price rises in
  the North than in the South/Middle. But the North has only 3 retained markets. With that little
  data, a gap can appear by luck. How sure are we that it is real?
- **What a bootstrap does:** pretend our data is the whole world, draw a new "fake sample" from it
  many times (2,000 here), recompute the gap each time, and look at how much it moves. The middle
  95% of those gaps is the 95% confidence interval (CI).
- **Why whole series, not single months:** one market's maize price this month and next month are
  close, so its months are not independent facts. If we drew single months we would act as if we
  had hundreds of independent Northern data points, and the interval would look falsely narrow. So
  we draw whole crop-market series (all their months together), separately in each zone.
- **How to read it:** if the interval does not contain 0, the gap is unlikely to be luck alone. If
  it contains 0, we cannot tell; that is *not* proof the model is fair, only that we lack data.
- **Where:** `src/pricewise/fairness.py` (`series_bootstrap`, `gap_table`), section 7 and the
  "Interpretation & mitigations" section of `reports/fairness.md`, tests in
  `tests/test_fairness_bootstrap.py`.
- Say it: "We re-drew whole markets 2,000 times to see how much the North-South gap wobbles. If
  the wobble never crosses zero, the gap is real in our data."
- Likely question: "Why not just set a lower threshold for the North?" Because a threshold tuned
  on a handful of Northern series would fit noise, and catching more rises also means more false
  holds, where a farmer stores a bag and loses money. We need more Northern data first.

## Lesson 13 - Your own break-even: when is holding worth it? (2026-12-10, D-24)

- **Idea:** holding a bag for a month costs a fixed share of its value (storage + spoilage +
  waiting for cash), say 8%. It only pays if prices rise enough often enough.
- **The rule in the app:** hold if (chance of a >10% rise) x (how big rises usually are) is
  bigger than your monthly cost. "How big rises usually are" is measured from past months that
  did rise more than 10%, development years only (maize: about 22%).
- **Example:** chance 16%, typical rise 22% -> expected gain 0.16 x 0.22 = 3.5% of the bag.
  Cost 8% -> sell. You would need about a 36% chance (0.08 / 0.22) before holding pays.
- **Why it is only "your estimate":** the model's official advice uses a threshold chosen to
  minimise real past losses (D-17). This simpler rule lets a farmer plug in their own costs
  on the phone, offline, but it ignores small moves under 10%.
- Say it: "Enter your own costs and the app tells you how likely a rise must be before storing pays."

## Lesson 14 - One small cached request (2026-12-10)

- **The idea:** a farmer's phone on a weak network should download the app's data once and then
  only ask "has anything changed?". The server builds all advice once when it starts and keeps it
  in memory, so every request is instant.
- **ETag:** a fingerprint of the data. The phone sends it back; if it still matches, the server
  answers "304 Not Modified" with no body, so nothing is downloaded again.
- **Gzip:** the data is squeezed before sending; on our local test it went from about 31 KB to
  about 5 KB.
- **One service:** the same server hosts the web app and the data, so the browser never needs
  cross-site (CORS) permission.
- Say it: "The app makes one request. After the first time, checking for new advice costs almost
  nothing, which matters on rural mobile data."

## Lesson 15 - Letting an LLM explain without letting it invent numbers (2026-12-11, D-25)

- **The problem:** "21% chance of >10% rise, 80% range GHS 1,419-1,554" is exact but hard to read
  for many farmers. A language model writes friendlier sentences, but it can also make up a
  number that sounds right.
- **The rule:** the model (LightGBM) still makes every prediction. The LLM only re-words the
  numbers we give it, once, offline, before the app is built. The phone never talks to an LLM.
- **The check:** a small program reads every number in the text and accepts it only if the app
  already shows that number for that crop and market (price now, likely price, percentages,
  numbers in the reasons, the dates). The "hold / sell" in the answer must match the model's.
  Spelled-out amounts like "twenty" are rejected too. One failure and the text is thrown away.
- **The safety net:** a plain template ("Sell now. ... A bag sells for about GHS 556 now.")
  built from the same numbers. It passes the same check, so the app always has a safe text.
- **Honesty:** texts written with AI say so in the app ("Written with AI, checked against the numbers").
- Say it: "The AI is a translator, not a forecaster. A program checks every number it writes
  against our model's output, and if anything is off we use a fixed sentence instead."

## Lesson 16 - Closing the data decisions (2026-12-10)
- **The two open questions.** D-6: yam is sold by the tuber and nobody told us what a tuber
  weighs, so we estimated 2.39 kg. D-7: some 2023 cassava and rice prices look wrong.
- **D-6 answer: keep the estimate, say it is one.** We tried 1.93, 2.39 and 4.54 kg, and dropping
  yam. The forecast error compared with repeating last month's price moves by at most 0.004 GHS/kg
  (`reports/v2_experiments.md`). So the forecasts do not hinge on the factor. But yam's price in
  cedis, and the cedi cost of a bag, do scale with it, so they stay an estimate.
- **D-7 answer: keep the rows, flag them, report their effect.** Two reasons. The models and the
  final-year score were made on the unchanged data, so editing it now would make that score
  describe different data. And the prices are implausible on their own (4,718.95 GHS for a
  "91 KG" bag of cassava), which is a cleaning argument, not a scoring one.
- **Why not drop them if it helps?** Leaving out the suspect rows lowers the final-year error from
  1.422 to 1.088 GHS/kg, but that is the final year telling us what to do. A choice made after
  seeing the sealed year is no longer a fair test, and the smaller set (141 rows, not 260) is not
  like for like. We report it as evidence only.
- **Owner agreed, team pending.** The decision log records who agreed and when; we do not write
  "agreed" for the team until they have.
- Say it: "We kept the questionable data, named it, and showed what it does to the result, rather
  than quietly cleaning it after seeing the final score."
- Likely question: "Does the yam weight matter?" For forecasts, hardly; for cedi amounts, yes.
