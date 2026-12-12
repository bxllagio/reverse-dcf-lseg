"""
STEG 13: Portföljtest med alfa (CAPM, tidsserieregression).

Varje år t = 2009-2020, per 31 december: bolagen sorteras i tre lika stora grupper
och hålls likaviktade januari-december år t+1 (månadsavkastning inkl. utdelning).
Portföljernas överavkastning skattas mot marknadens överavkastning:

    r_p − r_f = α + β·(r_m − r_f) + ε        (r_m = OMXSBGI, r_f = 3-mån statsskuldväxel)

α skild från noll testas med Newey–West-standardfel (4 laggar), för varje portfölj
och för skillnaden "mest underskattade minus mest överskattade".

Två sorteringar:
  A. GAP (som i uppdraget): implicit minus FAKTISK tillväxt. OBS: den faktiska
     tillväxten ligger i framtiden, så sorteringen använder information som ingen
     hade vid årsskiftet. Testet är beskrivande: fick bolag som marknaden
     underskattade högre avkastning året efter? Det är ingen strategi som gick att följa.
  B. MARKNAD MOT ANALYTIKER (känt vid årsskiftet): implicit tillväxt minus
     analytikernas prognos FY1→FY3. Lågt värde = marknaden mer pessimistisk än
     analytikerna. Det här är det egentliga testet av felprissättning.

Båda görs för hela urvalet och för bolag som redan var Large Cap 2009.
Sparar teknik/mellanresultat/portfoljer.xlsx och 5_uppsats/figurer/fig6_portfolios.png.
Kör:  python 2_kod/13_portfoljer.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

import config

NW_LAGS = 4
LABELS = ["Mest underskattade", "Mitten", "Mest överskattade"]
SORTS = {
    "A. Gap (implicit minus faktisk, beskrivande)": "gap",
    "B. Implicit minus analytikernas prognos (känt vid årsskiftet)": "mkt_minus_analyst",
}


def load():
    base = pd.read_csv(config.RESULTS_DIR / "implied_growth_long.csv")
    base = base[base["status"] == "ok"][["ric", "namn", "year", "gap", "implied_growth"]]
    an = pd.read_excel(config.RESULTS_DIR / "robusthet.xlsx", sheet_name="analytikerforankrad")
    base = base.merge(an[["ric", "year", "analyst_fy1_fy3"]], on=["ric", "year"], how="left")
    base["mkt_minus_analyst"] = base["implied_growth"] - base["analyst_fy1_fy3"]
    if config.URVAL == "gammalt":
        klass = pd.read_excel(config.RESULTS_DIR / "overlevnadsbias.xlsx", sheet_name="klassning_bolag")
        base = base.merge(klass[["ric", "large_cap_2009"]], on="ric", how="left")

    st = pd.read_csv(config.DATA_DIR / "market_monthly_stocks.csv")
    st["r"] = st["total_return"] / 100.0
    stock_r = st.pivot_table(index="month", columns="ric", values="r")
    idx = pd.read_csv(config.DATA_DIR / "index_monthly.csv")
    mkt = idx[idx["ric"] == ".OMXSBGI"].set_index("month")["index_return"]
    rf = pd.read_csv(config.DATA_DIR / "se3m_monthly.csv")
    rf["month"] = pd.to_datetime(rf["Date"]).dt.strftime("%Y-%m")
    rf = (rf["B_YLD_1"].fillna(rf["MID_YLD_1"]) / 100 / 12).set_axis(rf["month"])   # årsränta -> månad
    return base, stock_r, mkt, rf


def portfolio_returns(base, stock_r, sort_col):
    """Månadsavkastning per portfölj, likaviktad, hållen året efter sorteringen."""
    rows = []
    for year, g in base.dropna(subset=[sort_col]).groupby("year"):
        g = g.copy()
        g["grupp"] = pd.qcut(g[sort_col].rank(method="first"), 3, labels=LABELS)
        months = [f"{year + 1}-{m:02d}" for m in range(1, 13)]
        for lab, members in g.groupby("grupp", observed=True)["ric"]:
            cols = [c for c in members if c in stock_r.columns]
            r = stock_r.loc[stock_r.index.isin(months), cols].mean(axis=1)
            for m, v in r.items():
                rows.append({"month": m, "portfölj": lab, "r": v, "antal_bolag": len(cols)})
    return pd.DataFrame(rows).pivot(index="month", columns="portfölj", values="r")[LABELS]


def capm(y, x):
    X = sm.add_constant(x)
    r = sm.OLS(y, X, missing="drop").fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})
    return r.params["const"], r.bse["const"], r.pvalues["const"], r.params.iloc[1], int(r.nobs)


def samples(base):
    out = [("Hela urvalet", base)]
    if config.URVAL == "gammalt":
        out.append(("Redan Large Cap 2009", base[base["large_cap_2009"] == True]))
    return out


def add_ci_and_mrp(res):
    """95 % konfidensintervall för alfa per år och jämförelse med årets riskpremie (PwC, medel)."""
    import model_config as mc
    mrp = np.mean([mc.MRP_BY_YEAR[y] for y in mc.VALUATION_YEARS])
    se_y = res["Standardfel (Newey–West)"] * 12
    res["Alfa per år, nedre 95 %"] = res["Alfa per år (×12)"] - 1.96 * se_y
    res["Alfa per år, övre 95 %"] = res["Alfa per år (×12)"] + 1.96 * se_y
    res["Riskpremie per år (PwC, medel 2009–2020)"] = mrp
    res["Alfa i andel av riskpremien"] = res["Alfa per år (×12)"] / mrp
    return res


def main():
    base, stock_r, mkt, rf = load()
    rows, series = [], []
    for sort_name, col in SORTS.items():
        for sample_name, sample in samples(base):
            pr = portfolio_returns(sample, stock_r, col)
            df = pr.join(mkt.rename("mkt")).join(rf.rename("rf")).dropna()
            for lab in LABELS:
                a, se, p, b, n = capm(df[lab] - df["rf"], df["mkt"] - df["rf"])
                rows.append({"Sortering": sort_name, "Urval": sample_name, "Portfölj": lab,
                             "Alfa per månad": a, "Alfa per år (×12)": a * 12, "Standardfel (Newey–West)": se,
                             "p-värde": p, "Beta": b, "Snittavkastning per år": df[lab].mean() * 12,
                             "Antal månader": n})
            diff = df[LABELS[0]] - df[LABELS[2]]
            a, se, p, b, n = capm(diff, df["mkt"] - df["rf"])
            rows.append({"Sortering": sort_name, "Urval": sample_name,
                         "Portfölj": "Skillnad: underskattade minus överskattade",
                         "Alfa per månad": a, "Alfa per år (×12)": a * 12, "Standardfel (Newey–West)": se,
                         "p-värde": p, "Beta": b, "Snittavkastning per år": diff.mean() * 12, "Antal månader": n})
            series.append(df.assign(Sortering=sort_name, Urval=sample_name).reset_index())
    res = add_ci_and_mrp(pd.DataFrame(rows))

    out = config.RESULTS_DIR / "portfoljer.xlsx"
    with pd.ExcelWriter(out, engine="openpyxl") as xw:
        res.to_excel(xw, sheet_name="alfa", index=False)
        pd.concat(series).to_excel(xw, sheet_name="manadsavkastning", index=False)
    figure(res)
    pd.set_option("display.width", 220)
    show = res.copy()
    for c in ["Alfa per år (×12)", "Snittavkastning per år"]:
        show[c] = show[c].map(lambda v: f"{v:+.1%}")
    print(show[["Sortering", "Urval", "Portfölj", "Alfa per år (×12)", "p-värde", "Beta", "Antal månader"]]
          .round(3).to_string(index=False))
    print(f"\nSparat: {out}")


def figure(res):
    BLUE, GREEN, GRAY, INK2, GRIDC = "#2a78d6", "#008300", "#a3a29c", "#52514e", "#e4e3df"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.edgecolor": GRIDC, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.grid": True, "grid.color": GRIDC, "axes.axisbelow": True})
    sample_names = list(res["Urval"].unique())
    fig, axes = plt.subplots(2, len(sample_names), figsize=(5.5 * len(sample_names), 6.5), sharey=True,
                             squeeze=False)
    for i, sort_name in enumerate(SORTS):
        for j, sample in enumerate(sample_names):
            ax = axes[i, j]
            d = res[(res["Sortering"] == sort_name) & (res["Urval"] == sample)]
            colors = [GREEN if p < 0.05 else GRAY for p in d["p-värde"]]
            yerr = 1.96 * d["Standardfel (Newey–West)"] * 12
            labels = ["Most\nunder-\nestimated", "Middle", "Most\nover-\nestimated", "Difference"]
            ax.bar(labels, d["Alfa per år (×12)"], color=colors, yerr=yerr, capsize=3,
                   error_kw=dict(ecolor=INK2, lw=1), width=0.6)
            ax.axhline(0, color=INK2, lw=1)
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{round(v * 100) + 0:.0f}%".replace("-", "−")))
            en = {"A": "A. Sorted on the gap (descriptive)", "B": "B. Sorted on implied minus analyst forecast (known at year-end)"}
            ax.set_title(f"{en[sort_name[0]]}  |  {'Full sample' if sample == 'Hela urvalet' else 'Large Cap in 2009'}",
                         fontsize=9, loc="left", fontweight="bold")
    axes[0, 0].set_ylabel("Annual alpha")
    axes[1, 0].set_ylabel("Annual alpha")
    fig.suptitle("Portfolio test: annual CAPM alpha with 95% confidence intervals (green = significant, p < 0.05)",
                 x=0.01, ha="left", fontweight="bold", fontsize=11)
    fig.tight_layout()
    fig.savefig(config.FIGURE_DIR / "fig6_portfolios.png", dpi=200, bbox_inches="tight", facecolor="white", metadata=config.PNG_METADATA)
    plt.close(fig)


if __name__ == "__main__":
    main()
