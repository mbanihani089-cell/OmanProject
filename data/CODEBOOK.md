# Codebook

All variables are annual, 1990 to 2025, one row per year. The workbook `Oman_dataset_full_1990_2025.xlsx` holds the data (sheet `Annual_Data`) together with sheets documenting sources (`Sources`), coverage (`Coverage`), cross-source checks (`Verification`), constructed or flagged values (`Flags`) and notes (`Notes`). `Oman_annual_1990_2025.csv` is a plain-text copy of `Annual_Data`.

## Variables used in the paper

| Paper name | Column | Definition | Source |
|---|---|---|---|
| MCAP | `MCAP_GDP_WDI` | Market capitalization of listed domestic companies, % of GDP (2002 and 2003 missing; interpolated in the code where noted) | World Bank WDI |
| GOV | `GOVEXP_GDP_IMF` | General government total expenditure, % of GDP | IMF, via countryeconomy.com |
| GOVC | `GOVCONS_GDP_WDI` | General government final consumption expenditure, % of GDP | World Bank WDI; NCSI for 2023 and 2024 |
| CREDIT | `CREDIT_EXT` | Domestic credit to the private sector by banks, % of GDP (WDI to 2024; 2025 extended with CBO credit and NCSI GDP, see `Flags`) | World Bank WDI; CBO; NCSI |
| CREDIT (GFDD) | `PRIVCRED_GDP_GFDD` | Private credit by deposit money banks, % of GDP (robustness) | World Bank GFDD via FRED |
| LNOIL | log of `BRENT_USD` | Brent crude oil price, annual average, US$ per barrel | IMF via FRED (POILBREUSDA) |
| GROWTH | `GDP_GROWTH_WDI` | Real GDP growth, % | World Bank WDI |
| TRADE | `TRADE_EXT` | Trade (exports plus imports), % of GDP (WDI to 2024; 2025 extended with NCSI merchandise trade, see `Flags`) | World Bank WDI; NCSI |
| INFLATION | `INFLATION` | Consumer price inflation, % | World Bank via FRED |
| COVID | `COVID` | Dummy equal to 1 in 2020 and 2021 | Constructed |
| VT | `VALTRADED_GDP_WDI` | Value of stocks traded, % of GDP | World Bank WDI |
| TURNOVER | `TURNOVER_WDI` | Stocks traded, turnover ratio, % | World Bank WDI |
| ln listed firms | log of `LISTED_FIRMS` | Number of listed domestic companies | World Bank WDI |
| Credit composition | `CBO_PrivCredit_OMRbn`, `CA_*_SHARE` | Private credit (RO bn) and its shares by borrower: non-financial corporations, households, financial corporations, other | Central Bank of Oman statistical bulletins |

## Source table (from the `Sources` sheet)

| Variable | Definition | Source | Coverage |
|---|---|---|---|
| MCAP_GDP_WDI | Market cap of listed domestic companies, % GDP | World Bank WDI (WFE), via Our World in Data | 1993–2025 |
| MCAP_GDP_GFDD / VALTRADED_GDP_GFDD / TURNOVER_GFDD | Stock market depth and liquidity | World Bank GFDD via FRED (DDDM01, DDDM02, DDEM01 OMA156NWDB) | 1993–2020 |
| MSX_TotalMarketValue_OMRbn | Total market value of all listed securities incl. bonds and closed companies | MSX / CMA annual reports as reported by Oman Observer, Times of Oman, QNA, Zawya | 2018–2025 |
| MSX_TradingValue_OMRmn | Annual trading value, all securities | MSX figures as reported by Times of Oman, Oman Observer, Zawya | 2020–2025 |
| GOVEXP_GDP_IMF | General government expenditure, % GDP | IMF (via countryeconomy.com) | 1990–2025 |
| MOF_TotalSpending / Current / Development | Actual public spending, State final accounts (RO mn) | CBO Policy Paper 1/2023 (2013–2021); MoF final accounts as reported by ONA/Times of Oman/Khaleej Times (2022–2025) | 2013–2025 |
| GOVCONS_GDP_WDI | General government final consumption, % GDP | World Bank WDI NE.CON.GOVT.CD via IndexMundi; 2023–24 NCSI | 1990–2020, 2023–24 |
| PRIVCRED_GDP_GFDD | Private credit by deposit money banks, % GDP | World Bank GFDD via FRED (DDDI01OMA156NWDB) | 1990–2019 |
| CBO_PrivCredit_OMRbn | Credit to private sector, conventional + Islamic banks, end-December (RO bn) | CBO monthly statistical bulletins as reported by Times of Oman, Oman Observer, Muscat Daily, Zawya; CBO FSR | 2015–2025 |
| CA_NFC / HH / FIN / OTHER_SHARE | Allocation of private credit by borrower sector (% of total) | CBO monthly statistical bulletins (same news sources) | 2015–2025 |
| GDP_USD_bn | GDP, current US$ | World Bank via FRED (MKTGDPOMA646NWDB); OMR = US$ × 0.3845 (fixed peg) | 1990–2025 |
| INFLATION | CPI inflation, % | World Bank via FRED (FPCPITOTLZGOMN) | 2001–2025 |
| BRENT_USD | Brent crude annual average | IMF via FRED (POILBREUSDA) | 1992–2025 |
| VALTRADED_GDP_WDI / TURNOVER_WDI / LISTED_FIRMS | Stocks traded % GDP; turnover ratio; number of listed domestic companies | World Bank WDI API (CM.MKT.TRAD.GD.ZS, CM.MKT.TRNR, CM.MKT.LDOM.NO), user file retrieved 2 Dec 2026 | 1993–2025 / –2022 / –2025 |
| PRIVCRED_BANKS_WDI | Domestic credit to private sector by banks, % GDP (FS.AST.PRVT.GD.ZS) | World Bank WDI API, user file | 1990–2024 |
| PRIVCRED_TOTAL_WDI | Domestic credit to private sector, % GDP (FD.AST.PRVT.GD.ZS) | World Bank WDI API, user file | 1990–2024 |
| GOVCONS_GDP_WDI | General government final consumption, % GDP (NE.CON.GOVT.ZS), replacing the earlier mixed-vintage calculation | World Bank WDI API, user file | 1990–2024 |
| GDP_GROWTH_WDI / TRADE_GDP | Real GDP growth (NY.GDP.MKTP.KD.ZG); trade openness (NE.TRD.GNFS.ZS) | World Bank WDI API, user file | 1990–2025 / 1990–2024 |
