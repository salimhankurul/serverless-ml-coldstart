# RQ4: predicting cold-start time from the configuration

Grouped 5-fold cross-validation, 2,160 cold starts in 48 configurations (groups); features: memory, architecture, packaging, model size, package size; target log cold-start time; errors on the ms scale.

| Predictor | MAE (ms) | MAPE (%) |
|---|---:|---:|
| mean-only baseline | 303.4 | 30.9 |
| per-model mean baseline | 195.5 | 20.4 |
| linear regression | 164.8 | 17.2 |
| random forest | 59.4 | 6.5 |
