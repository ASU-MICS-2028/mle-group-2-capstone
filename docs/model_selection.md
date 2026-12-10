# Model Selection Rationale, Feature Audit & Literature Grounding

Supports **LO1** (feature & leakage audit), **LO3** (core algorithm derivations), and **LO7**
(methodological grounding in peer-reviewed research).

## 1. Feature & Leakage Audit Table (LO1)

Decision point: end of origin month $t$, predicting wholesale price and $>10\%$ rise for month $t+1$.

| Raw Column | Available at month $t$? | Role | Justification |
|---|---|---|---|
| `date` | Yes (past months $\le t$) | Index / calendar | Derives `origin_month`, `target_month`, and known calendar `month` |
| `admin1` | Yes | Feature (`region`) | Static geography; paired with `month` for North/South seasonality |
| `market` | Yes | Series key | Identifies each crop-market time series |
| `commodity` | Yes | Feature (`crop`) | Filtered to 4 staples (`D-1`); paired with `month` for harvest calendars |
| `pricetype` | Yes | Filter (`Wholesale`) | Retail rows excluded (`D-1`) |
| `unit` | Yes | Harmonisation | Converted to `GHS/kg` (`D-6`); yam tuber rows flagged `kg_factor_assumed` |
| `price` | Past $\le t$ only; $t+1$ is target | Lagged features + Target | Shifted by $\ge 1$ month (`lag_1`, `lag_2`, `lag_12`, `roll_mean`, `roll_vol`); $t+1$ is `target_price` |
| `usdprice` | Past $\le t$ only | Exogenous ablation | Derives monthly `USD/GHS = price / usdprice` strictly lagged (`exogenous.py`) |
| `priceflag` | Past $\le t$ only | Audit flag (`source_method`) | Tracks 2019–2020 `actual -> aggregate` switch (`D-5`), never silently merged |
| `latitude`, `longitude` | Yes | Exogenous join | Static GPS coordinates used to fetch NASA POWER regional rainfall |
| `admin2`, `market_id`, `commodity_id`, `category`, `currency` | Yes | Dropped | Redundant identifiers or constant (`GHS`) |

## 2. Why These Models Were Chosen (LO7 — Literature Grounding)

1. **Naive baselines & MASE — Hyndman & Koehler (2006); Hyndman & Athanasopoulos (2021):**
   `last value` (random walk) and `seasonal naive` establish the scale-free floor (`MASE`), preventing misleading comparisons across crops with different price levels.
2. **Per-series SARIMA — Box & Jenkins (1970); Makridakis et al. (2018, M4 Competition):**
   Classical statistical benchmark using causal Kalman filtering to handle missing months (`is_gap`) without imputation.
3. **Ridge, Lasso & Huber — Hoerl & Kennard (1970); Tibshirani (1996); Huber (1964):**
   One-hot `crop x month` and `region x month` interactions create ~150+ correlated predictors. Ridge stabilises collinearity, Lasso performs sparse selection (best RMSE `0.711`), and Huber resists heavy-tailed price spikes (best linear MAE `0.372`).
4. **Pooled LightGBM (L1 loss) — Ke et al. (NeurIPS 2017); Makridakis et al. (2020, M5 Competition):**
   M5 showed pooled gradient-boosted trees beat per-series statistical models across related time series. Native `objective="mae"` targets the conditional median under heavy-tailed agricultural spikes, achieving #1 MAE (`0.357`) and #1 net profit (`+1.82 / +1.50 GHS/bag`, 5/5 folds).
5. **Small MLP Comparator — Grinsztajn, Oyallon & Varoquaux (NeurIPS 2022):**
   Demonstrated that tree ensembles outperform neural networks on tabular datasets under ~10k rows. Our benchmark reproduces this directly: `small mlp` (`MAE 0.418`, `+0.98 GHS/bag`) trails LightGBM.
