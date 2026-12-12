# Results for the thesis

*What Did the Market Expect? A Reverse DCF Study of Market-Implied Growth in Swedish Large-Cap Firms, 2009–2020* (Bardia Ghahremani, Sam Honarvar and Ulf Rehnström). Generated 2026-12-12 directly from the result files; no number is typed by hand. Medians describe the typical firm; all tests concern means (stated next to each p-value). Clustered standard errors are two-way (firm and year) with a t-distribution with G − 1 = 11 degrees of freedom (Cameron & Miller, 2015). Newey–West uses 4 lags on the 12 yearly medians (overlapping five-year windows). Significance level 0.05.

## Samples

- **Main sample, point-in-time:** every firm with a primary listing on Nasdaq Stockholm Large Cap at each 31 December 2009–2020 (Nasdaq's official lists), including later delisted or acquired firms, same exclusions as before. 70 firms, 514 firm-years, 439 with a unique solution, 430 with realized growth.
- **Comparison, current constituents:** the 45 firms listed on Large Cap today and since 2004. 540 firm-years, 455 with a unique solution, 451 with realized growth.

## RQ1. Market-implied versus realized revenue growth

- **Point-in-time (main)** (430 firm-years with both a solution and realized growth): median implied growth +3.9%, median realized five-year growth +5.5%, median gap −2.2% (descriptive, not tested). Tests of means: mean gap over all firm-years −1.3%, p = 0.316 (two-way clustered, t(11)); mean of the 12 yearly medians −1.4%, p = 0.147 (t-test on yearly medians) and p = 0.025 (Newey–West, 4 lags).
- **Current constituents (comparison)** (451 firm-years with both a solution and realized growth): median implied growth +3.4%, median realized five-year growth +6.5%, median gap −2.9% (descriptive, not tested). Tests of means: mean gap over all firm-years −1.6%, p = 0.272 (two-way clustered, t(11)); mean of the 12 yearly medians −3.1%, p = 0.011 (t-test on yearly medians) and p = 0.002 (Newey–West, 4 lags).

Figure: `5_uppsats/figurer/fig1_gap_by_year.png` (gap by year), Figure: `5_uppsats/figurer/fig2_implied_vs_realized.png` (implied and realized growth by year).

## RQ2. Differences between periods

**Point-in-time (main)**

| Period | Firm-years | Median gap | Mean gap | Mean of yearly medians | p, clustered t(11) | p, Newey–West (4 lags) | p, t-test on yearly medians |
|---|---|---|---|---|---|---|---|
| 2009–2011 (post-crisis) | 79 | −1.2% | +1.2% | −0.4% | 0.651 | n/a | 0.868 |
| 2012–2019 (low interest rates) | 303 | −2.9% | −2.3% | −2.3% | 0.101 | n/a | 0.061 |
| 2020 (covid) | 48 | +2.5% | +1.3% | +2.5% | n/a | n/a | n/a |
| All years 2009–2020 | 430 | −2.2% | −1.3% | −1.4% | 0.316 | 0.025 | 0.147 |

Post-crisis minus low-rate period, difference in mean of yearly medians: +1.9% (p = 0.446, Welch t-test on yearly medians). 2020 is a single year and cannot be tested; Newey–West is only computed for the full period.

**Current constituents (comparison)**

| Period | Firm-years | Median gap | Mean gap | Mean of yearly medians | p, clustered t(11) | p, Newey–West (4 lags) | p, t-test on yearly medians |
|---|---|---|---|---|---|---|---|
| 2009–2011 (post-crisis) | 109 | −4.7% | −2.8% | −4.1% | 0.293 | n/a | 0.231 |
| 2012–2019 (low interest rates) | 306 | −2.9% | −1.7% | −3.3% | 0.255 | n/a | 0.023 |
| 2020 (covid) | 36 | +1.7% | +3.1% | +1.7% | n/a | n/a | n/a |
| All years 2009–2020 | 451 | −2.9% | −1.6% | −3.1% | 0.272 | 0.002 | 0.011 |

Post-crisis minus low-rate period, difference in mean of yearly medians: −0.9% (p = 0.769, Welch t-test on yearly medians). 2020 is a single year and cannot be tested; Newey–West is only computed for the full period.

Regression model (1), point-in-time, mean gap relative to the low-rate period: post-crisis dummy +3.5% (p = 0.233), covid dummy +3.6% (single year, not interpretable). Figure: `5_uppsats/figurer/fig1_gap_by_year.png`.

## RQ3. Survivorship bias and the cost of capital

### Sample comparison

| Sample / group | Firms | Firm-years with a solution | Median gap | Mean gap | p, clustered t(11) | p, Newey–West (4 lags) |
|---|---|---|---|---|---|---|
| Point-in-time (main) | 70 | 439 | −2.2% | −1.3% | 0.316 | 0.025 |
| Current constituents | 45 | 455 | −2.9% | −1.6% | 0.272 | 0.002 |
| Point-in-time excluding firms that disappear within five years | 65 | 411 | −1.9% | −1.0% | 0.424 | 0.038 |
| In both samples (point-in-time values) | 36 | 278 | −1.0% | +0.3% | 0.819 | 0.046 |
| In both samples (current-constituent values) | 36 | 278 | −1.0% | +0.4% | 0.747 | 0.065 |
| Only in point-in-time | 34 | 161 | −3.9% | −4.2% | 0.022 | 0.062 |
| Only in current constituents | 22 | 177 | −6.7% | −4.9% | 0.035 | < 0.001 |

Gap statistics use the firm-years that also have realized growth. The comparison between samples is descriptive; the tests of a difference are the dummy regressions below.

Figure: `5_uppsats/figurer/fig3_samples.png`.

### Test of the difference between groups (dummy, clustered t(11))

- Current constituents, entered Large Cap after 2009 minus already Large Cap, Nasdaq list 4 Dec 2009 (main definition): difference in mean gap −5.4% (p = 0.009); medians −5.4% versus −0.6%; 451 firm-years, 22 firms in the group.
- Current constituents, entered Large Cap after 2009 minus already Large Cap, EUR 1bn market cap 31 Dec 2009 (robustness): difference in mean gap −5.3% (p = 0.012); medians −6.2% versus −0.9%; 451 firm-years, 20 firms in the group.
- Current constituents, entered Large Cap after 2009 minus already Large Cap, EUR 1bn market cap 31 Dec 2008 (robustness): difference in mean gap −3.9% (p = 0.039); medians −4.6% versus −0.9%; 451 firm-years, 29 firms in the group.
- Point-in-time, firms that disappear within five years minus others: difference in mean gap −5.0% (p = 0.041); medians −6.1% versus −1.9%; 10 firms.

### Cost of capital

- 2% floor on the risk-free rate (point-in-time): 2009–2011 (post-crisis) median −0.8%; 2012–2019 (low interest rates) median −0.0%; 2020 (covid) median +5.1%; All years 2009–2020 median +0.5%.
- Fixed 6% market risk premium (point-in-time): 2009–2011 (post-crisis) median +2.4%; 2012–2019 (low interest rates) median −3.7%; 2020 (covid) median −1.2%; All years 2009–2020 median −2.4%.

Figure: `5_uppsats/figurer/fig4_sensitivity.png`.

## RQ4. Extrapolation of historical growth

Point-in-time sample. Extrapolation implies a positive difference b_implied − b_realized (the gap row).

| Dependent variable | Fixed effects | Coefficient on historical 5-year growth | 95% CI | p, clustered t(11) | Firm-years |
|---|---|---|---|---|---|
| Implied growth | year | −0.065 | −0.133 to 0.003 | 0.059 | 399 |
| Realized five-year growth | year | 0.041 | −0.150 to 0.232 | 0.645 | 399 |
| Gap (implied − realized) = b_implied − b_realized | year | −0.106 | −0.242 to 0.030 | 0.113 | 399 |
| Implied growth | year and firm (robustness) | −0.426 | −0.765 to −0.086 | 0.019 | 399 |
| Realized five-year growth | year and firm (robustness) | −0.229 | −0.401 to −0.057 | 0.014 | 399 |
| Gap (implied − realized) = b_implied − b_realized | year and firm (robustness) | −0.197 | −0.610 to 0.216 | 0.317 | 399 |

## Terminal value share of enterprise value

Point-in-time: median 63% of enterprise value comes from the terminal value (mean 91%; the mean is pulled up by firm-years with negative explicit-period cash flow). By year: 2009: 57%, 2010: 60%, 2011: 60%, 2012: 58%, 2013: 59%, 2014: 67%, 2015: 69%, 2016: 64%, 2017: 63%, 2018: 60%, 2019: 62%, 2020: 66%.

With ROIC = WACC in the terminal period, TV = NOPAT(N+1)/WACC, so terminal growth only enters through the factor (1 + g) in NOPAT(N+1). Terminal growth of 1% and 3% instead of 2% changes median implied growth on the same firm-years by +0.09% and −0.09%. With the firm's historical return on new capital as terminal ROIC, terminal growth matters (robustness table).

## Firm-years without a solution

Point-in-time: unique solution: 439; market value above what the model can produce (growth > +100%): 38; two solutions: 12; dividend or buyback ambiguous in the annual report (dropped): 11; cost of capital too close to terminal growth: 9; non-positive operating margin: 3; share count ambiguous in the annual report (dropped): 2.

Firm-years above the model's upper bound have a median operating margin of 4.6% (versus 11.8% with a solution) and in 100% of them the return on new capital is below WACC. Dropping them removes the most optimistic expectations and biases the gap towards pessimism.
Setting them to the upper bound (+100%) moves the median gap from −2.2% to −1.2% (466 firm-years).

## Robustness table (point-in-time)

| Specification | Firm-years | Median gap | Mean gap | 2009–2011 | 2012–2019 | 2020 | p, clustered t(11) | p, Newey–West (4 lags) |
|---|---|---|---|---|---|---|---|---|
| Base case | 430 | −2.2% | −1.3% | −1.2% | −2.9% | +2.5% | 0.316 | 0.025 |
| Excluding group B (structural events ≥ 20% of revenue) | 296 | −2.2% | −0.7% | −2.3% | −2.5% | +2.8% | 0.576 | < 0.001 |
| Scania and ICA with realized growth after delisting | 431 | −2.2% | −1.3% | −1.2% | −2.9% | +2.5% | 0.308 | 0.019 |
| 2% floor on risk-free rate | 431 | +0.5% | +0.8% | −0.8% | −0.0% | +5.1% | 0.486 | 0.453 |
| Fixed 6% risk premium | 424 | −2.4% | −2.0% | +2.4% | −3.7% | −1.2% | 0.151 | 0.282 |
| 5-year forecast horizon | 428 | +0.4% | +3.0% | +0.1% | +0.1% | +10.3% | 0.143 | 0.295 |
| Terminal growth 1% | 438 | −2.2% | −1.6% | −1.2% | −2.9% | +1.8% | 0.234 | 0.016 |
| Terminal growth 3% | 414 | −2.0% | −1.2% | −1.3% | −2.5% | +2.8% | 0.326 | 0.023 |
| Historical ROIC in terminal value | 427 | −4.8% | −4.2% | −3.6% | −5.5% | +0.4% | 0.006 | < 0.001 |
| Historical ROIC, terminal growth 1% | 437 | −3.4% | −2.8% | −2.4% | −4.1% | +0.9% | 0.056 | < 0.001 |
| Historical ROIC, terminal growth 3% | 410 | −5.8% | −5.8% | −4.6% | −7.0% | −0.4% | < 0.001 | < 0.001 |
| Realized inflation replaced by 2% target | 430 | −2.0% | −1.3% | −2.4% | −2.5% | +5.0% | 0.305 | 0.020 |
| Excluding firms that disappear within five years | 409 | −1.9% | −1.0% | −1.0% | −2.7% | +2.8% |  |  |
| Excluding very large events (> 50%) | 422 | −2.2% | −1.0% | −1.3% | −2.7% | +2.8% |  |  |
| Excluding both | 401 | −1.8% | −0.8% | −1.2% | −2.5% | +2.9% |  |  |
| Excluding firm-years with too short history | 418 | −2.0% | −1.2% | −1.2% | −2.5% | +2.5% |  |  |
| Firm-years above the model's upper bound set to +100% | 466 | −1.2% | +6.2% | −0.6% | −2.0% | +4.4% |  |  |

Figure: `5_uppsats/figurer/fig4_sensitivity.png`. Newey–West lag choice (point-in-time, base case): 4 lags p = 0.025, 2 lags p = 0.051, 3 lags p = 0.032, 5 lags p = 0.019, 6 lags p = 0.012.

## Portfolio test, persistence and residuals

- Portfolios sorted on implied growth minus the analyst forecast (information known at year-end), most underestimated minus most overestimated: annual CAPM alpha −3.2% (95% CI −9.3% to +2.9%, p = 0.303, Newey–West), equal to −53% of the average annual market risk premium (6.0%). Figure: `5_uppsats/figurer/fig6_portfolios.png`.
- Persistence (AR(1), clustered): gap slope 0.54 (p < 0.001), implied growth slope 0.43 (p = 0.006). Figure: `5_uppsats/figurer/fig7_persistence.png`.
- Residual analysis of regression model (3): Figure: `5_uppsats/figurer/fig5_residuals.png`.
