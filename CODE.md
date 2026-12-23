# Running the finance projects

Use Python 3.12 and install the [dependencies](requirements.txt) in a virtual environment. The market study was a group project. Its original modelling files are included here for private review. The standalone demonstration and automated checks were added for this portfolio.

## S&P 500

Run `python sp500-analysis.py` for a deterministic **synthetic demonstration**. Its scores differ from the historical results. Run `python -m unittest test_sp500.py` for the timing and data-quality checks.

For historical evaluation, use `python sp500-analysis.py --panel path/to/expanded.csv`. Each weekly row needs an origin timestamp, baseline and actual index levels, the 20-session adjusted RSP return less the adjusted SPY return in decimal units, and availability timestamps. Use the following header and UTC timestamps.

```text
origin,baseline,actual,x_equal_weight_relative_20,available_equal_weight_relative_20,baseline_available_at,target_available_at
```

Only completed outcomes within the prior 156 calendar weeks enter each fit. The slope uses a ridge penalty of one. A one percentage point absolute error costs five points from a maximum of 50, with a floor of zero.

| Historical check | Result |
|---|---:|
| Forecasts matching the archived ETF spread model within 0.00000001 index points | 37 of 37 |
| Strict wins over unchanged price | 19 of 37 |
| Mean model score | 41.995 |
| Mean unchanged-price score | 42.153 |

The archived comparison ends on 6 November 2026. It does not verify the subsequent 20 November forecast. See the [study](sp500-study.md) for that separate prediction.

### Original group code

[Panel construction](build_panels.py) computes factors from source files. [Backtesting](backtest.py) supplies model fitting and scoring for the [evaluation script](review_last_year.py). The [offline verification script](reproduce_single_factors.py) expects the original evidence directory beside it, including CURRENT_SNAPSHOT.json, source manifest, market files, panels and reference forecasts. Its base path has been adjusted for this repository. The [verification record](sp500-verification.json) reports the run on the original archive. Market data and private submission files are excluded.

## Invoice tokenisation

Run `pnpm install --frozen-lockfile` with Node.js and pnpm installed, then `node run_tests.cjs`. The [JavaScript harness](run_tests.cjs) compiles [InvoiceClaim.sol](InvoiceClaim.sol) and starts a temporary Ganache chain. No wallet, funds or network credentials are needed. Reports are written under results/tokenisation. See [15 test outcomes](tokenisation-tests.json) and the [case study](tokenisation-study.md). The harness simulates approval roles and replays fixed agent proposals. It does not deploy to a public chain.

## Independent Python studies

Run `python inflation-analysis.py` and `python ai-pay-analysis.py` to fetch public inputs and regenerate estimates. See [inflation](inflation-study.md) and [occupational pay](ai-pay-study.md) for definitions and interpretation.
