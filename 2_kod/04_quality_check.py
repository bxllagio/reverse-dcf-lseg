"""
STEG 4: Kvalitetskontroll av data/panel.csv.

Flaggar (en rad per flagga i logs/qc_flags.csv):
  missing_year        år utan omsättning inom 2004-2025
  revenue_growth      omsättningstillväxt över +-100 %
  nonpositive_revenue omsättning <= 0
  currency_change     bolaget bytte redovisningsvaluta
  non_sek_reporting   bolaget redovisar i annan valuta än SEK (omräknat av LSEG)
  ifrs16_jump         stort hopp i nettoskuld 2018 -> 2019
  tax_rate_outlier    effektiv skattesats utanför 0-60 %
  shares_change       antal aktier (börsvärde / kurs) ändrat över +-50 %
  dual_class          bolaget har flera aktieslag (info, en rad per bolag)
Flaggor betyder "titta på detta", inte "fel". Kontrollera mot årsredovisningen
och dokumentera beslutet (behåll, korrigera, exkludera).
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import numpy as np
import pandas as pd

import config

panel = pd.read_csv(config.DATA_DIR / "panel.csv").sort_values(["ric", "fiscal_year"])
flags = []


def flag(ric, year, check, detail):
    flags.append({"ric": ric, "fiscal_year": year, "check": check, "detail": detail})


for ric, g in panel.groupby("ric"):
    g = g.set_index("fiscal_year")

    # Saknade år
    for y in g.index[g["revenue"].isna()]:
        flag(ric, y, "missing_year", "ingen omsättning")

    # Extrem tillväxt och omsättning <= 0
    growth = g["revenue"].pct_change(fill_method=None)
    for y, v in growth[growth.abs() > config.QC_GROWTH_LIMIT].items():
        flag(ric, y, "revenue_growth", f"{v:+.0%}")
    for y in g.index[g["revenue"] <= 0]:
        flag(ric, y, "nonpositive_revenue", f"{g.at[y, 'revenue']}")

    # Valuta
    if "reporting_currency" in g:
        cur = g["reporting_currency"].dropna()
        for y, prev, now in zip(cur.index[1:], cur.values[:-1], cur.values[1:]):
            if prev != now:
                flag(ric, y, "currency_change", f"{prev} -> {now}")
        non_sek = sorted(set(cur) - {"SEK"})
        if non_sek:
            flag(ric, None, "non_sek_reporting", ", ".join(non_sek))

    # IFRS 16: hopp i nettoskuld 2018 -> 2019
    y1, y0 = config.QC_IFRS16_YEAR, config.QC_IFRS16_YEAR - 1
    nd = g["calc_net_debt"]
    if y0 in nd.index and y1 in nd.index and pd.notna(nd[y0]) and pd.notna(nd[y1]):
        jump = nd[y1] - nd[y0]
        other = nd.diff().drop(index=y1, errors="ignore").abs().dropna()
        normal = other.median() if len(other) else np.nan
        rev = g.at[y1, "revenue"]
        big_vs_rev = pd.notna(rev) and rev > 0 and jump / rev > config.QC_IFRS16_REL_REVENUE
        big_vs_normal = pd.isna(normal) or jump > config.QC_IFRS16_VS_MEDIAN * normal
        if jump > 0 and big_vs_rev and big_vs_normal:
            flag(ric, y1, "ifrs16_jump",
                 f"nettoskuld {nd[y0]:,.0f} -> {nd[y1]:,.0f} MSEK (+{jump / rev:.1%} av oms.)")

    # Skattesats
    t = g["calc_effective_tax_rate"]
    for y, v in t[(t < 0) | (t > 0.60)].dropna().items():
        flag(ric, y, "tax_rate_outlier", f"{v:.0%}")

    # Antal aktier (implicit, alla aktieslag) och flera aktieslag
    if "calc_implied_shares_dec" in g:
        sc = g["calc_implied_shares_dec"].pct_change(fill_method=None)
        for y, v in sc[sc.abs() > config.QC_SHARES_CHANGE_LIMIT].items():
            flag(ric, y, "shares_change", f"{v:+.0%} (split, nyemission eller datafel?)")
    if {"calc_implied_shares_dec", "shares_out_dec"} <= set(g.columns):
        dev = (g["shares_out_dec"] / g["calc_implied_shares_dec"] - 1).abs().median()
        if pd.notna(dev) and dev > config.QC_MCAP_MISMATCH:
            flag(ric, None, "dual_class",
                 f"RIC:ens aktieslag är {1 - dev:.0%} av alla aktier: använd market_cap_dec")

out = pd.DataFrame(flags, columns=["ric", "fiscal_year", "check", "detail"])
out.to_csv(config.LOG_DIR / "qc_flags.csv", index=False)

# Kontroll av avkastningsenhet: median månadsavkastning bör vara nära 0,01
m = config.DATA_DIR / "market_monthly_stocks.csv"
if m.exists():
    tr = pd.read_csv(m)["total_return"].dropna()
    med = tr.abs().median()
    print(f"Median |månadsavkastning| i rådata: {med:.4f} "
          f"({'ser ut som procent' if med > 0.5 else 'ser ut som decimal'}; "
          f"config säger TOTAL_RETURN_IN_PERCENT={config.TOTAL_RETURN_IN_PERCENT})")

print(f"\n{len(out)} flaggor, sparade i {config.LOG_DIR / 'qc_flags.csv'}\n")
if not out.empty:
    print(out.groupby("check").agg(antal=("ric", "size"), bolag=("ric", "nunique")).to_string())
