# Model card: PriceWise Ghana

(Draft template. Complete after modelling. Due 6 December 2026.)

## Model details
- Tasks: regression (next-month GHS/kg) and classification (rise > 10%).
- Model families compared: baselines, classical ML; small NN as comparator only.
- Chosen model(s): TODO

## Intended use
Monthly sell-or-hold signal for farmer groups and aggregators, four crops, 12 markets.

## Data and splits
Time-ordered train / validation / test. Cut dates: TODO

## Metrics
- Regression: MAE, RMSE vs naive and seasonal-naive baselines.
- Classification: precision/recall, PR-AUC, and expected cost in GHS per 100-kg bag.
- Threshold chosen from the GHS cost table (`configs/costs.yaml`): TODO

## Limitations and risks
- Source switch 2019-2020 and missing months.
- Performance varies by crop and market: TODO per-segment results.
- Not valid for other crops, markets, or after structural shocks.

## Ethics
No personal data. A wrong "hold" has real financial cost to farmers; signal is advisory.
