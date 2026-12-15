"""Valuation layer of the Mall Grupo UP case.

Inputs are the monthly operating projection exported from the Excel model
(data/monthly_projection.csv) and the institutional inputs (data/inputs.csv).
Everything downstream (DCF value, transaction result, IGV credit, debt-service
coverage, submarket ranking, sensitivities) is recomputed here.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"


def load_projection() -> pd.DataFrame:
    return pd.read_csv(DATA / "monthly_projection.csv")


def load_inputs() -> dict:
    return pd.read_csv(DATA / "inputs.csv", index_col=0)["value"].to_dict()


def monthly_rate(annual: float) -> float:
    """Compound equivalent monthly rate: (1 + r)^(1/12) - 1."""
    return (1 + annual) ** (1 / 12) - 1


@dataclass
class DCFResult:
    pv_operating: float
    terminal_value: float
    pv_terminal: float

    @property
    def value(self) -> float:
        return self.pv_operating + self.pv_terminal

    @property
    def terminal_share(self) -> float:
        return self.pv_terminal / self.value


def dcf(noi: np.ndarray, appraisal_value: float, cpi_factor: float, annual_rate: float) -> DCFResult:
    """Value at closing: monthly owner cash flows (t = 1..T) plus the asset sold at
    month T for its appraisal value indexed by cumulative CPI."""
    noi = np.asarray(noi, dtype=float)
    t = np.arange(1, len(noi) + 1)
    disc = (1 + monthly_rate(annual_rate)) ** -t
    tv = appraisal_value * cpi_factor
    return DCFResult(pv_operating=float(noi @ disc), terminal_value=tv, pv_terminal=float(tv * disc[-1]))


def base_case() -> DCFResult:
    df, inp = load_projection(), load_inputs()
    appraisal = inp["land_value"] + inp["building_value"]
    return dcf(df["noi"].values[1:], appraisal, inp["cpi_factor_2026_2036"], inp["discount_rate_annual"])


def transaction(value: float, discount: float = 0.10, igv: float = 0.18,
                building_share: float = 0.40, portfolio_billing: float = 7_000_000.0,
                mall_rent_month: float | None = None) -> dict:
    """Purchase at a discount to fair value; IGV applies only to the building and
    the tax credit is absorbed by the IGV debit of the insurer's rent billing."""
    price = value * (1 - discount)
    credit = price * building_share * igv
    out = dict(price=price, gain=value - price, gain_on_price=(value - price) / price, igv_credit=credit)
    if mall_rent_month is not None:
        debit = (portfolio_billing + mall_rent_month) * igv
        out.update(monthly_igv_debit=debit, months_to_absorb_credit=credit / debit)
    return out


def dscr_stats(df: pd.DataFrame, months: int = 72) -> dict:
    d = df.iloc[1:months + 1]
    dscr = d["noi"] / d["debt_service"]
    return dict(mean=float(dscr.mean()), min=float(dscr.min()), months_below_1=int((dscr < 1).sum()),
                worst_months=[int(x) for x in d.loc[dscr < 1, "t"]])


def irr(cash_flows: np.ndarray) -> float:
    """Periodic IRR by bisection (cash flows with one sign change)."""
    cf = np.asarray(cash_flows, dtype=float)
    t = np.arange(len(cf))
    lo, hi = -0.99, 1.0
    f = lambda r: np.sum(cf / (1 + r) ** t)  # noqa: E731
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def submarket_ranking(sub: pd.DataFrame | None = None) -> pd.DataFrame:
    """Min-max scored multi-criteria ranking under two weighting schemes."""
    sub = sub if sub is not None else pd.read_csv(DATA / "submarkets.csv")
    mm = lambda s: (s - s.min()) / (s.max() - s.min())  # noqa: E731
    scores = pd.DataFrame({
        "population": mm(sub["population_m"]),
        "nse": mm(sub["nse_score"]),
        "penetration": 1 - mm(sub["gla_per_capita"]),       # less GLA per capita = better
        "competition": 1 - mm(sub["competing_assets"]),     # fewer competing assets = better
        "growth": mm(sub["pop_growth"]),
        "cap_return": mm(sub["cap_rate_mid"]),              # higher entry yield
        "cap_quality": 1 - mm(sub["cap_rate_mid"]),         # lower cap rate = deeper, more liquid
    })
    w_return = [0.15, 0.10, 0.25, 0.15, 0.10, 0.25, 0.00]
    w_inst = [0.15, 0.25, 0.20, 0.10, 0.10, 0.00, 0.20]
    out = pd.DataFrame({"submarket": sub["submarket"],
                        "score_return": scores.values @ w_return,
                        "score_institutional": scores.values @ w_inst})
    out["rank_return"] = out["score_return"].rank(ascending=False).astype(int)
    out["rank_institutional"] = out["score_institutional"].rank(ascending=False).astype(int)
    return out


def sensitivity(rates: np.ndarray, exit_shocks: np.ndarray) -> pd.DataFrame:
    """Fair value (S/ millions) for discount rates x changes in the exit value."""
    df, inp = load_projection(), load_inputs()
    appraisal = inp["land_value"] + inp["building_value"]
    noi = df["noi"].values[1:]
    grid = [[dcf(noi, appraisal * (1 + e), inp["cpi_factor_2026_2036"], r).value / 1e6 for e in exit_shocks]
            for r in rates]
    return pd.DataFrame(grid, index=[f"{r:.1%}" for r in rates], columns=[f"{e:+.0%}" for e in exit_shocks])
