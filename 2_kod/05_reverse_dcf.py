"""
STEG 5: Reverse DCF för alla bolag och år.

Läser data/panel.csv + månadsavkastningar (från 03_fetch_all.py) och
antagandena i model_config.py. Sparar:
  results/implied_growth_long.csv   en rad per bolag och år, med ALLA mellansteg
  results/implied_growth_wide.csv   bolag x år, implicit tillväxt
  results/gap_wide.csv              bolag x år, implicit minus faktisk tillväxt (MAIN_HORIZON)
  results/reverse_dcf.xlsx          allt ovan + flik "antaganden"

Kör:  python 05_reverse_dcf.py
      python 05_reverse_dcf.py --tag wacc_floor2   (sparar med suffix, för känslighetsanalys)
      python 05_reverse_dcf.py --exclude-group B --tag utan_B   (robusthet utan grupp B)
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import argparse
from datetime import datetime

import numpy as np
import pandas as pd

import config
import model_config as mc
from rdcf.inputs import firm_year_inputs, known_tax_path, risk_free_by_year
from rdcf.model import ev_fcf_model, ev_revenue_model, solve_implied_growth
from rdcf.realized import realized_cagr, realized_cagr_truncated
from rdcf.wacc import estimate_beta, market_risk_premium, monthly_returns, wacc

RESULTS_DIR = config.RESULTS_DIR
# Beslut 4: andelen onoterade aktier tas ur årsredovisningarna där den finns (rdcf/aktieslag.py)
from rdcf.aktieslag import andelar as _andelar_ur_arsredovisning
mc.UNLISTED_FRACTION_OVERRIDE = {**_andelar_ur_arsredovisning(), **mc.UNLISTED_FRACTION_OVERRIDE}
# Varianter (robusthet) sätts från kommandoraden i main(). Standard = huvudspecifikationen.
VARIANT = {"N": mc.FORECAST_YEARS, "g_T": mc.TERMINAL_GROWTH, "roic_T": mc.TERMINAL_ROIC}


def load_data():
    panel = pd.read_csv(config.DATA_DIR / "panel_ifylld.csv", parse_dates=["fiscal_year_end"])
    stocks = pd.read_csv(config.DATA_DIR / "market_monthly_stocks.csv")
    index = pd.read_csv(config.DATA_DIR / "index_monthly.csv")
    rate = pd.read_csv(config.DATA_DIR / "se10y_monthly.csv")
    companies = pd.read_excel(config.COMPANIES_FILE)
    for c in ("grupp", "gammalt_urval", "sista_rakenskapsar", "stor_handelse_ar", "historik_fran"):
        if c not in companies:
            companies[c] = np.nan
    companies["grupp"] = companies["grupp"].fillna("")
    return panel, stocks, index, rate, companies[["ric", "grupp", "gammalt_urval", "sista_rakenskapsar",
                                                  "stor_handelse_ar", "historik_fran"]]


def sample_filter(df, companies):
    """Behåll bolagsåren i valt urval (config.URVAL)."""
    if config.URVAL == "gammalt":
        keep = set(companies.loc[companies["gammalt_urval"] == "ja", "ric"])
        return df[df["ric"].isin(keep)].reset_index(drop=True)
    pit = pd.read_excel(config.PIT_FILE, sheet_name="urval")
    pairs = set(zip(pit["ric"], pit["year"].astype(int)))
    return df[[(r, int(y)) in pairs for r, y in zip(df["ric"], df["year"])]].reset_index(drop=True)


MANAD = "ABCDEFGHIJKL"


def delisting_date(ric):
    """Första dagen i avnoteringsmånaden enligt LSEG-kodens ^-suffix (t.ex. ^K18 = nov 2018), annars None."""
    if "^" not in ric:
        return None
    suf = ric.split("^")[1]
    return pd.Timestamp(year=2000 + int(suf[1:]), month=MANAD.index(suf[0]) + 1, day=1)


def last_fiscal_year(companies, panel, full_growth=()):
    """
    Sista räkenskapsår för faktisk tillväxt (beslut 2026-12-12): för avnoterade bolag det sista
    HELA räkenskapsåret som slutade före avnoteringen, även om bolaget fortsätter rapportera
    (efter avnoteringen finns inget marknadspris att jämföra med och datakvaliteten är osäker,
    se Swedish Match). Angivet sista_rakenskapsar i bolag.xlsx går före. Bolag i full_growth
    (robusthet) får tillväxten så långt LSEG har data. None = fortfarande noterat.
    """
    out = {}
    for r in companies.itertuples():
        d = delisting_date(r.ric)
        if pd.notna(r.sista_rakenskapsar):
            out[r.ric] = int(r.sista_rakenskapsar)
        elif d is None or r.ric in full_growth:
            out[r.ric] = None
        else:
            f = panel[(panel["ric"] == r.ric) & panel["revenue"].notna() & (panel["fiscal_year_end"] < d)]
            out[r.ric] = int(f["fiscal_year"].max()) if len(f) else None
    return out


def collect_inputs(panel, stock_r, index_r, rf_by_year):
    """Steg 1: indata + beta per bolag och år (före fallback och lösning)."""
    rows = []
    for ric, firm in panel.groupby("ric"):
        for year in mc.VALUATION_YEARS:
            row = {"ric": ric, "namn": firm["namn"].iloc[0], **firm_year_inputs(firm, year, rf_by_year)}
            beta, n = (estimate_beta(stock_r[ric], index_r, year)
                       if ric in stock_r else (np.nan, 0))
            row.update({"beta_raw_est": beta, "beta_months": n})
            rows.append(row)
    return pd.DataFrame(rows)


def apply_fallbacks(df):
    """Steg 2: årets urvalsmedian där bolagets egen historik inte räcker."""
    df["s2c"] = df["s2c_hist"]
    df["s2c_source"] = np.where(df["s2c_hist"].notna(), "historik", "årsmedian")
    df["s2c"] = df["s2c"].fillna(df.groupby("year")["s2c_hist"].transform("median"))

    df["beta"] = df["beta_raw_est"]
    df["beta_source"] = np.where(df["beta_raw_est"].notna(), "egen", "årsmedian")
    df["beta"] = df["beta"].fillna(df.groupby("year")["beta_raw_est"].transform("median"))
    return df


def value_firm_year(r):
    """Steg 3: WACC och implicit tillväxt för en rad."""
    out = {}
    if r.get("status") == "no_known_fiscal_year":
        return out
    if r.get("distributions_status") not in (None, "ok", "av") and pd.isna(r.get("ev_market")):
        return {"status": "missing_input:utdelning/återköp (" + str(r["distributions_status"]) + ")"}
    needed = ["ev_market", "market_cap", "revenue_base", "margin", "rf", "beta", "s2c"]
    missing = [k for k in needed if pd.isna(r.get(k))]
    if missing:
        return {"status": "missing_input:" + ",".join(missing)}
    if r["market_cap"] <= 0 or r["ev_market"] <= 0:
        return {"status": "nonpositive_ev"}

    w, ke, kd, w_e, rf_used = wacc(r["rf"], r["beta"], market_risk_premium(r["year"]),
                                   r["tax"], r["market_cap"], r["net_debt"])
    out.update({"mrp": market_risk_premium(r["year"]), "rf_used": rf_used, "cost_equity": ke,
                "cost_debt_after_tax": kd, "weight_equity": w_e, "wacc": w,
                "incremental_roic": r["margin"] * (1 - r["tax"]) * r["s2c"]})
    N, g_T = VARIANT["N"], VARIANT["g_T"]
    if w < g_T + mc.WACC_MIN_SPREAD_OVER_G:
        out["status"] = "wacc_too_low"
        return out
    common = dict(wacc=w, N=N, g_T=g_T, tau=r["tau_years"])
    if mc.MODEL == "revenue":
        if r["margin"] <= 0:
            out["status"] = "nonpositive_margin"
            return out
        tax_path = known_tax_path(int(r["year"]), N) if mc.TAX_RATE == "statutory" else r["tax"]
        roic_T = VARIANT["roic_T"]
        if roic_T == "historisk":
            roic_T = out["incremental_roic"]                 # bolagets egen avkastning på ny kapital
            out["terminal_roic"] = roic_T
            if not roic_T > g_T:
                out["status"] = "terminal_roic_below_g"
                return out
        params = dict(R0=r["revenue_base"], margin=r["margin"], tax=tax_path, s2c=r["s2c"],
                      roic_T=roic_T, capital_release=mc.CAPITAL_RELEASE, **common)
        g, status = solve_implied_growth(ev_revenue_model, r["ev_market"], mc.SOLVER_BOUNDS, **params)
        if status == "ok":
            parts = ev_revenue_model(g, return_parts=True, **params)
            out["tv_share_of_ev"] = parts["pv_terminal"] / (parts["pv_explicit"] + parts["pv_terminal"])
    else:
        if pd.isna(r["fcf_norm"]) or r["fcf_norm"] <= 0:
            out["status"] = "nonpositive_fcf"
            return out
        g, status = solve_implied_growth(ev_fcf_model, r["ev_market"], mc.SOLVER_BOUNDS,
                                         fcf0=r["fcf_norm"], **common)
    out.update({"implied_growth": g, "status": status})
    return out


def add_realized(df, panel, last_fy, event_year):
    """Steg 4: faktisk omsättnings-CAGR från samma basår (bara huvudhorisonten trunkeras).
    - Bolag som försvinner inom horisonten: tillväxt till sista tillgängliga år, flagga
      forsvinner_inom_horisont.
    - Mycket stor händelse (över 50 % av omsättningen, beslut 2026-12-12) inom horisonten:
      omsättningen före och efter är inte samma bolag, så tillväxten mäts till året före
      händelsen, flagga stor_handelse_inom_horisont."""
    firms = {ric: f for ric, f in panel.groupby("ric")}
    for h in mc.REALIZED_HORIZONS:
        df[f"realized_cagr_{h}y"] = [
            realized_cagr(firms[r.ric], int(r.base_fiscal_year), h)
            if pd.notna(r.base_fiscal_year) else np.nan for r in df.itertuples()]
    H = mc.MAIN_HORIZON
    trunc, event_flag = [], []
    for r in df.itertuples():
        if pd.isna(r.base_fiscal_year):
            trunc.append((np.nan, np.nan, False))
            event_flag.append(False)
            continue
        b, ev, exit_fy = int(r.base_fiscal_year), event_year.get(r.ric), last_fy.get(r.ric)
        hit = ev is not None and b < ev <= b + H
        cut = min([x for x in (exit_fy, ev - 1 if hit else None) if x is not None], default=None)
        cagr, end, truncated = realized_cagr_truncated(firms[r.ric], b, H, cut)
        exits = exit_fy is not None and exit_fy < b + H and (not hit or exit_fy < ev - 1)
        trunc.append((cagr, end, exits))
        event_flag.append(hit)
    df["forsvinner_inom_horisont"] = [t[2] for t in trunc]
    df["stor_handelse_inom_horisont"] = event_flag
    df["faktisk_till_ar"] = [t[1] for t in trunc]
    if mc.TRUNCATE_REALIZED_FOR_EXITS:
        cut_any = df["forsvinner_inom_horisont"] | df["stor_handelse_inom_horisont"]
        cut_cagr = np.array([t[0] for t in trunc], dtype=float)
        years = df["faktisk_till_ar"] - df["base_fiscal_year"]
        short = cut_any & (years < mc.MIN_TRUNCATED_YEARS)
        df["for_kort_faktisk_horisont"] = short
        df["realized_kort_horisont"] = np.where(short, cut_cagr, np.nan)   # används bara i "med korta"
        df[f"realized_cagr_{H}y"] = np.where(cut_any & ~short, cut_cagr,
                                             np.where(short, np.nan, df[f"realized_cagr_{H}y"]))
    df["gap"] = df["implied_growth"] - df[f"realized_cagr_{mc.MAIN_HORIZON}y"]
    df["market_view"] = np.select(
        [df["gap"] > 0, df["gap"] < 0], ["optimistisk", "pessimistisk"], default="")
    return df


def assumptions_table():
    rows = [{"antagande": k, "värde": repr(getattr(mc, k))}
            for k in dir(mc) if k.isupper()]
    rows.append({"antagande": "körning", "värde": datetime.now().isoformat(timespec="seconds")})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="", help="suffix på resultatfilerna, t.ex. för känslighetsanalys")
    ap.add_argument("--exclude-group", default="", help="t.ex. B för robusthetskörningen utan grupp B")
    ap.add_argument("--rantegolv", type=float, default=None,
                    help="känslighet: lägsta riskfria ränta, t.ex. 0.02 (sätter RISK_FREE_FLOOR)")
    ap.add_argument("--fast-premie", action="store_true",
                    help="känslighet: fast MARKET_RISK_PREMIUM alla år i stället för PwC per år")
    ap.add_argument("--horisont", type=int, default=None, help="robusthet: prognosår, t.ex. 5")
    ap.add_argument("--evig-tillvaxt", type=float, default=None, help="känslighet: g_T, t.ex. 0.01")
    ap.add_argument("--full-tillvaxt", default="",
                    help="robusthet: kommaseparerade RIC som får faktisk tillväxt efter avnoteringen")
    ap.add_argument("--terminal-roic-historisk", action="store_true",
                    help="robusthet: ROIC i terminalperioden = bolagets historiska avkastning på ny kapital")
    args = ap.parse_args()
    if args.horisont:
        VARIANT["N"] = args.horisont
    if args.evig_tillvaxt is not None:
        VARIANT["g_T"] = args.evig_tillvaxt
    if args.terminal_roic_historisk:
        VARIANT["roic_T"] = "historisk"
    # Känslighetsvalen ändrar bara antagandet för denna körning, inte model_config.py.
    if args.rantegolv is not None:
        mc.RISK_FREE_FLOOR = args.rantegolv
    if args.fast_premie:
        mc.USE_MRP_BY_YEAR = False
    tag = args.tag
    sfx = f"_{tag}" if tag else ""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    panel, stocks, index, rate, companies = load_data()
    stock_r, index_r = monthly_returns(stocks, index)
    panel_model = panel[panel["fiscal_year"] >= mc.MODEL_HISTORY_START_YEAR]
    # Bolagsspecifik start för historiken (ICA Gruppen från 2014, första hela året med ICA AB, beslut 2026-12-12)
    start = companies.set_index("ric")["historik_fran"].dropna()
    panel_model = panel_model[[not (r in start and y < start[r]) for r, y in
                               zip(panel_model["ric"], panel_model["fiscal_year"])]]

    # Årsmedianerna för s2c och beta beräknas ALLTID på hela det valda urvalet, så att en
    # robusthetskörning bara tar bort bolag och inte ändrar indata för de andra.
    df = collect_inputs(panel_model, stock_r, index_r, risk_free_by_year(rate))
    df = apply_fallbacks(sample_filter(df, companies))
    print(f"Urval: {config.URVAL_NAMN}, {len(df)} bolagsår, {df['ric'].nunique()} bolag")
    if args.exclude_group:
        drop = companies.loc[companies["grupp"] == args.exclude_group, "ric"]
        df = df[~df["ric"].isin(drop)].reset_index(drop=True)
        print(f"Utesluter grupp {args.exclude_group}: {len(drop)} bolag")
    valued = pd.DataFrame([value_firm_year(r) for r in df.to_dict("records")], index=df.index)
    df = df.drop(columns=[c for c in valued.columns if c in df.columns]).join(valued)
    events = {r.ric: int(r.stor_handelse_ar) for r in companies.itertuples() if pd.notna(r.stor_handelse_ar)}
    full = tuple(x for x in args.full_tillvaxt.split(",") if x)
    df = add_realized(df, panel, last_fiscal_year(companies, panel, full), events).merge(
        companies[["ric", "grupp", "gammalt_urval"]], on="ric", how="left")
    df["variant"] = f"N={VARIANT['N']}, g_T={VARIANT['g_T']}, ROIC_T={VARIANT['roic_T']}"

    first = ["ric", "namn", "grupp", "year", "status", "implied_growth",
             f"realized_cagr_{mc.MAIN_HORIZON}y", "gap", "market_view", "wacc"]
    df = df[first + [c for c in df.columns if c not in first]]

    wide = df.pivot(index="namn", columns="year", values="implied_growth")
    gap = df.pivot(index="namn", columns="year", values="gap")

    df.to_csv(RESULTS_DIR / f"implied_growth_long{sfx}.csv", index=False)
    (df.groupby(["ric", "namn"])["unlisted_share_frac"].first().reset_index()
       .assign(verifierad_andel_arsredovisning="", kommentar="")
       .to_csv(RESULTS_DIR / "onoterade_andelar.csv", index=False))
    wide.to_csv(RESULTS_DIR / f"implied_growth_wide{sfx}.csv")
    gap.to_csv(RESULTS_DIR / f"gap_wide{sfx}.csv")
    with pd.ExcelWriter(RESULTS_DIR / f"reverse_dcf{sfx}.xlsx", engine="openpyxl") as xw:
        wide.to_excel(xw, sheet_name="implicit_tillvaxt")
        gap.to_excel(xw, sheet_name=f"gap_{mc.MAIN_HORIZON}ar")
        df.to_excel(xw, sheet_name="alla_mellansteg", index=False)
        assumptions_table().to_excel(xw, sheet_name="antaganden", index=False)

    print(f"{len(df)} bolagsår. Status:")
    print(df["status"].value_counts().to_string())
    ok = df["status"] == "ok"
    print(f"\nMedian implicit tillväxt: {df.loc[ok, 'implied_growth'].median():.1%}"
          f"   median faktisk {mc.MAIN_HORIZON}-årig: "
          f"{df.loc[ok, f'realized_cagr_{mc.MAIN_HORIZON}y'].median():.1%}")
    print(f"Sparat i {RESULTS_DIR}/ (suffix '{sfx}')")


if __name__ == "__main__":
    main()
