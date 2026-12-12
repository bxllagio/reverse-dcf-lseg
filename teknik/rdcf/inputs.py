"""
Tar fram modellens indata för ett bolag och ett värderingsår.

Bara information som var känd vid värderingsdagen används (se INFO_LAG_MONTHS):
basår, normaliserad marginal och sales-to-capital bygger på räkenskapsår som
hade avslutats och rapporterats före värderingsdagen.
"""
import numpy as np
import pandas as pd

import model_config as mc


def known_history(firm: pd.DataFrame, valuation_date: pd.Timestamp) -> pd.DataFrame:
    """Räkenskapsår som var rapporterade vid värderingsdagen (äldst först)."""
    cutoff = valuation_date - pd.DateOffset(months=mc.INFO_LAG_MONTHS)
    h = firm[(firm["fiscal_year_end"] <= cutoff) & firm["revenue"].notna()]
    return h.sort_values("fiscal_year_end")


def normalized_margin(hist: pd.DataFrame) -> float:
    last = hist.tail(mc.MARGIN_YEARS).dropna(subset=["ebit", "revenue"])
    if len(last) == 0 or last["revenue"].sum() <= 0:
        return np.nan
    return last["ebit"].sum() / last["revenue"].sum()


def sales_to_capital(hist: pd.DataFrame) -> float:
    """
    (omsättning nu - omsättning för K år sedan) / summa nettoinvesteringar under de K åren.
    Nettoinvestering = capex - av/nedskrivningar + förändring i rörelsekapital.
    capex är negativt i LSEG, därför -capex.
    """
    K = min(mc.SALES_TO_CAPITAL_YEARS, len(hist) - 1)   # färre år om historiken är kort
    if K < mc.SALES_TO_CAPITAL_MIN_YEARS:
        return np.nan
    h = hist.tail(K + 1)
    d_rev = h["revenue"].iloc[-1] - h["revenue"].iloc[0]
    flows = h.iloc[1:]
    net_capex = (-flows["capex"] - flows["calc_dep_amort"]).sum(min_count=K)
    d_nwc = h["calc_op_working_capital"].iloc[-1] - h["calc_op_working_capital"].iloc[0]
    net_inv = net_capex + d_nwc
    if not np.isfinite(net_inv) or net_inv <= 0 or d_rev <= 0:
        return np.nan
    lo, hi = mc.SALES_TO_CAPITAL_BOUNDS
    return float(np.clip(d_rev / net_inv, lo, hi))


def s2c_hist_window(hist: pd.DataFrame, year: int) -> pd.DataFrame:
    """A2: från 2020 bara räkenskapsår före IFRS 16 i kapitalbehovet."""
    if year >= mc.IFRS16_S2C_FROM_VALUATION_YEAR:
        return hist[hist["fiscal_year_end"] < pd.Timestamp(mc.IFRS16_FIRST_FYEND)]
    return hist


def tax_rate(hist: pd.DataFrame, year: int) -> float:
    if mc.TAX_RATE == "statutory":
        return mc.STATUTORY_TAX[year]
    last = hist.tail(3)
    t = last["income_tax"].sum() / last["pretax_income"].sum()
    return float(np.clip(t, 0.0, 0.5)) if np.isfinite(t) else mc.STATUTORY_TAX[year]


def known_tax_path(year: int, n_years: int) -> np.ndarray:
    """
    A4: skattesats för prognosåren year+1 ... year+n_years enligt de beslut som var
    fattade vid värderingsdagen 31 dec år `year`. Sista värdet gäller även terminalperioden.
    """
    path = []
    for y in range(year + 1, year + n_years + 1):
        rate = mc.STATUTORY_TAX[min(mc.STATUTORY_TAX)]
        for decided, effective, r in sorted(mc.TAX_LEGISLATION, key=lambda x: x[1]):
            if decided <= year and effective <= y:
                rate = r
        path.append(rate)
    return np.array(path)


def distributions_after_base(firm: pd.DataFrame, base: pd.Series, vdate: pd.Timestamp):
    """
    A1: utdelningar och återköp mellan basårets bokslut och värderingsdagen (MSEK, positivt).
    Nästa räkenskapsårs utbetalningar gånger andelen av året som passerat (högst 1).
    Returnerar (belopp, andel, orsak). Belopp nan om utdelningen saknas eller om en
    återköpsrad är markerad oklar i årsredovisningen (bortfall).
    """
    months = (vdate.year - base["fiscal_year_end"].year) * 12 + (vdate.month - base["fiscal_year_end"].month)
    frac = min(months / 12.0, 1.0)
    nxt = firm[firm["fiscal_year"] == base["fiscal_year"] + 1]
    if nxt.empty:
        return np.nan, frac, "nästa räkenskapsår saknas"
    n = nxt.iloc[0]
    if bool(n.get("a1_oklart", False)):
        return np.nan, frac, "utdelning eller återköp oklart i årsredovisningen"
    div = n.get("dividends_paid", np.nan)
    if pd.isna(div):
        return np.nan, frac, "utdelning saknas"
    bb = n.get("buybacks", np.nan)
    bb = 0.0 if pd.isna(bb) else bb          # saknad återköpsrad i LSEG = inga återköp
    # Tecken i LSEG: TR.CashDividendsPaid är POSITIVT (utbetalt belopp, kontrollerat 2026-12-12),
    # TR.RepurchaseRetirementOfCommon är NEGATIVT (utbetalning). Ett positivt återköpsbelopp är
    # en nettoförsäljning av egna aktier och räknas som 0.
    return (abs(div) + max(-bb, 0.0)) * frac, frac, "ok"


