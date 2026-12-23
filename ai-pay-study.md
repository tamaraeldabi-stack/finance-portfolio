# AI exposure and occupational pay

**How much of the pay gap survives adjustment for occupational differences?**

I matched 667 US occupations by occupation code using the [AIOE research data](https://github.com/AIOE-Data/AIOE). Each estimate below measures the difference in mean pay associated with a one-standard-deviation increase in language-model exposure.

| Controls | Estimated difference | 95% confidence interval |
|---|---:|---:|
| None | +25.35% | +22.19% to +28.60% |
| Education requirements | −0.07% | −3.31% to +3.28% |
| Education and occupational group | +4.52% | −0.70% to +10.02% |

Education requirements explain much of the raw association. After both adjustments, the interval includes zero. Using median pay instead gives a similar estimate of +4.01%.

The wage data are from 2021, before widespread generative AI adoption. Exposure measures task overlap. These estimates cannot establish whether AI changed wages or displaced workers.

[Python analysis](ai-pay-analysis.py) · [Regression estimates](ai-pay-regression_results.csv) · [Source manifest](ai-pay-data_manifest.json)
