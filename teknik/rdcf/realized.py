"""Faktisk (realiserad) omsättningstillväxt från basåret."""
import numpy as np
import pandas as pd


def realized_cagr(firm: pd.DataFrame, base_fy: int, horizon: int) -> float:
    """
    Årlig genomsnittlig tillväxt (CAGR) i omsättning från basår till basår + horizon:
        (R_{base+H} / R_base)^(1/H) - 1
    NaN om något av åren saknas, ligger efter senaste hämtade år eller har R <= 0.
    """
    r = firm.set_index("fiscal_year")["revenue"]
    end = base_fy + horizon
    if base_fy not in r.index or end not in r.index:
        return np.nan
    r0, r1 = r[base_fy], r[end]
    if pd.isna(r0) or pd.isna(r1) or r0 <= 0 or r1 <= 0:
        return np.nan
    return (r1 / r0) ** (1 / horizon) - 1


def realized_cagr_truncated(firm: pd.DataFrame, base_fy: int, horizon: int, last_fy):
    """
    Som realized_cagr, men om bolaget försvinner (last_fy < base_fy + horizon) räknas
    tillväxten till last_fy. Returnerar (cagr, slutår, trunkerad).
    """
    end = base_fy + horizon
    if last_fy is None or pd.isna(last_fy) or end <= last_fy:
        return realized_cagr(firm, base_fy, horizon), end, False
    last_fy = int(last_fy)
    if last_fy <= base_fy:
        return np.nan, last_fy, True
    return realized_cagr(firm, base_fy, last_fy - base_fy), last_fy, True