def net_debt(base: pd.Series) -> float:
    nd = base["total_debt"] - base["cash_st_inv"]
    if mc.NET_DEBT_DEFINITION == "ex_leases":
        nd -= 0.0 if pd.isna(base["lease_liabilities"]) else base["lease_liabilities"]
    return nd


def risk_free_by_year(rate: pd.DataFrame) -> dict:
    """
    Svensk 10-årsränta i december varje år, i decimalform.
    Första kolumnen i RATE_COLUMNS som har ett värde används (B_YLD_1 saknas t.ex. dec 2014).
    """
    r = rate.copy()
    r["Date"] = pd.to_datetime(r["Date"])
    dec = r[r["Date"].dt.month == 12]
    dec = dec.set_index(dec["Date"].dt.year)
    out = {}
    for year, row in dec.iterrows():
        vals = [row.get(c) for c in mc.RATE_COLUMNS if pd.notna(row.get(c))]
        out[year] = float(vals[0]) / 100 if vals else np.nan
    return out


def unlisted_share_fraction(firm: pd.DataFrame, year: int = None) -> float:
    """
    Andel av bolagets aktier som INTE är noterade (t.ex. H&M:s A-aktier).

    noterade = börsvärde / kurs (båda från LSEG, kursen justerad för splittar)
    alla     = TR.F.ComShrOutsTot (justerat på samma sätt)
    andel    = 1 - median(noterade / alla) över värderingsåren.
    Medianen dämpar år där kursjusteringar (t.ex. extrautdelningar) stör kvoten.
    Bolag med flera NOTERADE aktieslag (Volvo) får andel 0, eftersom deras
    börsvärde redan omfattar alla noterade slag.
    """
    if not mc.ADJUST_UNLISTED_SHARES or "total_shares" not in firm:
        return 0.0
    ric = firm["ric"].iloc[0]
    if ric in mc.UNLISTED_FRACTION_OVERRIDE:
        v = mc.UNLISTED_FRACTION_OVERRIDE[ric]
        if isinstance(v, dict):            # aktiestrukturen ändrades: andel per år ur årsredovisningen
            return float(v[year]) if year in v else np.nan
        return float(v)
    f = firm[firm["fiscal_year"].isin(mc.VALUATION_YEARS)]
    listed = f["market_cap_dec"] / f["price_dec"] / 1e6        # miljoner aktier
    ratio = (listed / f["total_shares"]).replace([np.inf, -np.inf], np.nan).dropna()
    if ratio.empty:
        return 0.0
    frac = 1 - ratio.median()
    lo, hi = mc.UNLISTED_FRACTION_BOUNDS
    return float(frac) if lo <= frac <= hi else 0.0


def firm_year_inputs(firm: pd.DataFrame, year: int, rf_by_year: dict) -> dict:
    """Allt modellen behöver för ett bolag och ett år, plus spårbarhetsfält."""
    vdate = pd.Timestamp(f"{year}-12-31")
    hist = known_history(firm, vdate)
    out = {"year": year}
    if hist.empty:
        out["status"] = "no_known_fiscal_year"
        return out

    base = hist.iloc[-1]
    mcap_row = firm[firm["fiscal_year"] == year]
    mcap_listed = mcap_row["market_cap_dec"].iloc[0] / 1e6 if len(mcap_row) else np.nan  # SEK -> MSEK
    unlisted = unlisted_share_fraction(firm, year)
    mcap = mcap_listed / (1 - unlisted)          # eget kapital för ALLA aktieslag
    rf = rf_by_year.get(year, np.nan)

    nd_base = net_debt(base)
    dist, dist_frac, dist_status = (distributions_after_base(firm, base, vdate)
                                    if mc.ADJUST_NET_DEBT_FOR_DISTRIBUTIONS else (0.0, 0.0, "av"))
    nd = nd_base + dist
    minority = base["minority_interest"] if mc.INCLUDE_MINORITY else 0.0
    minority = 0.0 if pd.isna(minority) else minority

    out.update({
        "base_fiscal_year": int(base["fiscal_year"]),
        "base_fiscal_year_end": base["fiscal_year_end"].date(),
        "tau_years": (vdate - base["fiscal_year_end"]).days / 365.25,
        "revenue_base": base["revenue"],
        "market_cap_listed": mcap_listed,
        "unlisted_share_frac": unlisted,
        "market_cap": mcap,
        "net_debt_base": nd_base,
        "distributions_after_base": dist,
        "distributions_year_fraction": dist_frac,
        "distributions_status": dist_status,
        "net_debt": nd,
        "minority": minority,
        "ev_market": mcap + nd + minority,
        "margin": normalized_margin(hist),
        "s2c_hist": sales_to_capital(s2c_hist_window(hist, year)),
        "known_years": len(hist),
        "tax": known_tax_path(year, 1)[0] if mc.TAX_RATE == "statutory" else tax_rate(hist, year),
        "rf": rf,
        "fcf_norm": hist.tail(mc.FCF_YEARS)["calc_fcf"].mean(),
    })
    return out
