"""Beta och diskonteringsränta (CAPM + WACC)."""
import numpy as np
import pandas as pd

import model_config as mc


def monthly_returns(stocks: pd.DataFrame, index: pd.DataFrame):
    """Bolagens och indexets månadsavkastning i decimalform, en kolumn per RIC."""
    s = stocks.copy()
    s["r"] = s["total_return"] / 100.0           # LSEG levererar procent (verifierat)
    stock_r = s.pivot_table(index="month", columns="ric", values="r")
    idx = index[index["ric"] == mc.BETA_INDEX].set_index("month")["index_return"]
    return stock_r, idx


def estimate_beta(stock_r: pd.Series, index_r: pd.Series, year: int):
    """
    OLS-beta på månadsavkastningar för de BETA_MONTHS månaderna t.o.m. dec `year`.
    Returnerar (beta, antal månader). beta = cov(r_i, r_m) / var(r_m).
    """
    end = f"{year}-12"
    start = (pd.Period(end, "M") - mc.BETA_MONTHS + 1).strftime("%Y-%m")
    df = pd.concat([stock_r, index_r], axis=1, keys=["i", "m"]).loc[start:end].dropna()
    n = len(df)
    if n < mc.BETA_MIN_MONTHS:
        return np.nan, n
    beta = df["i"].cov(df["m"]) / df["m"].var()
    if mc.BETA_ADJUSTMENT == "blume":
        beta = 0.67 * beta + 0.33
    return float(np.clip(beta, *mc.BETA_BOUNDS)), n


def market_risk_premium(year: int) -> float:
    if not mc.USE_MRP_BY_YEAR:
        return mc.MARKET_RISK_PREMIUM
    return mc.MRP_BY_YEAR.get(year, mc.MARKET_RISK_PREMIUM)


def wacc(rf, beta, mrp, tax, equity_value, net_debt):
    """
    WACC med marknadsvärdesvikter.
      kostnad för eget kapital  ke = rf + beta * MRP
      kostnad för skuld         kd = (rf + DEBT_SPREAD) * (1 - tax)
    Negativ nettoskuld (nettokassa) ger skuldvikt 0.
    """
    if mc.RISK_FREE_FLOOR is not None:
        rf = max(rf, mc.RISK_FREE_FLOOR)
    ke = rf + beta * mrp
    kd = (rf + mc.DEBT_SPREAD) * (1 - tax)
    d = max(net_debt, 0.0)
    w_e = equity_value / (equity_value + d)
    return w_e * ke + (1 - w_e) * kd, ke, kd, w_e, rf