6. **Out-of-fold Platt Calibration — Platt (1999); Niculescu-Mizil & Caruana (ICML 2005):**
   Tree ensembles produce miscalibrated probabilities, breaking Bayes-optimal cost thresholding ($p^* = C_{\text{FP}} / (C_{\text{FP}} + C_{\text{FN}})$). Inner-block Platt calibration + regularisation cut Random Forest `AUC_gap` by 69% and flipped it from `-0.33` loss to `+0.92 GHS/bag` gain.
7. **Split Conformal Prediction — Lei et al. (2018); Romano et al. (2019):**
   Provides distribution-free prediction intervals without Gaussian error assumptions, achieving 80.2% / 90.0% walk-forward coverage (`reports/intervals.md`).

## 3. Why Other Models Were Excluded
- **Deep sequence models (LSTM / Transformers):** Overfit on 124–209 monthly points per series with up to 37% gaps (Zeng et al., AAAI 2023) and violate the classical-ML-primary rule.
- **Prophet:** Fits per-series independently (no cross-market pooling) and struggles with abrupt regime switches (`D-5`, `D-7`).
- **Multiple redundant GBDTs (XGBoost + CatBoost + LightGBM):** Identical inductive bias inflates multiple-testing risk across 5 folds without adding a new model family.

## 4. Core Mathematical Derivations Included in the Report (LO3)
1. **Ridge Regression closed-form solution:** $\hat{\beta}_{\text{ridge}} = (X^\top X + \lambda I)^{-1} X^\top y$ derived by setting $\nabla_\beta \left(\|y - X\beta\|_2^2 + \lambda \|\beta\|_2^2\right) = 0$.
2. **Gradient-Boosted / Decision Tree split gain (LightGBM L1 / L2):** Greedy impurity/gain reduction $\mathcal{G} = \frac{1}{2}\left[\frac{G_L^2}{H_L+\lambda} + \frac{G_R^2}{H_R+\lambda} - \frac{(G_L+G_R)^2}{H_L+H_R+\lambda}\right] - \gamma$ and conditional-median leaf value for L1 loss.
3. **Bayes-optimal cost threshold:** Holding is preferred iff $\mathbb{E}[\text{Cost}(\text{Hold})] < \mathbb{E}[\text{Cost}(\text{Sell})] \iff (1-p)\,C_{\text{FP}} < p\,C_{\text{FN}} \iff p > \frac{C_{\text{FP}}}{C_{\text{FP}} + C_{\text{FN}}}$.

## 5. Irreducible Noise Floor, Augmentation & Framework Choice (Defence Q&A)
- **Why MAE is `0.357 GHS/kg` (and cannot reach `0.01 GHS/kg` without leakage):**
  By the bias–variance–noise decomposition $\mathbb{E}[(Y - \hat{f}(X))^2] = \text{Bias}^2 + \text{Variance} + \sigma^2_{\text{irreducible}}$, regularisation, stacking, and spatial hub features reduce variance and bias (lifting v2 ROC-AUC `0.643 -> 0.683` and high-cost net gain `+1.50 -> +2.07 GHS/bag`), but nothing can predict unobservable month-$t+1$ shocks (sudden fuel hikes, cedi swings, transport strikes, or weather damage). On 3–12 GHS/kg staples whose monthly prices swing by $\pm 15\%$–$25\%$ (`Log-MAE = 0.154`, real USD `MAE = 0.067 USD/kg`), `0.01 GHS/kg` (1 pesewa) 30 days ahead is below the economic noise floor.
- **Why synthetic data augmentation is rejected:**
  SMOTE or noise-jittered tabular series invent price dynamics that never occurred in Ghana and harm out-of-sample generalisation. Lowering the error floor further requires new real-world leading data (weekly Esoko/MoFA prices, NPA diesel prices, MoFA harvest forecasts).
- **Why lightweight `scikit-learn` MLP instead of PyTorch Lightning:**
  The course rule requires classical ML primary with a small neural network as comparator only. On 6,922 tabular rows (~1 MB), a regularised `(32, 16)` `sklearn` MLP reproduces the Grinsztajn et al. (2022) finding (`MAE 0.418`, `AUC 0.607` vs LightGBM `0.357` / `0.643`) in `< 1 s` on CPU without adding ~2.5 GB of deep-learning dependencies to CI.

