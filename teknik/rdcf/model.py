"""
Värderingsmodellerna och lösaren för implicit tillväxt.

Huvudmodell (MODEL = "revenue"), år k = 1..N efter basåret:
    R_k      = R_0 * (1 + g)^k                     omsättning
    NOPAT_k  = R_k * m * (1 - t)                   m = normaliserad EBIT-marginal
    I_k      = (R_k - R_{k-1}) / S2C               nettoinvestering för att växa
    FCFF_k   = NOPAT_k - I_k
    EV(g)    = sum_k FCFF_k / (1+WACC)^(k - tau)  +  TV / (1+WACC)^(N - tau)
    TV       = NOPAT_{N+1} * (1 - g_T / ROIC_T) / (WACC - g_T)

tau = år mellan basårets slut och värderingsdagen (ca 1 för kalenderår).
Kassaflödet under år 1 diskonteras därför ca 0 år, vilket är konsekvent med att
nettoskulden tas från basårets balansräkning.

Implicit tillväxt = det g som löser EV(g) = börsvärde + nettoskuld + minoritet.
"""
import numpy as np
from scipy.optimize import brentq


def ev_revenue_model(g, R0, margin, tax, s2c, wacc, N, g_T, roic_T, tau,
                     capital_release=False, early_revenues=None, return_parts=False):
    """
    Enterprise value enligt omsättningsmodellen för en given tillväxt g.

    capital_release=False: när omsättningen krymper sätts nettoinvesteringen till 0
    i stället för att bli negativ. Annars "frigör" ett krympande bolag så mycket
    kapital att EV stiger igen vid kraftigt negativ g, och samma börsvärde kan då
    ge två lösningar (upptäckt i tests/test_model.py).

    early_revenues: omsättning för de första åren (t.ex. analytikernas FY1-FY3).
    Då gäller g bara åren efter dem, så att g mäter tillväxten BORTOM
    analytikernas horisont.
    """
    k = np.arange(1, N + 1)
    if early_revenues is None:
        R = R0 * (1 + g) ** k
    else:
        early = np.asarray(early_revenues, dtype=float)
        m = len(early)
        R = np.concatenate([early, early[-1] * (1 + g) ** np.arange(1, N - m + 1)])
    R_prev = np.concatenate([[R0], R[:-1]])
    tax = np.broadcast_to(np.asarray(tax, dtype=float), (N,)) if np.ndim(tax) == 0 else np.asarray(tax, dtype=float)[:N]
    nopat = R * margin * (1 - tax)                   # A4: skatt per prognosår (eller samma alla år)
    reinvestment = (R - R_prev) / s2c
    if not capital_release:
        reinvestment = np.maximum(reinvestment, 0.0)
    fcff = nopat - reinvestment
    pv = np.sum(fcff / (1 + wacc) ** (k - tau))

    nopat_next = R[-1] * (1 + g_T) * margin * (1 - tax[-1])
    roic = wacc if roic_T == "wacc" else roic_T
    tv = nopat_next * (1 - g_T / roic) / (wacc - g_T)
    pv_tv = tv / (1 + wacc) ** (N - tau)
    if return_parts:
        return {"pv_explicit": pv, "pv_terminal": pv_tv, "tv": tv}
    return pv + pv_tv


def ev_fcf_model(g, fcf0, wacc, N, g_T, tau):
    """Enterprise value när normaliserat FCF växer med g i N år, sedan g_T."""
    k = np.arange(1, N + 1)
    fcf = fcf0 * (1 + g) ** k
    pv = np.sum(fcf / (1 + wacc) ** (k - tau))
    tv = fcf[-1] * (1 + g_T) / (wacc - g_T)
    return pv + tv / (1 + wacc) ** (N - tau)


def solve_implied_growth(ev_function, ev_market, bounds, **params):
    """
    Löser EV(g) = ev_market för g inom bounds.

    Returnerar (g, status). status är "ok" eller en förklaring till varför
    ingen entydig lösning finns:
      ev_above_model_max  marknaden prisar in mer än övre gränsen
      ev_below_model_min  marknaden prisar in mindre än undre gränsen
      growth_destroys_value  EV faller när g ökar (avkastning på nya
                             investeringar < WACC), så högre pris = lägre g
      multiple_roots      flera lösningar, rapporteras inte
    """
    lo, hi = bounds
    f = lambda g: ev_function(g, **params) - ev_market

    grid = np.linspace(lo, hi, 151)
    vals = np.array([f(g) for g in grid])
    if not np.all(np.isfinite(vals)):
        return np.nan, "non_finite"
    increasing = vals[-1] > vals[0]
    exact = np.flatnonzero(vals == 0)
    if len(exact) == 1:                       # lösningen ligger exakt på en sökpunkt
        return grid[exact[0]], "ok" if increasing else "growth_destroys_value"
    nz = vals != 0
    grid, vals = grid[nz], vals[nz]
    sign_changes = np.sum(np.diff(np.sign(vals)) != 0)

    if sign_changes == 0:
        if increasing:
            return np.nan, "ev_above_model_max" if vals[-1] < 0 else "ev_below_model_min"
        return np.nan, "ev_below_model_min" if vals[-1] > 0 else "ev_above_model_max"
    if sign_changes > 1:
        return np.nan, "multiple_roots"

    i = int(np.argmax(np.diff(np.sign(vals)) != 0))
    g = brentq(f, grid[i], grid[i + 1], xtol=1e-10)
    return g, "ok" if increasing else "growth_destroys_value"
