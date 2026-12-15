"""Export the monthly projection of the original Excel model to CSV.

The Excel workbook (excel/mall_valuation_model.xlsx) holds the operating
projection: rents by tenant after SBS credit haircuts, other income, OpEx
recoveries, CapEx reserve, re-leasing costs and the debt schedule. This
script copies the monthly lines the Python valuation needs into data/.
"""
from pathlib import Path

import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
XLSX = ROOT / "excel" / "mall_valuation_model.xlsx"

ROWS_A = {  # sheet "A)" — columns C..DS hold t = 0..120
    "rent_anchors": 22, "rent_minors": 23, "other_income": 24, "egr": 25,
    "opex_net": 30, "capex": 31, "leasing": 32, "downtime": 33, "noi": 82,
    "income_tax_unlevered": 103, "purchase": 106, "igv_paid": 107,
    "igv_recovery": 108, "sale": 109, "fce_total": 110,
}
ROWS_D = {"debt_service": 51, "fcff": 55, "fcfe": 58, "dscr": 59}   # sheet "D)", t = 0..120


def main() -> None:
    wb = openpyxl.load_workbook(XLSX, data_only=True)
    a, d = wb["A)"], wb["D)"]
    t = list(range(121))
    df = pd.DataFrame({"t": t})
    for name, r in ROWS_A.items():
        df[name] = [a.cell(row=r, column=3 + k).value or 0.0 for k in t]
    for name, r in ROWS_D.items():
        df[name] = [d.cell(row=r, column=3 + k).value or 0.0 for k in t]
    df.to_csv(ROOT / "data" / "monthly_projection.csv", index=False, float_format="%.6f")

    b = wb["B)"]
    inputs = {
        "land_value": b["C7"].value, "building_value": b["C8"].value,
        "discount_rate_annual": b["C10"].value, "income_tax_rate": b["C12"].value,
        "cpi_factor_2026_2036": b["C13"].value,
    }
    pd.Series(inputs).to_csv(ROOT / "data" / "inputs.csv", header=["value"], float_format="%.10f")

    f = wb["F)"]
    sub = pd.DataFrame(
        [[f.cell(row=r, column=c).value for c in range(2, 9)] for r in range(5, 10)],
        columns=["submarket", "population_m", "nse_score", "gla_per_capita", "competing_assets",
                 "pop_growth", "cap_rate_mid"],
    )
    sub.to_csv(ROOT / "data" / "submarkets.csv", index=False)
    print("Exported:", ", ".join(p.name for p in (ROOT / "data").glob("*.csv")))


if __name__ == "__main__":
    main()
