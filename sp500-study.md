# S&P 500 · Does market breadth help?

**Group research · October–November 2026**

An equal-weighted ETF gives smaller constituents more influence than a market-cap-weighted fund. We tested whether the gap between their returns contained information about the next six trading sessions.

## Forecast design

We subtracted SPY’s 20-session adjusted return from RSP’s, scaled the predictor using training observations and fitted a ridge regression using 156 weeks of completed outcomes. We compared forecasts on 37 matched weekly dates against carrying forward the last available index close.

| November 2026 forecast | Value |
|---|---:|
| Last available close, 12 November | 7,592.40 |
| RSP minus SPY | +4.56 percentage points |
| Predicted six-session return | −0.389% |
| Forecast for 20 November | 7,562.87 |

The fitted coefficient was negative, so the positive spread lowered the forecast. These figures describe the prediction. They do not measure its accuracy.

## Why 19 wins were insufficient

The model beat the unchanged-price forecast on 19 of 37 dates, yet its average score was lower. Counting wins gives a small improvement the same weight as a large one. I would retain the simple benchmark and test the predictor on fresh dates before relying on it.

Sector weights and rebalancing also affect the ETF spread. The factor search was exploratory, so the comparison may overstate performance on new data.
