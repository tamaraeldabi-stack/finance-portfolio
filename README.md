# Tamara Eldabi · Finance research

MSc Banking and Digital Finance, University College London

I study how financial decisions change when you switch benchmarks, account for differences between occupations or give software limited authority over a transaction.

| Research question | Key result | Materials |
|---|---|---|
| [Can ETF returns help forecast the S&P 500?](sp500-study.md) | The model won 19 of 37 weekly comparisons but scored lower on average. | [Python model](sp500-analysis.py) · [Verification](sp500-verification.json) |
| [Can a simple model improve US inflation forecasts?](inflation-study.md) | AR(1) reduced forecast error by 7.48% against the previous month's inflation rate. | Python and results |
| [Do occupations with greater AI exposure pay more?](ai-pay-study.md) | A 25.35% pay gap fell to 4.52% after adjusting for education and occupational group. | Python and results |
| [How can an issuer control invoice-backed tokens?](tokenisation-study.md) | A simulated redemption reduced outstanding claims from 4,000 to 3,000. | [Solidity](InvoiceClaim.sol) · [JavaScript tests](run_tests.cjs) |

## Code and verification

[Run all four projects](CODE.md) · [S&P 500 tests](test_sp500.py) · [Tokenisation results](tokenisation-tests.json)

The original group backtest reproduced 1,147 historical forecasts. The standalone ETF model matched 37 archived predictions. All 15 local tokenisation checks passed.

## Reproduce the independent analyses

Use Python 3.12 in a virtual environment. Run these commands from the repository root.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python ai-pay-analysis.py
python inflation-analysis.py
```

Each script downloads public inputs to its own raw folder and writes results locally. The summary tables capture the original runs. Later data revisions can change estimates. Compare the file hashes in each data manifest when checking results.

The two Python studies are independent extensions of earlier research. I used AI assistance extensively for programming and analysis. This private portfolio includes group research code and a local prototype. Raw market files and assessed reports are excluded.
