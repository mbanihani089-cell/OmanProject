# Replication package

[![DOI](https://zenodo.org/badge/github/1487643931.svg)](https://doi.org/10.5281/zenodo.25024671)

**Government Spending and Stock Market Development in Oman: The Moderating Role of Private-Sector Credit Allocation**

**Paper authors**

Ayman Al Shehab<sup>1</sup>, Rafat Al-Batayneh<sup>2</sup>, Mohammad Bani Hani<sup>3</sup> and Saed Adnan Mustafa<sup>4</sup>

1. College of Business, University of Buraimi, Al Buraimi, Oman (ayman@uob.edu.om)
2. College of Business, University of Buraimi, Al Buraimi, Oman (Rafat.m@uob.edu.om)
3. Independent Researcher, Amman, Jordan (mbanihani089@gmail.com, ORCID [0009-0000-6943-1253](https://orcid.org/0009-0000-6943-1253))
4. College of Business, University of Buraimi, Al Buraimi, Oman (dr.saedadnan@gmail.com)

Correspondence on the paper: dr.saedadnan@gmail.com and ayman@uob.edu.om

**Data and code**

The dataset and the code in this repository were compiled and written by Mohammad Bani Hani, who is the contact for all questions about the data and the replication: mbanihani089@gmail.com

This package is archived on Zenodo. To cite all versions, use https://doi.org/10.5281/zenodo.25024671 (always resolves to the latest release). Version 1.1, cited in the paper, is https://doi.org/10.5281/zenodo.25029678.

## Overview

This repository contains the data and Python code that reproduce every estimate, table and figure in the paper. The analysis uses annual data for Oman from 1990 to 2025 (estimation sample 1993 to 2025) and asks whether bank credit to the private sector moderates the relationship between government spending and stock market capitalization. One command, `python run_all.py`, runs the full analysis in about two minutes on a standard laptop and writes all tables and figures.

## Data availability statement

All data are public. Mohammad Bani Hani compiled them into a single annual dataset, `data/Oman_dataset_full_1990_2025.xlsx`, which is included in this repository. The workbook documents, for every variable, the source, the series code where one exists, the coverage and any value that was constructed or checked by hand (sheets `Sources`, `Verification`, `Flags` and `Notes`). `data/CODEBOOK.md` lists the variables used in the paper.

| Source | Variables | Access |
|---|---|---|
| World Bank, World Development Indicators (WDI) | Market capitalization, value traded, turnover, listed firms, private credit, GDP growth, trade, government consumption | https://data.worldbank.org, CC BY 4.0 |
| World Bank, Global Financial Development Database, via FRED | Private credit by deposit money banks (robustness) | https://fred.stlouisfed.org |
| IMF, via FRED | Brent crude oil price (POILBREUSDA) | https://fred.stlouisfed.org/series/POILBREUSDA |
| IMF general government expenditure, via countryeconomy.com | Government expenditure, % of GDP | https://countryeconomy.com/government/expenditure/oman |
| Central Bank of Oman (CBO) | Private credit level and its composition by borrower, 2015 to 2025; 2025 extension of private credit | CBO statistical bulletins and annual reports |
| National Centre for Statistics and Information (NCSI) | 2025 GDP and merchandise trade; 2023 and 2024 government consumption | https://www.ncsi.gov.om |
| Ministry of Finance, Oman | State final accounts (descriptive use) | https://www.mof.gov.om |

World Bank and FRED series were downloaded in December 2026. Some 2015 to 2025 CBO and Ministry of Finance figures were transcribed from official releases as reported in the press; the `Flags` sheet identifies each such value and how it was checked. Users who redistribute the data should cite the original sources listed above.

## Computational requirements

- Python 3.11 or later (results were produced with Python 3.13 on Linux)
- Packages listed in `requirements.txt` (exact versions used)
- No special hardware; total run time about 2 minutes; memory under 2 GB
- Random seeds are fixed in the code, so bootstrap and simulation results are reproduced exactly

Install and run:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

## Repository structure

```
run_all.py                     runs the five scripts below in order
code/estimate.py               descriptives, main moderation models, marginal effects, robustness, ADF tests, correlations
code/xai.py                    tree ensembles, leave-one-out validation, SHAP values and interaction values
code/extensions.py             diagnostics, threshold regression, 2SLS, quantile regressions, alternative dependent
                               variables, local projections, rolling windows, Johnson-Neyman region, block bootstrap
code/methods2.py               Zivot-Andrews tests, ARDL bounds test with simulated finite-sample critical values,
                               Engle-Granger and Phillips-Ouliaris tests, FMOLS/CCR/DOLS, Toda-Yamamoto causality,
                               small-sample inference (HC3, wild bootstrap), CUSUM and CUSUM-of-squares
code/appendix_composition.py   Appendix Table A4
code/*results.json             all estimates in machine-readable form (written by the scripts)
data/                          dataset (xlsx and csv) and codebook
tables/                        table bodies in LaTeX (written by the scripts)
figures/                       figures in PDF (written by the scripts)
```

The scripts must be run from the repository root, in the order above (`methods2.py` reads results saved by `extensions.py`). The outputs in `tables/`, `figures/` and `code/*results.json` are those reported in the paper, so a rerun can be compared with them directly.

## Tables and figures

| Paper | Content | Script | Output file(s) |
|---|---|---|---|
| Table 1 | Variable definitions and sources | text table | n/a |
| Table 2 | Descriptive statistics | estimate.py | tables/t02_descriptives.tex |
| Table 3 | Empirical strategy | text table | n/a |
| Table 4 | Main moderation models | estimate.py | tables/t03_main.tex |
| Table 5 | Marginal effects of spending | estimate.py | tables/t04_marginal.tex |
| Table 6 | Robustness checks | estimate.py | tables/t05_robust.tex |
| Table 7 | Causality tests and small-sample inference | methods2.py | tables/t16_ty.tex, tables/t17_inf.tex |
| Table 8 | Cointegration tests and long-run estimates | methods2.py | tables/t14_coint.tex, tables/t15_lr.tex |
| Table 9 | Specification diagnostics | extensions.py | tables/t08_diag.tex |
| Table 10 | Threshold regression and 2SLS | extensions.py | tables/t09_thr.tex, tables/t10_iv.tex |
| Table 11 | Quantile regressions and alternative measures | extensions.py | tables/t11_qr.tex, tables/t11_alt.tex |
| Table 12 | State-dependent local projections | extensions.py | tables/t12_lp.tex |
| Table 13 | Explainable machine learning | xai.py | tables/t07_xai_a.tex, t07_xai_b.tex, t07_xai_c.tex |
| Table A1 | Correlation matrix | estimate.py | tables/tA1_corr.tex |
| Table A2 | Augmented Dickey-Fuller tests | estimate.py | tables/tA2_adf.tex |
| Table A3 | Zivot-Andrews tests | methods2.py | tables/t13_za.tex |
| Table A4 | Composition of private credit | appendix_composition.py | tables/tA3_composition.tex |
| Figure 1 | Main series over time | estimate.py | figures/fig1_series.pdf |
| Figure 2 | Empirical strategy (diagram) | drawn in the manuscript | n/a |
| Figure 3 | Marginal effect of spending across credit | estimate.py | figures/fig2_marginal.pdf |
| Figure 4 | CUSUM and CUSUM of squares | methods2.py | figures/fig7_cusum.pdf |
| Figure 5 | Threshold likelihood ratio and rolling windows | extensions.py | figures/fig5_threshold_rolling.pdf |
| Figure 6 | Local projections | extensions.py | figures/fig6_lp.pdf |
| Figure 7 | SHAP summary | xai.py | figures/fig3_shap_summary.pdf |
| Figure 8 | SHAP dependence by credit regime | xai.py | figures/fig4_shap_dependence.pdf |

Numbers in the text that do not appear in a table (for example the Johnson-Neyman bounds, the block-bootstrap interval and the rolling-window estimates) are stored in `code/extensions_results.json` and `code/methods2_results.json`. `tables/t06_ardl_a.tex` and `t06_ardl_b.tex` hold an earlier ARDL(1,1,1,1,1) specification that the paper replaces with the lag order chosen by the Akaike criterion in Table 8; they are kept for transparency.

## Citation

When you use the data or code, please cite this replication package (Bani Hani, 2026, https://doi.org/10.5281/zenodo.25029678) and the paper by Al Shehab, Al-Batayneh, Bani Hani and Mustafa. `CITATION.cff` holds both entries in machine-readable form.

## License

Code: MIT License (see `LICENSE`). Data: the compiled dataset may be reused with attribution to this repository and to the original sources listed above, subject to those sources' own terms.
