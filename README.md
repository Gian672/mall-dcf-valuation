# Commercial Real-Estate Valuation: Acquisition of a Power Center (DCF in Python)

An institutional investor is evaluating the purchase of an operating power center in Lima Este: about 3,330 m² of GLA, two anchors and four smaller tenants. This repository contains:

- **`excel/mall_valuation_model.xlsx`**: the original financial model. It holds a 120-month projection by tenant with SBS credit haircuts, OpEx recoveries, re-leasing and downtime, an IGV module and a syndicated-debt schedule.
- **`valuation/`**: a Python rebuild of the valuation layer that **reconciles with the Excel model to the cent**. Tests compare every key output.
- New analysis added in Python: a fair-value sensitivity grid and the charts below.

> Academic case (Corporate Finance, Universidad del Pacífico, 2026). The companies, tenants and figures in the case are fictional.

## Key results

| | S/ millions |
|---|---:|
| NOI, 120 months (NOI/EGR = 91.3%) | 75.1 |
| PV of operating cash flows (8% annual, monthly compounding) | 50.91 |
| PV of terminal value (appraisal S/ 68.8M × CPI factor 1.300) | 41.43 |
| **DCF fair value at closing (30-Jun-2026)** | **92.34** |
| Agreed price (10% below fair value) | 83.10 |
| IGV tax credit on the building | 5.98 |

What the numbers show:

- **45% of the value comes from the exit in year 10.** The DCF is also 34% above the appraisal value, so the margin of safety against tangible value is thin.
- **A leveraged buyer has a refinancing problem.** Average coverage (DSCR) is 2.72x, but it drops to 0.04–0.15x in the balloon and bullet months (36, 48 and 60).
- **The best submarket for a new center depends on the investor.** A pure-return investor would build in Lima Este; an insurer, whose priorities are capital preservation, liability matching and liquidity, would build in Lima Oeste.

![Value bridge](figures/value_bridge.png)
![NOI by year](figures/noi_by_year.png)
![Sensitivity](figures/sensitivity.png)
![DSCR](figures/dscr.png)
![Submarkets](figures/submarket_ranking.png)

## Method

- **Monthly discounting:** r_m = (1 + 8%)^(1/12) − 1.
- **Owner cash flow:** NOI = EGR − net OpEx − CapEx reserve − re-leasing (TI and brokerage) − downtime.
- **Terminal value:** land plus building at appraisal, indexed by cumulative Lima CPI between Jul-2026 and Jun-2036.
- **IGV:** charged only on the building share (40% of the price). The tax credit is absorbed against the IGV debit on rents.
- **Submarket ranking:** six criteria scored with min-max normalization, under two weighting schemes (pure return vs. institutional).

## How to run

```bash
pip install -r requirements.txt
python scripts/extract_from_excel.py   # Excel -> data/*.csv
python scripts/run_valuation.py        # results and figures
pytest                                 # reconciliation tests against the Excel values
```

## Authors

- **Gianmarco Felix Rosales Loza**: Universidad del Pacífico, Economics
- **Juan Alexander Meza Hinojosa**: Universidad del Pacífico

The Excel model and the investment memo are our joint work. The Python reconciliation and sensitivity analysis extend it.

## License

MIT (code). The Excel model is shared for reference.
