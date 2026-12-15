"""The Python results must match the original Excel model to the cent."""
import numpy as np
import pytest

from valuation import model

EXCEL = {  # values read from the workbook (sheets B, C, D, F)
    "pv_operating": 50_905_860.068770744,
    "pv_terminal": 41_432_791.00822021,
    "value": 92_338_651.07699096,
    "terminal_value": 89_450_288.21442564,
    "price": 83_104_785.96929187,
    "igv_credit": 5_983_544.589789014,
}


def test_dcf_matches_excel():
    res = model.base_case()
    assert res.pv_operating == pytest.approx(EXCEL["pv_operating"], abs=0.01)
    assert res.pv_terminal == pytest.approx(EXCEL["pv_terminal"], abs=0.01)
    assert res.value == pytest.approx(EXCEL["value"], abs=0.01)
    assert res.terminal_value == pytest.approx(EXCEL["terminal_value"], abs=0.01)
    assert model.monthly_rate(0.08) == pytest.approx(0.00643403011000343, rel=1e-12)


def test_transaction_matches_excel():
    tx = model.transaction(model.base_case().value)
    assert tx["price"] == pytest.approx(EXCEL["price"], abs=0.01)
    assert tx["igv_credit"] == pytest.approx(EXCEL["igv_credit"], abs=0.01)
    assert tx["gain_on_price"] == pytest.approx(1 / 9)


def test_projection_is_internally_consistent():
    df = model.load_projection()
    noi = df.egr + df.opex_net + df.capex + df.leasing + df.downtime
    np.testing.assert_allclose(noi, df.noi, atol=1e-4)
    debt = df[df.debt_service > 0]
    np.testing.assert_allclose(debt.noi / debt.debt_service, debt.dscr, atol=1e-5)


def test_dscr_matches_excel():
    s = model.dscr_stats(model.load_projection())
    assert s["mean"] == pytest.approx(2.7228, abs=1e-4)
    assert s["min"] == pytest.approx(0.0439, abs=1e-4)
    assert s["months_below_1"] == 3


def test_submarket_ranking_matches_excel():
    rk = model.submarket_ranking().set_index("submarket")
    assert rk.loc["Lima Este", "score_return"] == pytest.approx(0.8154761904761904)
    assert rk.loc["Lima Oeste", "score_institutional"] == pytest.approx(0.575)
    assert rk.loc["Lima Este", "rank_return"] == 1
    assert rk.loc["Lima Oeste", "rank_institutional"] == 1
    assert rk.loc["Lima Oeste", "rank_return"] == 5


def test_sensitivity_center_equals_base_case():
    s = model.sensitivity(np.array([0.08]), np.array([0.0]))
    assert s.iloc[0, 0] == pytest.approx(EXCEL["value"] / 1e6)
