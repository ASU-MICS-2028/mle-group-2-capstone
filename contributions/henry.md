# Contribution statement: Henry Kofi Brandoh

(About half a page, in your own words.)

- **What I built or analysed:** I was responsible for modelling and evaluation. I set up and
  compared seven models from four families (Ridge, Lasso and Huber; Random Forest and LightGBM;
  SARIMA; and a small MLP) against two simple baselines, last value and seasonal naive, for
  next-month price forecasting. I used an AI coding assistant (Claude in VS Code) to write much of
  the code under my direction, and I ran, checked and interpreted the results. I evaluated every
  model with expanding-window walk-forward validation over five 12-month test years before a sealed
  holdout, using MAE, RMSE and MASE. I also worked on the sell/hold rise warning, where a cut-off is
  chosen from past data to minimise the farmer's cost per bag.
- **Decisions I made or argued for:** I reported decision D-20: freezing LightGBM as the final model
  before scoring the holdout. I chose it because it had the lowest average error (MAE 0.357) and gave
  the best sell/hold result, saving about GHS 1.50-1.82 per bag compared with always selling, in all
  five test years. I argued that we must describe its price forecast as matching the last-value
  guess, not beating it, because the difference was only 0.001. I also supported predicting the
  percentage change instead of the raw price, because prices rose so much between 2006 and 2023.
- **What I can explain end to end without AI:** Why we test in time order (to avoid data leakage),
  why we kept all past years in training, why each test year is 12 months, why the holdout is used
  only once, what MAE, RMSE and MASE each measure, why LightGBM only matches last value, and how the
  sell/hold cut-off trades off the cost of a false hold against a missed rise.
- **What I found hardest / would change:** The hardest part was accepting that our best model barely
  beats a simple guess, and learning to present that honestly. I would resolve the suspect 2023
  prices (D-7) before scoring the holdout, since they fall inside it and weakened the warning's
  holdout result. I would also add outside data such as fuel prices and exchange rates, because the
  biggest price jumps come from shocks our data cannot see.
