# Forecasting monthly US inflation

**The selected model reduced forecast error by 7.48% over 60 test months.**

I used [seasonally adjusted US CPI](https://fred.stlouisfed.org/series/CPIAUCSL) from January 1990 to December 2024. Monthly inflation is 100 times the change in log CPI. For each forecast I fitted the models using only observations before the target month.

## Selecting a model

The AR(1) model had the lowest root mean squared error in 2015–19. I kept that choice for the 2020–24 test, including the pandemic shock.

| Model | Test RMSE in percentage points |
|---|---:|
| Historical mean | 0.358 |
| Previous month | 0.315 |
| **AR(1) · selected** | **0.291** |
| AR(2) | 0.295 |
| ARMA(1,1) | 0.288 |

ARMA(1,1) narrowly won the test period. Choosing it after seeing these results would use information unavailable at selection time. The AR(1) residuals still show serial correlation, and revised CPI data cannot recreate the information available on each release date.

[Python analysis](inflation-analysis.py) · [Full comparison](inflation-model_comparison.csv) · [Source manifest](inflation-data_manifest.json)
