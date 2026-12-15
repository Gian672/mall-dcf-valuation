"""Recompute the valuation, print a summary and save the figures."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from valuation import model  # noqa: E402

FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"figure.dpi": 130, "axes.spines.top": False, "axes.spines.right": False,
                     "font.size": 9})
NAVY, TEAL, ORANGE, GREY, RED = "#1f3b5c", "#2a9d8f", "#e76f51", "#8d99ae", "#c0392b"
M = 1e6


def main() -> None:
    df, inp = model.load_projection(), model.load_inputs()
    res = model.base_case()
    rent_y1 = (df["rent_anchors"] + df["rent_minors"]).iloc[1:13].mean()
    tx = model.transaction(res.value, mall_rent_month=None)
    dscr = model.dscr_stats(df)
    ops = df.iloc[1:]

    print("=== Operating projection (120 months, S/ millions, ex-VAT) ===")
    print(f"Net rents after SBS haircuts  {(ops.rent_anchors + ops.rent_minors).sum() / M:8.1f}")
    print(f"Other mall income             {ops.other_income.sum() / M:8.1f}")
    print(f"Effective gross revenue (EGR) {ops.egr.sum() / M:8.1f}")
    print(f"NOI                           {ops.noi.sum() / M:8.1f}   (NOI/EGR = {ops.noi.sum() / ops.egr.sum():.1%})")
    print("\n=== DCF at closing (30-Jun-2026), 8% annual ===")
    print(f"PV operating cash flows       {res.pv_operating / M:8.2f}  ({1 - res.terminal_share:.1%})")
    print(f"Terminal value (Jun-2036)     {res.terminal_value / M:8.2f}  = S/68.8M x CPI factor {inp['cpi_factor_2026_2036']:.4f}")
    print(f"PV terminal value             {res.pv_terminal / M:8.2f}  ({res.terminal_share:.1%})")
    print(f"Fair value                    {res.value / M:8.2f}")
    print(f"Premium over appraisal        {res.value / 68.8e6 - 1:8.1%}")
    print("\n=== Transaction ===")
    print(f"Price (10% below fair value)  {tx['price'] / M:8.2f}   gain {tx['gain'] / M:.2f} ({tx['gain_on_price']:.1%} on price)")
    print(f"IGV credit on building        {tx['igv_credit'] / M:8.2f}")
    print(f"\n=== Leveraged buyer (debt schedule from the Excel model) ===")
    print(f"DSCR months 1-72: mean {dscr['mean']:.2f}x, min {dscr['min']:.2f}x, "
          f"{dscr['months_below_1']} months below 1.0x (t = {dscr['worst_months']})")
    rk = model.submarket_ranking()
    print("\n=== Submarket ranking for a new power center ===")
    print(rk.round(3).to_string(index=False))
    rates = np.array([0.06, 0.07, 0.08, 0.09, 0.10])
    shocks = np.array([-0.20, -0.10, 0.0, 0.10, 0.20])
    sens = model.sensitivity(rates, shocks)
    print("\n=== Fair value (S/ M): discount rate x exit value ===")
    print(sens.round(1).to_string())

    # Figure 1: annual NOI composition
    yrs = (ops.t - 1) // 12 + 1
    annual = ops.groupby(yrs)[["rent_anchors", "rent_minors", "other_income", "opex_net", "capex", "leasing"]].sum() / M
    fig, ax = plt.subplots(figsize=(9, 4.2))
    bottom = np.zeros(len(annual))
    for col, lab, colr in [("rent_anchors", "Anchor rents", NAVY), ("rent_minors", "Minor-tenant rents", TEAL),
                           ("other_income", "Parking & advertising", GREY)]:
        ax.bar(annual.index, annual[col], bottom=bottom, color=colr, label=lab)
        bottom += annual[col].values
    neg = np.zeros(len(annual))
    for col, lab, colr in [("opex_net", "Net OpEx", ORANGE), ("capex", "CapEx reserve", RED), ("leasing", "Re-leasing (TI + brokerage)", "#f4a261")]:
        ax.bar(annual.index, annual[col], bottom=neg, color=colr, label=lab)
        neg += annual[col].values
    noi_y = ops.groupby(yrs)["noi"].sum() / M
    ax.plot(noi_y.index, noi_y.values, "o-", color="black", lw=1.5, label="NOI")
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xticks(annual.index)
    ax.set_xlabel("Year after closing")
    ax.set_ylabel("S/ millions")
    ax.set_title("Operating projection: revenue build-up and NOI by year", fontweight="bold")
    ax.legend(ncol=4, fontsize=7.5, frameon=False, loc="upper left", bbox_to_anchor=(0, -0.15))
    fig.tight_layout()
    fig.savefig(FIG / "noi_by_year.png")
    plt.close(fig)

    # Figure 2: value bridge
    fig, ax = plt.subplots(figsize=(7.5, 4))
    labels = ["Appraisal\nvalue", "PV operating\ncash flows", "PV terminal\nvalue", "DCF fair\nvalue", "Agreed\nprice (−10%)"]
    vals = [68.8, res.pv_operating / M, res.pv_terminal / M, res.value / M, tx["price"] / M]
    bottoms = [0, 0, res.pv_operating / M, 0, 0]
    colors = [GREY, TEAL, NAVY, "black", ORANGE]
    ax.bar(labels, vals, bottom=bottoms, color=colors)
    for x, (v, b) in enumerate(zip(vals, bottoms)):
        ax.text(x, b + v + 1, f"{v:.1f}", ha="center", fontsize=8.5)
    ax.set_ylabel("S/ millions")
    ax.set_ylim(0, max(vals) * 1.15)
    ax.set_title(f"Fair value: {res.terminal_share:.0%} of the value comes from the exit in year 10", fontweight="bold")
    fig.tight_layout()
    fig.savefig(FIG / "value_bridge.png")
    plt.close(fig)

    # Figure 3: sensitivity heatmap
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    im = ax.imshow(sens.values, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(len(sens.columns)), sens.columns)
    ax.set_yticks(range(len(sens.index)), sens.index)
    for i in range(sens.shape[0]):
        for j in range(sens.shape[1]):
            v = sens.values[i, j]
            dark = v > 108 or v < 80
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8.5,
                    color="white" if dark else "black",
                    fontweight="bold" if (i, j) == (2, 2) else "normal")
    ax.set_xlabel("Change in exit (terminal) value")
    ax.set_ylabel("Annual discount rate")
    ax.set_title("Fair value sensitivity (S/ millions)", fontweight="bold")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(FIG / "sensitivity.png")
    plt.close(fig)

    # Figure 4: DSCR
    d = df.iloc[1:73]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    dscr_series = d.noi / d.debt_service
    ax.plot(d.t, dscr_series, color=NAVY, lw=1.4)
    ax.axhline(1.0, color=RED, ls="--", lw=1, label="1.0x")
    for m in dscr["worst_months"]:
        ax.annotate(f"m{m}: {dscr_series[d.t == m].iloc[0]:.2f}x", (m, dscr_series[d.t == m].iloc[0]),
                    textcoords="offset points", xytext=(-14, -16), fontsize=7.5, color=RED)
    ax.set_xlabel("Month")
    ax.set_ylabel("NOI / debt service")
    ax.set_ylim(-2.2, None)
    ax.set_title("Debt-service coverage of the leveraged buyer: balloon and bullet months", fontweight="bold")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "dscr.png")
    plt.close(fig)

    # Figure 5: submarket ranking
    fig, ax = plt.subplots(figsize=(7, 3.6))
    x = np.arange(len(rk))
    ax.bar(x - 0.2, rk.score_return, 0.4, color=ORANGE, label="Pure-return weights")
    ax.bar(x + 0.2, rk.score_institutional, 0.4, color=NAVY, label="Institutional (insurer) weights")
    ax.set_xticks(x, rk.submarket)
    ax.set_ylabel("Weighted score (0–1)")
    ax.set_title("Where to build a new power center depends on who invests", fontweight="bold")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "submarket_ranking.png")
    plt.close(fig)
    print(f"\nFigures saved in {FIG}")


if __name__ == "__main__":
    main()
