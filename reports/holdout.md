# Final holdout evaluation

Generated once by `python -m pricewise.holdout --confirm-frozen`. Holdout: target months
Aug 2022 - Jul 2023. Models frozen in D-20;
trained on 6,922 development rows; 376 holdout rows.
This is the only unbiased result in the project; the fold results chose the models.
Open data caveat: some 2023 aggregate prices look wrong (D-7, team vote pending).
Run with Python 3.14.3, scikit-learn 1.9.1,
LightGBM 4.7.0, pandas 3.1.2, numpy 2.4.6.
The project pins Python 3.11; other versions can shift tree-model results slightly.

## Price forecast

Errors in GHS per kg on 260 rows.

| model | n | MAE | RMSE | MASE (m=12) | MASE (m=1) |
|---|---|---|---|---|---|
| seasonal naive | 260 | 3.311 | 5.393 | 7.718 | 21.443 |
| last value (reference) | 260 | 1.423 | 3.733 | 3.290 | 8.337 |
| lightgbm (change) | 260 | 1.422 | 3.720 | 3.285 | 8.320 |

## Price forecast, MAE by crop

| model | cassava | local rice | maize | yam |
|---|---|---|---|---|
| seasonal naive | 5.148 | 5.232 | 2.137 | 1.230 |
| last value (reference) | 4.517 | 1.473 | 0.439 | 0.475 |
| lightgbm (change) | 4.503 | 1.476 | 0.434 | 0.483 |

## Sell-or-hold warning, low cost scenario

GHS per 100-kg bag (D-15 assumptions); cassava gets no hold advice (D-16).

| model | n | holds | false holds | missed rises | cost/bag | net gain/bag | avg threshold | AUC | Brier |
|---|---|---|---|---|---|---|---|---|---|
| always sell | 268 | 0.000 | 0 | 63 | 31.828 | 0.000 | nan | nan | nan |
| always hold | 268 | 1.000 | 205 | 0 | 34.208 | -24.646 | nan | nan | nan |
| lightgbm | 268 | 0.108 | 18 | 52 | 30.508 | 0.159 | 0.300 | 0.523 | 0.182 |

Net gain per bag by crop, low scenario:

| model | local rice | maize | yam |
|---|---|---|---|
| always sell | 0.000 | 0.000 | 0.000 |
| always hold | -35.298 | -6.839 | -37.031 |
| lightgbm | 2.950 | 1.173 | -4.341 |

## Sell-or-hold warning, high cost scenario

GHS per 100-kg bag (D-15 assumptions); cassava gets no hold advice (D-16).

| model | n | holds | false holds | missed rises | cost/bag | net gain/bag | avg threshold | AUC | Brier |
|---|---|---|---|---|---|---|---|---|---|
| always sell | 268 | 0.000 | 0 | 63 | 28.843 | 0.000 | nan | nan | nan |
| always hold | 268 | 1.000 | 205 | 0 | 46.569 | -40.040 | nan | nan | nan |
| lightgbm | 268 | 0.108 | 18 | 52 | 28.734 | -1.064 | 0.300 | 0.523 | 0.182 |

Net gain per bag by crop, high scenario:

| model | local rice | maize | yam |
|---|---|---|---|
| always sell | 0.000 | 0.000 | 0.000 |
| always hold | -52.345 | -27.620 | -43.232 |
| lightgbm | 2.683 | -0.891 | -5.486 |

## Calibration of the warning's chances

| model | predicted chance | n | mean predicted | share that rose |
|---|---|---|---|---|
| lightgbm | 0.1-0.2 | 163 | 0.163 | 0.202 |
| lightgbm | 0.2-0.3 | 76 | 0.236 | 0.250 |
| lightgbm | 0.3-0.4 | 23 | 0.349 | 0.478 |
| lightgbm | 0.4-0.5 | 6 | 0.435 | 0.000 |

## 80% price ranges (D-19)

| model | n | coverage | mean width (GHS/kg) | median width (% of forecast) |
|---|---|---|---|---|
| lightgbm (change) | 260 | 0.650 | 1.587 | 37.703 |

| model | crop | n | coverage | mean width (GHS/kg) | median width (% of forecast) |
|---|---|---|---|---|---|
| lightgbm (change) | cassava | 44 | 0.432 | 1.134 | 16.596 |
| lightgbm (change) | local rice | 72 | 0.403 | 0.900 | 9.105 |
| lightgbm (change) | maize | 89 | 0.843 | 2.149 | 37.703 |
| lightgbm (change) | yam | 55 | 0.836 | 1.938 | 58.545 |

## 90% price ranges (D-19)

| model | n | coverage | mean width (GHS/kg) | median width (% of forecast) |
|---|---|---|---|---|
| lightgbm (change) | 260 | 0.746 | 2.711 | 57.959 |

| model | crop | n | coverage | mean width (GHS/kg) | median width (% of forecast) |
|---|---|---|---|---|---|
| lightgbm (change) | cassava | 44 | 0.455 | 1.509 | 22.092 |
| lightgbm (change) | local rice | 72 | 0.583 | 2.483 | 25.122 |
| lightgbm (change) | maize | 89 | 0.899 | 3.304 | 57.959 |
| lightgbm (change) | yam | 55 | 0.945 | 3.013 | 90.998 |

