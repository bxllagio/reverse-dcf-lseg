"""
STEG 3: Hämta all data för hela urvalet.

Läser bolag.csv (kolumner: ric,namn) och sparar:
  data/panel.csv + data/panel.xlsx        en rad per bolag och räkenskapsår
  data/market_monthly_stocks.csv          månadsdata per bolag (kurs, börsvärde, avkastning)
  data/index_monthly.csv                  OMXSBGI, OMXSGI, OMXS30GI månadsvis
  data/se10y_monthly.csv                  svensk 10-årsränta månadsvis
  data/ibes_revenue_consensus.csv         konsensus per 31 dec (valfritt)
  data/raw/*.csv                          råsvar, för spårbarhet
  logs/missing.csv                        varje saknat bolag/variabel/år
  logs/failed_requests.csv                anrop som misslyckades helt

Kör:  python 03_fetch_all.py            (allt)
      python 03_fetch_all.py --no-ibes  (hoppa över konsensus)
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import argparse
import json
from datetime import datetime

import numpy as np
import pandas as pd
import lseg.data as ld

import config
from lseg_utils import batches, open_session, safe_get_data, safe_get_history, setup_logging

log = setup_logging("03_fetch_all")
failed = []   # anrop som inte gav något svar alls


def load_companies():
    df = pd.read_excel(config.COMPANIES_FILE)
    rics = df["ric"].dropna().str.strip().unique().tolist()
    log.info("Läste %d bolag från %s", len(rics), config.COMPANIES_FILE.name)
    return df, rics


# ---------------------------------------------------------------------------
# Bokslutsdata
# ---------------------------------------------------------------------------
def fetch_fundamentals(rics):
    """Hämtar ett fält i taget (plus periodens slutdatum) för en omgång bolag.
    Ett fält per anrop gör att varje värde kopplas till rätt räkenskapsår."""
    frames = []
    for var, field in config.FUNDAMENTAL_FIELDS.items():
        for batch in batches(rics, config.BATCH_SIZE):
            label = f"{var} {batch}"
            df = safe_get_data(batch, [field, f"{field}.periodenddate"],
                               config.FUNDAMENTAL_PARAMS, log, label)
            if df is None:
                failed.append({"what": var, "rics": ";".join(batch)})
                continue
            df = df.iloc[:, :3].copy()
            df.columns = ["ric", "value", "period_end"]
            df["variable"] = var
            frames.append(df)
        log.info("Klart: %s", var)

    long = pd.concat(frames, ignore_index=True)
    long.to_csv(config.RAW_DIR / "fundamentals_raw_long.csv", index=False)
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long["period_end"] = pd.to_datetime(long["period_end"], errors="coerce")
    long = long.dropna(subset=["period_end"])
    long["fiscal_year"] = long["period_end"].dt.year
    long = long[long["fiscal_year"].between(config.START_YEAR, config.END_YEAR)]

    # Två rader samma år (t.ex. bytt räkenskapsår): behåll senaste, logga
    key = ["ric", "fiscal_year", "variable"]
    dups = long[long.duplicated(key, keep=False)]
    if not dups.empty:
        log.warning("%d dubblettrader (samma bolag/år/variabel), senaste behålls. Se raw/duplicates.csv",
                    len(dups))
        dups.to_csv(config.RAW_DIR / "duplicates.csv", index=False)
    long = long.sort_values("period_end").drop_duplicates(key, keep="last")
    return long


def fetch_reporting_currency(rics):
    """Samma fält utan Curn, för att se bolagets egen redovisningsvaluta per år."""
    params = {k: v for k, v in config.FUNDAMENTAL_PARAMS.items() if k not in ("Curn", "Scale")}
    f = config.CURRENCY_CHECK_FIELD
    frames = []
    for batch in batches(rics, config.BATCH_SIZE):
        df = safe_get_data(batch, [f, f"{f}.periodenddate", f"{f}.currency"], params, log,
                           f"valuta {batch}")
        if df is None:
            failed.append({"what": "reporting_currency", "rics": ";".join(batch)})
            continue
        df = df.iloc[:, :4].copy()
        df.columns = ["ric", "_v", "period_end", "reporting_currency"]
        frames.append(df.drop(columns="_v"))
    if not frames:
        return pd.DataFrame(columns=["ric", "fiscal_year", "reporting_currency"])
    cur = pd.concat(frames, ignore_index=True)
    cur["period_end"] = pd.to_datetime(cur["period_end"], errors="coerce")
    cur = cur.dropna(subset=["period_end"])
    cur["fiscal_year"] = cur["period_end"].dt.year
    return cur.drop_duplicates(["ric", "fiscal_year"], keep="last")[
        ["ric", "fiscal_year", "reporting_currency"]]


# ---------------------------------------------------------------------------
# Marknadsdata
# ---------------------------------------------------------------------------
def fetch_monthly(universe, fields: dict, params, what):
    """Månadsserier i långt format: en rad per instrument och månad."""
    merged = None
    for var, field in fields.items():
        frames = []
        for batch in batches(universe, config.BATCH_SIZE):
            df = safe_get_data(batch, [field, f"{field}.date"], params, log, f"{var} {batch}")
            if df is None:
                failed.append({"what": f"{what}:{var}", "rics": ";".join(batch)})
                continue
            df = df.iloc[:, :3].copy()
            df.columns = ["ric", var, "date"]
            frames.append(df)
        if not frames:
            continue
        part = pd.concat(frames, ignore_index=True)
        part["date"] = pd.to_datetime(part["date"], errors="coerce")
        part[var] = pd.to_numeric(part[var], errors="coerce")
        part = part.dropna(subset=["date"])
        part["month"] = part["date"].dt.to_period("M")
        part = part.drop_duplicates(["ric", "month"], keep="last")
        merged = part if merged is None else merged.merge(
            part.drop(columns="date"), on=["ric", "month"], how="outer")
        log.info("Klart: %s %s", what, var)
    if merged is None:
        return pd.DataFrame()
    merged["month"] = merged["month"].astype(str)
    return merged.sort_values(["ric", "month"]).reset_index(drop=True)


def yearly_from_monthly(m):
    """Värde vid årsskiftet (december) + årlig totalavkastning (kalenderår)."""
    m = m.copy()
    m["year"] = m["month"].str[:4].astype(int)
    m["mon"] = m["month"].str[5:7].astype(int)
    if "total_return" in m:
        scale = 100.0 if config.TOTAL_RETURN_IN_PERCENT else 1.0
        m["r"] = m["total_return"] / scale

    dec = m[m["mon"] == 12].set_index(["ric", "year"])
    out = pd.DataFrame(index=dec.index)
    for src, dst in [("price", "price_dec"), ("market_cap", "market_cap_dec"),
                     ("shares_out", "shares_out_dec")]:
        if src in dec:
            out[dst] = dec[src]

    if "r" in m:
        g = m.groupby(["ric", "year"])["r"]
        tsr = g.apply(lambda s: np.prod(1 + s.dropna()) - 1 if s.notna().sum() == 12 else np.nan)
        out = out.join(tsr.rename("tsr_calendar_year"), how="outer")
    return out.reset_index().rename(columns={"year": "fiscal_year"})


def fetch_rate():
    df = safe_get_history(config.RATE_RIC, interval="monthly",
                          start=f"{config.START_YEAR - 1}-12-01",
                          end=f"{config.END_YEAR}-12-31", log=log, label="SE10Y")
    if df is None:
        failed.append({"what": "rate", "rics": config.RATE_RIC})
        return pd.DataFrame()
    df = df.reset_index()
    df.columns = [str(c) for c in df.columns]
    return df.rename(columns={df.columns[0]: "Date"})


def fetch_kpi():
    df = safe_get_history(config.KPI_RIC, interval="monthly",
                          start=f"{config.START_YEAR - 1}-01-01",
                          end=f"{config.END_YEAR}-12-31", log=log, label="KPI")
    if df is None:
        failed.append({"what": "kpi", "rics": config.KPI_RIC})
        return pd.DataFrame()
    df = df.reset_index()
    df.columns = ["Date", "kpi"]
    return df


def fetch_ibes(rics):
    fields = [f"{config.IBES_FIELD}(Period={p})" for p in config.IBES_PERIODS]
    frames = []
    for year in config.IBES_YEARS:
        params = {"SDate": f"{year}-12-31", "Curn": config.CURRENCY, "Scale": config.SCALE}
        for batch in batches(rics, config.BATCH_SIZE):
            df = safe_get_data(batch, fields, params, log, f"ibes {year} {batch}")
            if df is None:
                failed.append({"what": f"ibes {year}", "rics": ";".join(batch)})
                continue
            df = df.iloc[:, :1 + len(fields)].copy()
            df.columns = ["ric"] + [f"rev_consensus_{p.lower()}" for p in config.IBES_PERIODS]
            df["as_of"] = f"{year}-12-31"
            frames.append(df)
        log.info("Klart: I/B/E/S %d", year)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


# ---------------------------------------------------------------------------
# Panel
# ---------------------------------------------------------------------------
def rate_year_end(rate):
    """Räntan vid årsskiftet = decemberobservationen."""
    if rate.empty or config.RATE_FIELD not in rate:
        return pd.DataFrame()
    r = rate[["Date", config.RATE_FIELD]].copy()
    r["Date"] = pd.to_datetime(r["Date"])
    r = r[r["Date"].dt.month == 12]
    return pd.DataFrame({"fiscal_year": r["Date"].dt.year,
                         "rf_10y_dec_pct": pd.to_numeric(r[config.RATE_FIELD], errors="coerce")})


def build_panel(long, currency, yearly_mkt, companies, rate_ye):
    rics = companies["ric"].dropna().str.strip().unique()
    years = range(config.START_YEAR, config.END_YEAR + 1)
    grid = pd.MultiIndex.from_product([rics, years], names=["ric", "fiscal_year"])

    wide = long.pivot_table(index=["ric", "fiscal_year"], columns="variable",
                            values="value", aggfunc="last")
    wide = wide.reindex(grid)      # saknade år blir tomma rader, inte borttappade
    for var in config.FUNDAMENTAL_FIELDS:
        if var not in wide:
            wide[var] = np.nan
    wide = wide[list(config.FUNDAMENTAL_FIELDS)]

    pe = long.groupby(["ric", "fiscal_year"])["period_end"].max().rename("fiscal_year_end")
    panel = wide.join(pe).reset_index()
    panel = panel.merge(currency, on=["ric", "fiscal_year"], how="left")
    if not yearly_mkt.empty:
        panel = panel.merge(yearly_mkt, on=["ric", "fiscal_year"], how="left")
    if "namn" in companies:
        panel = panel.merge(companies[["ric", "namn"]], on="ric", how="left")

    if not rate_ye.empty:
        panel = panel.merge(rate_ye, on="fiscal_year", how="left")

    # Beräknade variabler (prefix calc_ så att det syns vad som är eget)
    p = panel.sort_values(["ric", "fiscal_year"])
    # Amortering saknas före ca 2009 (ingår då troligen i avskrivningarna): räknas som 0
    p["calc_dep_amort"] = p["depreciation"] + p["amortization"].fillna(0)
    p["calc_op_working_capital"] = p["receivables"] + p["inventory"] - p["payables"]
    p["calc_net_debt"] = p["total_debt"] - p["cash_st_inv"]
    p["calc_net_debt_ex_leases"] = p["calc_net_debt"] - p["lease_liabilities"].fillna(0)
    p["calc_fcf"] = p["cfo"] + p["capex"]              # capex är negativt
    p["calc_effective_tax_rate"] = p["income_tax"] / p["pretax_income"]
    p["calc_revenue_growth"] = p.groupby("ric")["revenue"].pct_change(fill_method=None)
    p["calc_ebit_margin"] = p["ebit"] / p["revenue"]
    if {"market_cap_dec", "price_dec"} <= set(p.columns):
        # Antal aktier i B-aktieekvivalenter, alla aktieslag (börsvärde / kurs)
        p["calc_implied_shares_dec"] = p["market_cap_dec"] / p["price_dec"]
    panel = p

    first = ["ric", "namn", "fiscal_year", "fiscal_year_end", "reporting_currency"]
    first = [c for c in first if c in panel]
    return panel[first + [c for c in panel.columns if c not in first]].reset_index(drop=True)


def missing_report(panel):
    vars_ = list(config.FUNDAMENTAL_FIELDS) + [c for c in
            ["price_dec", "market_cap_dec", "shares_out_dec", "tsr_calendar_year"] if c in panel]
    m = panel.melt(id_vars=["ric", "fiscal_year"], value_vars=vars_, var_name="variable")
    m = m[m["value"].isna()].drop(columns="value")
    return m.sort_values(["ric", "variable", "fiscal_year"])


def metadata_sheet():
    rows = [{"typ": "bokslut", "variabel": k, "lseg_falt": v,
             "parametrar": json.dumps(config.FUNDAMENTAL_PARAMS)}
            for k, v in config.FUNDAMENTAL_FIELDS.items()]
    rows += [{"typ": "marknad månadsvis", "variabel": k, "lseg_falt": v,
              "parametrar": json.dumps(config.MARKET_PARAMS)} for k, v in config.MARKET_FIELDS.items()]
    rows += [{"typ": "index", "variabel": r, "lseg_falt": config.INDEX_FIELD,
              "parametrar": json.dumps(config.MARKET_PARAMS)} for r in config.INDEX_RICS]
    rows += [{"typ": "ränta", "variabel": config.RATE_RIC, "lseg_falt": config.RATE_FIELD,
              "parametrar": "get_history, monthly, decemberobservation"},
             {"typ": "körning", "variabel": "tidpunkt", "lseg_falt": datetime.now().isoformat(timespec="seconds"),
              "parametrar": f"lseg-data {getattr(ld, '__version__', '?')}"}]
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-ibes", action="store_true", help="hoppa över I/B/E/S")
    args = ap.parse_args()

    for d in (config.DATA_DIR, config.RAW_DIR, config.LOG_DIR):
        d.mkdir(parents=True, exist_ok=True)

    companies, rics = load_companies()
    open_session(log)
    try:
        long = fetch_fundamentals(rics)
        currency = fetch_reporting_currency(rics)

        stocks = fetch_monthly(rics, config.MARKET_FIELDS, config.MARKET_PARAMS, "aktier")
        stocks.to_csv(config.DATA_DIR / "market_monthly_stocks.csv", index=False)
        yearly_mkt = yearly_from_monthly(stocks) if not stocks.empty else pd.DataFrame()

        index = fetch_monthly(config.INDEX_RICS, {"index_level": config.INDEX_FIELD},
                              config.MARKET_PARAMS, "index")
        if not index.empty:
            index["index_return"] = index.groupby("ric")["index_level"].pct_change()
        index.to_csv(config.DATA_DIR / "index_monthly.csv", index=False)

        rate = fetch_rate()
        rate.to_csv(config.DATA_DIR / "se10y_monthly.csv", index=False)
        fetch_kpi().to_csv(config.DATA_DIR / "kpi_monthly.csv", index=False)

        if config.FETCH_IBES and not args.no_ibes:
            fetch_ibes(rics).to_csv(config.DATA_DIR / "ibes_revenue_consensus.csv", index=False)
    finally:
        ld.close_session()

    panel = build_panel(long, currency, yearly_mkt, companies, rate_year_end(rate))
    missing = missing_report(panel)

    panel.to_csv(config.DATA_DIR / "panel.csv", index=False)
    with pd.ExcelWriter(config.DATA_DIR / "panel.xlsx", engine="openpyxl") as xw:
        panel.to_excel(xw, sheet_name="panel", index=False)
        metadata_sheet().to_excel(xw, sheet_name="metadata", index=False)
        missing.to_excel(xw, sheet_name="saknas", index=False)
    missing.to_csv(config.LOG_DIR / "missing.csv", index=False)
    pd.DataFrame(failed).to_csv(config.LOG_DIR / "failed_requests.csv", index=False)

    log.info("Panel: %d rader, %d bolag, %d kolumner", len(panel), panel["ric"].nunique(),
             panel.shape[1])
    log.info("Saknade värden: %d (se logs/missing.csv). Misslyckade anrop: %d",
             len(missing), len(failed))
    if not missing.empty:
        log.info("Saknas per variabel:\n%s", missing["variable"].value_counts().to_string())


if __name__ == "__main__":
    main()
