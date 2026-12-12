"""
STEG 15: Resultatrapport som en fristående webbsida.

Skapar 5_uppsats/RESULTATRAPPORT.html. ALLA siffror läses eller räknas fram ur
resultatfilerna i teknik/mellanresultat/ och teknik/data/ (inga handskrivna tal), så
rapporten kan genereras om när resultaten ändras. Diagrammen ritas här och bäddas
in som vektorgrafik (SVG). Residual-, portfölj- och persistensfigurerna från
steg 12-14 bäddas in som bilder. Inga externa beroenden.

Kör efter steg 05-14:  python 2_kod/15_rapport.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import base64
import html
import importlib.util
import io
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

import config
import model_config as mc

spec = importlib.util.spec_from_file_location("summ", config.CODE_DIR / "09_sammanfattning.py")
summ = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summ)
rob = summ.rob

DET = config.RESULTS_DIR
OUT = config.BASE_DIR / "5_uppsats" / "RESULTATRAPPORT.html"
ALPHA = 0.05
H = mc.MAIN_HORIZON

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
GREEN, GRAY = "#008300", "#a3a29c"
INK, INK2, GRIDC = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRIDC, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRIDC, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "svg.fonttype": "path",
})
PCTF = mticker.FuncFormatter(lambda v, _: f"{round(v * 100) + 0:.0f} %".replace("-", "−"))
YEARS = list(range(2009, 2021))


# ---------------------------------------------------------------------------
# Formatering
# ---------------------------------------------------------------------------
def pct(v, plus=False, dec=1):
    if v is None or pd.isna(v):
        return "·"
    s = f"{v * 100:+.{dec}f}" if plus else f"{v * 100:.{dec}f}"
    return s.replace(".", ",").replace("-", "−") + " %"


def pp(v):
    """Procentenheter."""
    return pct(v, plus=True).replace(" %", " procentenheter")


def num(v, dec=2):
    if v is None or pd.isna(v):
        return "·"
    return f"{v:.{dec}f}".replace(".", ",").replace("-", "−")


def mkr(v):
    return f"{v:,.0f}".replace(",", " ") + " mkr"


def pval(v, why="går ej att testa"):
    if v is None or pd.isna(v):
        return f'<span class="p na">{why}</span>'
    txt = "&lt; 0,001" if v < 0.001 else "= " + num(v, 3)
    cls = "sig" if v < ALPHA else "nsig"
    return f'<span class="p {cls}">p {txt}</span>'


def is_sig(p):
    return p is not None and not pd.isna(p) and p < ALPHA


def badge(p):
    if p is None or pd.isna(p):
        return '<span class="badge na">kan inte testas</span>'
    return ('<span class="badge sig">statistiskt säkerställt</span>' if is_sig(p)
            else '<span class="badge nsig">inte statistiskt säkerställt</span>')


def badge_two(p_strong, p_strict):
    """Märkning när ett generöst och ett strängt test ger olika besked."""
    a, b = is_sig(p_strong), is_sig(p_strict)
    if a and b:
        return '<span class="badge sig">statistiskt säkerställt</span>'
    if a or b:
        return '<span class="badge part">säkerställt i ett av två test</span>'
    return '<span class="badge nsig">inte statistiskt säkerställt</span>'


def badge_n(ps):
    """Märkning när flera test ger olika besked: antal säkerställda av alla."""
    n = sum(is_sig(p) for p in ps)
    if n == len(ps):
        return '<span class="badge sig">statistiskt säkerställt i alla test</span>'
    if n:
        return f'<span class="badge part">säkerställt i {n} av {len(ps)} test</span>'
    return '<span class="badge nsig">inte statistiskt säkerställt</span>'


def nice_y(ax, axis="y"):
    """Jämna procentsteg (1, 2, 5 eller 10 procentenheter)."""
    loc = mticker.MaxNLocator(nbins=6, steps=[1, 2, 5, 10])
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_locator(loc)


def esc(s):
    return html.escape(str(s))


def svg(fig):
    buf = io.StringIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    s = buf.getvalue()
    s = s[s.index("<svg"):]
    s = s.replace('<svg ', '<svg class="chart-svg" role="img" ', 1)
    return s


def png(path):
    data = base64.b64encode(pathlib.Path(path).read_bytes()).decode()
    return f'<img class="chart-img" alt="" src="data:image/png;base64,{data}">'


def chart(title, body, how, note=""):
    n = f'<p class="note">{note}</p>' if note else ""
    cap = f'<figcaption><h4>{title}</h4></figcaption>' if title else ""
    return (f'<figure class="chart">{cap}{body}'
            f'<p class="how"><strong>Så läser du diagrammet:</strong> {how}</p>{n}</figure>')


def table(df, cls=""):
    head = "".join(f"<th>{esc(c)}</th>" for c in df.columns)
    rows = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r in df.itertuples(index=False))
    return f'<div class="table-wrap"><table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def period_shading(ax):
    ax.axvspan(2008.5, 2011.5, color="#f3f2ee", zorder=0)
    ax.axvspan(2019.5, 2020.5, color="#f3f2ee", zorder=0)
    for x, t in [(2010, "Efter finanskrisen"), (2015.5, "Lågräntetiden"), (2020, "Covid")]:
        ax.text(x, 1.01, t, transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=9, color=INK2)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load():
    D = {}
    D["base"] = pd.read_csv(DET / "implied_growth_long.csv")
    D["ok"] = D["base"][D["base"]["status"] == "ok"].copy()
    D["companies"] = pd.read_excel(config.COMPANIES_FILE)
    D["main"] = summ.stats_rows(D["ok"], "gap", "bas")
    rb = pd.read_excel(DET / "robusthet.xlsx", sheet_name=None)
    D["rob_tests"], D["anchored"], D["infl"] = rb["test"], rb["analytikerforankrad"], rb["inflationsjusterad"]
    D["reg"] = pd.read_excel(DET / "regression.xlsx", sheet_name=None)
    D["res"] = pd.read_excel(DET / "residualanalys.xlsx", sheet_name="test")
    D["surv"] = pd.read_excel(DET / "overlevnadsbias.xlsx", sheet_name=None)
    D["port"] = pd.read_excel(DET / "portfoljer.xlsx", sheet_name="alfa")
    D["pers"] = pd.read_excel(DET / "persistens.xlsx", sheet_name="ar1")
    D["till"] = pd.read_excel(DET / "tillagg.xlsx", sheet_name=None)
    OLD = config.MELLANRESULTAT_DIR / "gammalt"
    D["old_base"] = pd.read_csv(OLD / "implied_growth_long.csv")
    D["old_ok"] = D["old_base"][D["old_base"]["status"] == "ok"].copy()
    D["old_main"] = summ.stats_rows(D["old_ok"], "gap", "gammalt")
    D["surv_old"] = pd.read_excel(OLD / "overlevnadsbias.xlsx", sheet_name=None)
    D["jmf"] = pd.read_excel(config.MELLANRESULTAT_DIR / "jamforelse_urval.xlsx", sheet_name=None)
    D["pit"] = pd.read_excel(config.PIT_FILE, sheet_name="urval")
    D["sens"] = {"Bas: PwC-premie per år": D["main"]}
    for sfx, name in [("_mrp_fast_6pct", "Fast riskpremie 6 %"), ("_rf_golv_2pct", "Räntegolv 2 %"),
                      ("_utan_B", "Utan grupp B"), ("_horisont_5", "Prognoshorisont 5 år"),
                      ("_roic_hist", "Historisk ROIC i terminalperioden"),
                      ("_full_tillvaxt_scania_ica", "Scania och ICA med tillväxt efter avnoteringen")]:
        d = pd.read_csv(DET / f"implied_growth_long{sfx}.csv")
        D["sens"][name] = summ.stats_rows(d[d["status"] == "ok"], "gap", sfx)
    ub = D["base"].copy()
    above = ub["status"] == "ev_above_model_max"
    ub.loc[above, "gap"] = mc.SOLVER_BOUNDS[1] - ub.loc[above, f"realized_cagr_{H}y"]
    D["sens"][f"Över övre gränsen satt till +{mc.SOLVER_BOUNDS[1]:.0%}"] = summ.stats_rows(
        ub[(ub["status"] == "ok") | above], "gap", "ub")
    keep = ~D["ok"]["forsvinner_inom_horisont"].astype(bool) & ~D["ok"]["stor_handelse_inom_horisont"].astype(bool)
    D["sens"]["Utan avkortad faktisk tillväxt"] = summ.stats_rows(D["ok"][keep], "gap", "trunk")
    D["sens"]["Real tillväxt (inflation 2 %)"] = summ.stats_rows(D["infl"], "gap_inflation_adj", "infl")
    a = D["anchored"]
    D["an_anchor"] = summ.stats_rows(a[a["status_anchored"] == "ok"], "gap_after_fy3", "anch")
    D["an_2y"] = summ.stats_rows(a, "analyst_gap_2y", "anal")
    return D


def row(df, period):
    return df[df["Period"].str.startswith(period)].iloc[0]


P_CL = "p-värde, klustrade standardfel (bolag och år)"
P_YT = "p-värde, t-test på årsmedianer"
P_NW = "p-värde, Newey–West på årsmedianer"


def sakert(p):
    return "statistiskt säkerställt" if is_sig(p) else "inte statistiskt säkerställt"


def riktning(v, neg="lägre", pos="högre"):
    return neg if v < 0 else pos


def old_split(D):
    """Gamla urvalet: redan Large Cap 2009 (Nasdaqs lista) mot växte in senare."""
    sv = D["surv_old"]["sammanfattning"]
    sv = sv[sv["definition"].str.contains("huvudmått")].set_index("grupp")
    dt = D["surv_old"]["skillnadstest"]
    dt = dt[dt["definition"].str.contains("huvudmått")].iloc[0]
    return sv, dt


# ---------------------------------------------------------------------------
# Avsnitt
# ---------------------------------------------------------------------------
def sec_summary(D):
    m, o = D["main"], D["old_main"]
    allr, crisis, low, cov = row(m, "Alla år"), row(m, "2009"), row(m, "2012"), row(m, "2020")
    oall = row(o, "Alla år")
    sv, dt = old_split(D)
    port = D["port"]
    pb = port[(port["Sortering"].str.startswith("B")) & (port["Urval"] == "Hela urvalet") &
              (port["Portfölj"].str.startswith("Skillnad"))].iloc[0]
    floor_low = row(D["sens"]["Räntegolv 2 %"], "2012")
    h5 = row(D["sens"]["Prognoshorisont 5 år"], "Alla år")
    cards = [
        (f"Implicit minus faktisk tillväxt: {pp(allr['Median'])} i median",
         f"I huvudurvalet, alla bolag som var Large Cap vid respektive årsskifte, var mediangapet (implicit minus faktisk "
         f"tillväxt) {pp(allr['Median'])} per år under 2009–2020. Testerna gäller medelvärden: "
         f"medelvärdet av alla bolagsår är {pp(allr['Medelvärde'])} (klustrade standardfel, t(11): {pval(allr[P_CL])}). "
         f"Medelvärdet av årsmedianerna är {pp(allr['Medel av årsmedianer'])} (t-test på årsmedianer: {pval(allr[P_YT])}; "
         f"Newey–West, 4 laggar: {pval(allr[P_NW])}).",
         ("n", [allr[P_CL], allr[P_YT], allr[P_NW]])),
        ("Skillnaden mellan perioderna",
         f"2009–2011 var gapet {pp(crisis['Median'])} och 2012–2019 {pp(low['Median'])} i median "
         f"({pval(crisis[P_CL])} respektive {pval(low[P_CL])} med klustrade standardfel). 2020 ({pp(cov['Median'])}) är ett enda år och kan inte testas.",
         crisis[P_CL]),
        ("Jämförelse mellan urvalen",
         f"I det gamla urvalet, dagens 45 storbolag, är mediangapet {pp(oall['Median'])} mot {pp(allr['Median'])} i huvudurvalet "
         "(en beskrivande jämförelse, inget test). "
         f"Där är gapet {pp(sv.loc['växte in senare', 'median_gap'])} för bolag som växte in i Large Cap efter 2009 och "
         f"{pp(sv.loc['redan Large Cap', 'median_gap'])} för dem som redan var stora. Skillnaden mellan grupperna är "
         f"{pp(dt['skattning'])} i medelvärde ({pval(dt['p'])}).",
         dt["p"]),
        ("Ingen felprissättning som gick att tjäna pengar på" if not (is_sig(pb["p-värde"]) and pb["Alfa per år (×12)"] > 0)
         else "Felprissättningen gick att utnyttja",
         f"Bolag där marknaden var mer pessimistisk än analytikerna gav en skillnad i riskjusterad avkastning året efter på "
         f"{pct(pb['Alfa per år (×12)'], True)} per år ({pval(pb['p-värde'])}).",
         pb["p-värde"]),
        ("Resultatet beror på avkastningskrav och horisont",
         f"Under lågräntetiden var gapet {pp(low['Median'])} i basen men {pp(floor_low['Median'])} med ett räntegolv på 2 %. "
         f"Med fem prognosår i stället för tio blir gapet {pp(h5['Median'])} för alla år. Implicit tillväxt kan bara mätas givet modellens antaganden.",
         None),
    ]
    html_cards = "".join(
        f'<div class="card"><div class="card-num">{i}</div><h3>{t}</h3><p>{b}</p>'
        f'{badge_n(p[1]) if isinstance(p, tuple) else (badge(p) if p is not None else "")}</div>'
        for i, (t, b, p) in enumerate(cards, 1))
    return f'<section id="sammanfattning"><h2>1. Sammanfattning</h2><div class="cards">{html_cards}</div></section>'


def sec_how(D):
    ok = D["ok"]
    cand = ok[(ok["year"] == 2014) & (ok["grupp"] == "A")].copy()
    target = ok["gap"].median()
    ex = cand.iloc[(cand["gap"] - target).abs().argmin()]
    flow = ('<div class="flow"><div class="step"><span>1</span>Börsvärde och skulder 31 december</div>'
            '<div class="arrow">→</div><div class="step"><span>2</span>Modellen räknar baklänges: vilken tillväxt motiverar priset?</div>'
            '<div class="arrow">→</div><div class="step"><span>3</span>Implicit tillväxt</div>'
            '<div class="arrow">→</div><div class="step"><span>4</span>Jämförs med faktisk tillväxt de följande fem åren</div></div>')
    ex_rows = pd.DataFrame([
        ("Börsvärde 31 dec " + str(int(ex["year"])) + " (alla aktieslag)", mkr(ex["market_cap"])),
        ("+ Nettoskuld och minoritetsintressen", mkr(ex["net_debt"] + ex["minority"])),
        ("= Företagsvärde (det marknaden betalar för verksamheten)", mkr(ex["ev_market"])),
        (f"Omsättning senaste kända år ({int(ex['base_fiscal_year'])})", mkr(ex["revenue_base"])),
        ("Normal rörelsemarginal (snitt tre år)", pct(ex["margin"])),
        (f"Avkastningskrav: ränta {pct(ex['rf'])} + beta {num(ex['beta'])} × riskpremie {pct(ex['mrp'])}, vägt med lån",
         pct(ex["wacc"])),
        ("<strong>Implicit tillväxt: den takt som gör att modellens värde blir lika med företagsvärdet</strong>",
         f"<strong>{pct(ex['implied_growth'], True)} per år</strong>"),
        (f"Faktisk tillväxt per år de följande fem åren", pct(ex[f"realized_cagr_{H}y"], True)),
        ("<strong>Gap (implicit minus faktisk)</strong>", f"<strong>{pp(ex['gap'])}</strong>"),
    ], columns=["Steg", "Värde"])
    verdict = "pessimistisk" if ex["gap"] < 0 else "optimistisk"
    return (f'<section id="metod"><h2>2. Så fungerar studien</h2>'
            "<p>Priset på en aktie speglar vad investerarna tror om bolagets framtid. Vanligtvis räknar man fram ett värde "
            "utifrån en prognos. Här gör vi tvärtom: vi utgår från priset och räknar ut vilken tillväxt i omsättning som "
            "krävs för att priset ska vara rimligt. Det kallas <em>reverse DCF</em> (omvänd kassaflödesvärdering).</p>"
            f"{flow}"
            f"<h3>Räkneexempel: {esc(ex['namn'])} {int(ex['year'])}</h3>{table(ex_rows, 'example')}"
            f"<p>Börsen prissatte alltså {esc(ex['namn'])} som om omsättningen skulle växa med {pct(ex['implied_growth'], True)} "
            f"per år. Den växte med {pct(ex[f'realized_cagr_{H}y'], True)}. Marknaden var i det här fallet {verdict}. "
            "Exemplet är det bolagsår 2014 i grupp A vars gap ligger närmast medianen för hela studien.</p></section>")


def sec_data(D):
    base, pit = D["base"], D["pit"]
    per_year = pit.groupby("year")["ric"].nunique()
    fall = base["status"].map(lambda s: summ.STATUS_SV.get(s, "Saknar indata (utdelning eller återköp)")).value_counts()
    fall_df = pd.DataFrame({"Utfall": fall.index, "Antal bolagsår": fall.values})
    n_drop = int((base["status"] != "ok").sum())
    ok = D["ok"]
    n_exit = int(ok["forsvinner_inom_horisont"].astype(bool).sum())
    n_event = int(ok["stor_handelse_inom_horisont"].astype(bool).sum())
    n_short = int(base["for_kort_faktisk_horisont"].astype(bool).sum())
    n_old_in = int((pit["gammalt_urval"] == "ja").groupby(pit["ric"]).first().sum())
    return (f'<section id="data"><h2>3. Urval och data</h2>'
            "<h3>Huvudurvalet: point-in-time</h3>"
            f"<p>För varje 31 december {YEARS[0]}–{YEARS[-1]} ingår alla bolag med primärnotering på Nasdaq Stockholm Large Cap "
            f"den dagen, även bolag som senare avnoterats, köpts upp eller flyttats ned. Det blir <strong>{pit['ric'].nunique()} bolag "
            f"och {len(pit)} bolagsår</strong>, från {per_year.min()} bolag per år till {per_year.max()}. Banker, försäkringsbolag, "
            "fastighetsbolag, investmentbolag och bolag med säte eller primärnotering utomlands ingår inte.</p>"
            "<ul><li><strong>Källa:</strong> Nasdaqs officiella förteckning <em>The Nordic List</em> för varje årsskifte, "
            "och för 2012, där ingen lista finns bevarad, Nasdaqs meddelanden om segmentöversynerna.</li>"
            f"<li><strong>Bolag som försvinner inom fem år</strong> får faktisk tillväxt till sista tillgängliga år ({n_exit} bolagsår med lösning). "
            f"<strong>Mycket stora händelser</strong> (över 50 % av omsättningen) avkortas till året före händelsen ({n_event} bolagsår). "
            f"Avkortningar kortare än {mc.MIN_TRUNCATED_YEARS} år faller bort ({n_short} bolagsår). Resultaten visas också utan dem.</li></ul>"
            "<h3>Jämförelse: det gamla urvalet</h3>"
            f"<p>De 45 bolag som i dag är noterade på Large Cap och har varit noterade sedan 2004. {n_old_in} av dem finns också i "
            "huvudurvalet, men bara de år de faktiskt var Large Cap.</p>"
            "<h3>Datakällor</h3><ul><li>LSEG Workspace: årsbokslut (som de ursprungligen rapporterades), börskurser, börsvärde, "
            "utdelningar, återköp, analytikerprognoser, räntor, KPI, bransch och förvärv. Avnoterade bolag har egna LSEG-koder.</li>"
            "<li>Bolagens årsredovisningar och pressmeddelanden: luckor i LSEG-datan, antal aktier per aktieslag och storleken på "
            "strukturhändelser, med källa och sidnummer per värde.</li>"
            "<li>Nasdaq: vilka bolag som var Large Cap. PwC:s riskpremiestudie: marknadens riskpremie per år.</li></ul>"
            f"<h3>Bortfall</h3><p>Huvudurvalet har {len(base)} bolagsår. För {n_drop} av dem finns ingen entydig lösning eller saknas "
            f"indata, och de ingår inte i resultaten.</p>{table(fall_df)}</section>")


def sec_assumptions(D):
    rate = pd.read_csv(config.DATA_DIR / "se10y_monthly.csv")
    rate["Date"] = pd.to_datetime(rate["Date"])
    dec = rate[rate["Date"].dt.month == 12].set_index(rate[rate["Date"].dt.month == 12]["Date"].dt.year)
    rf = {y: next((dec.loc[y, c] for c in mc.RATE_COLUMNS if pd.notna(dec.loc[y, c])), np.nan) / 100 for y in YEARS}
    mrp = {y: mc.MRP_BY_YEAR[y] for y in YEARS}
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.plot(YEARS, [mrp[y] for y in YEARS], color=BLUE, lw=2, marker="o", ms=6, mec="white", mew=1.5, label="Riskpremie (PwC)")
    ax.plot(YEARS, [rf[y] for y in YEARS], color=ORANGE, lw=2, marker="o", ms=6, mec="white", mew=1.5, label="10-årig statsränta")
    for series, name in [(mrp, "Riskpremie (PwC)"), (rf, "10-årig statsränta")]:
        ax.text(2020.3, series[2020], name, va="center", fontsize=9)
    ax.set_xlim(2008.5, 2022.8)
    ax.set_xticks(YEARS)
    ax.yaxis.set_major_formatter(PCTF)
    ax.set_ylabel("Procent per år")
    ax.set_xlabel("År (31 december)")
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    ch = chart("Riskpremie och statsränta per år", svg(fig),
               "Avkastningskravet för en genomsnittlig aktie är ungefär räntan plus riskpremien. När räntan föll mot noll "
               "steg PwC:s riskpremie, så kravet sjönk mindre än räntan.")
    surv = D["base"].groupby(["ric", "namn"])["unlisted_share_frac"].max().reset_index(name="andel_onoterade")
    n_unl = int((surv["andel_onoterade"] > 0.005).sum())
    top = surv.sort_values("andel_onoterade", ascending=False).head(3)
    top_txt = ", ".join(f"{esc(r.namn)} {pct(r.andel_onoterade, dec=0)}" for r in top.itertuples())
    items = [
        ("Avkastningskrav", "Vägd kapitalkostnad: aktieägarnas krav enligt CAPM (statsränta plus beta gånger PwC:s riskpremie) "
                            "och lånekostnad efter skatt."),
        ("Prognosperiod", f"{mc.FORECAST_YEARS} år med egen tillväxttakt. Det är den takten som löses ut."),
        ("Evig tillväxt", f"{pct(mc.TERMINAL_GROWTH)} per år efter prognosperioden, i linje med inflationsmålet. "
                          "Den tillväxten antas inte skapa något extra värde (avkastning på ny kapital = avkastningskravet)."),
        ("Rörelsemarginal", f"Bolagets genomsnitt de {mc.MARGIN_YEARS} senaste kända åren."),
        ("Onoterade aktieslag", f"LSEG:s börsvärde räknar bara noterade aktier. För {n_unl} bolag med onoterade aktieslag "
                                f"har börsvärdet räknats upp med andelen ur årsredovisningen (störst: {top_txt}). Ändrades "
                                "aktiestrukturen under perioden används andelen för varje år."),
        ("Utdelningar och återköp", "Nettoskulden kommer från senaste kända bokslut. Utdelningar och återköp som betalats ut "
                                    "efter bokslutet och före värderingsdagen läggs till."),
        ("Skatt", "Den bolagsskatt som var beslutad vid värderingsdagen för varje framtida år."),
        ("Bara känd information", f"Ett bokslut räknas som känt först {mc.INFO_LAG_MONTHS} månader efter räkenskapsårets slut."),
    ]
    dl = "".join(f"<dt>{t}</dt><dd>{d}</dd>" for t, d in items)
    return f'<section id="antaganden"><h2>4. Antaganden</h2><dl class="facts">{dl}</dl>{ch}</section>'


def stats_table(df):
    out = pd.DataFrame({
        "Period": df["Period"],
        "Bolagsår": df["Antal bolagsår"].map(lambda v: "·" if pd.isna(v) else f"{int(v)}"),
        "Median gap": df["Median"].map(lambda v: pct(v, True)),
        "Medelvärde gap (testas av klustertestet)": df["Medelvärde"].map(lambda v: pct(v, True)),
        "Medel av årsmedianer (testas av t-test och Newey–West)": df["Medel av årsmedianer"].map(lambda v: pct(v, True)),
        "Andel optimistiska": df["Andel optimistiska"].map(lambda v: pct(v, dec=0)),
        "Klustrade standardfel": [pval(v, "går ej att testa (ett år)") for v in df[P_CL]],
        "t-test årsmedianer": [pval(v, "går ej att testa (ett år)" if str(p).startswith("2020") else "·")
                               for v, p in zip(df[P_YT], df["Period"])],
        "Newey–West": [pval(v, "endast hela perioden") for v in df[P_NW]],
    })
    return table(out) + ('<p class="note">Medianen beskriver det typiska bolaget. Testerna gäller medelvärden: '
                         'klustertestet medelvärdet av alla bolagsår, t-testet och Newey–West medelvärdet av årsmedianerna. '
                         'Newey–West görs bara för alla år tillsammans och endast hela perioden kan testas så. '
                         't-test på årsmedianer kräver minst tre år. 2020 är ett enda år och går inte att testa.</p>')


def sec_main(D):
    ok = D["ok"]
    g = ok.groupby("year")["gap"]
    med, q1, q3 = g.median(), g.quantile(0.25), g.quantile(0.75)
    fig, ax = plt.subplots(figsize=(8, 4))
    period_shading(ax)
    ax.fill_between(YEARS, q1.reindex(YEARS), q3.reindex(YEARS), color=BLUE, alpha=0.15, lw=0, label="Mittersta hälften av bolagen")
    ax.plot(YEARS, med.reindex(YEARS), color=BLUE, lw=2, marker="o", ms=6, mec="white", mew=1.5, label="Median")
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks(YEARS)
    ax.yaxis.set_major_formatter(PCTF)
    ax.set_ylabel("Gap (implicit minus faktisk)")
    ax.set_xlabel("Värderingsår (31 december)")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    line = chart("Gap per år", svg(fig),
                 "Under nollinjen förutsatte börsen lägre tillväxt än den som blev av. Linjen är medianbolaget, "
                 "det skuggade bandet visar var den mittersta hälften av bolagen ligger.")

    pm = D["reg"]["periodmedel"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    colors = [GREEN if (p < ALPHA and n > 1) else GRAY for p, n in zip(pm["p-värde"], pm["Antal år"])]
    x = np.arange(len(pm))
    ax.bar(x, pm["Medelvärde gap"], color=colors, width=0.55)
    ax.errorbar(x, pm["Medelvärde gap"], yerr=[pm["Medelvärde gap"] - pm["Nedre 95 %"], pm["Övre 95 %"] - pm["Medelvärde gap"]],
                fmt="none", ecolor=INK2, capsize=4, lw=1)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{p}\n({n} år)" for p, n in zip(pm["Period"], pm["Antal år"])])
    ax.yaxis.set_major_formatter(PCTF)
    ax.set_ylabel("Medelvärde gap")
    ax.grid(axis="x", visible=False)
    bar = chart("Gap per period med 95 % konfidensintervall", svg(fig),
                "Stapeln är genomsnittligt gap, strecket visar osäkerheten. Korsar strecket nollinjen kan gapet vara slump. "
                "Grön stapel = statistiskt säkerställt, grå = inte säkerställt.",
                "Konfidensintervallen bygger på standardfel klustrade på bolag och år. 2020 är ett enda år, så dess intervall går inte att tolka och stapeln visas grå.")
    return (f'<section id="huvudresultat"><h2>5. Huvudresultat</h2>{line}{bar}'
            f"<h3>Tabell: gap per period</h3>{stats_table(D['main'])}</section>")


def sec_stats(D):
    from rdcf.ekonometri import GROUP_VAR
    reg, info = D["reg"]["koefficienter"], D["reg"]["modellinfo"]
    keep = [v for v in reg["Variabel"].drop_duplicates() if not v.startswith("Bransch")]
    names = {"Log börsvärde": "Bolagets storlek (log börsvärde)"}
    models = list(reg["Modell"].unique())
    rows = []
    for v in keep:
        r = {"Förklaring": ("Utgångsläge: " + v[v.find("(") + 1:-1]) if v.startswith("Konstant") else names.get(v, v)}
        for m in models:
            x = reg[(reg["Modell"] == m) & (reg["Variabel"] == v)]
            if len(x):
                x = x.iloc[0]
                b = x["Koefficient"]
                if v == "Riskfri ränta":
                    coef = f"{pp(b * 0.01)} per procentenhet högre ränta"
                elif v == "Log börsvärde":
                    coef = f"{pp(b * np.log(2))} om bolaget är dubbelt så stort"
                elif v == "Förvärvsintensitet":
                    coef = f"{pp(b * 0.10)} om förvärven är 10 % av omsättningen"
                else:
                    coef = pp(b)
                p_cell = pval(x["p-värde Klustrade"])
                if v == "Covid 2020":
                    p_cell = '<span class="p na">ett år, kan inte testas</span>'
                if v.startswith("Konstant") and m.startswith("(3)"):
                    coef, p_cell = "saknar egen tolkning (beror på kontrollvariablerna)", ""
                r[m] = f"{coef}<br>{p_cell}"
            else:
                r[m] = "·"
        rows.append(r)
    # konstanterna har olika namn per modell: slå ihop till en rad
    const_rows = [r for r in rows if r["Förklaring"].startswith("Utgångsläge")]
    if len(const_rows) > 1:
        merged = {"Förklaring": "Utgångsläge (konstant)"}
        for m in models:
            merged[m] = next((r[m] for r in const_rows if r.get(m, "·") != "·"), "·")
        rows = [merged] + [r for r in rows if not r["Förklaring"].startswith("Utgångsläge")]
    rows.append({"Förklaring": "Bransch (dummies)", **{m: ("ingår" if m.startswith("(3)") else "·") for m in models}})
    rows.append({"Förklaring": "Antal bolagsår / förklaringsgrad (R²)",
                 **{m: f"{int(i['Antal bolagsår'])} / {num(i['R²'], 2)}" for m, i in zip(models, info.to_dict('records'))}})
    regtab = table(pd.DataFrame(rows), "reg")
    g2 = reg[(reg["Modell"] == models[1]) & (reg["Variabel"] == GROUP_VAR)].iloc[0]
    g3 = reg[(reg["Modell"] == models[2]) & (reg["Variabel"] == GROUP_VAR)].iloc[0]
    m3k = reg[(reg["Modell"] == models[2]) & (reg["Variabel"] == "Krisen 2009–2011")].iloc[0]
    m3a = reg[(reg["Modell"] == models[2]) & (reg["Variabel"] == "Förvärvsintensitet")].iloc[0]
    res = D["res"].set_index("Test")
    bp = res.loc["Breusch–Pagan (heteroskedasticitet)"]
    dw = res.loc["Durbin–Watson inom bolag", "Teststorhet"]
    rho = res.loc["Korrelation med föregående års residual (samma bolag)", "Teststorhet"]
    runs = res.loc["Runs-test inom bolag (z-värde)"]
    return (f'<section id="statistik"><h2>6. Statistisk säkerhet</h2>'
            "<p>Ett p-värde anger hur troligt det är att få ett så stort gap av ren slump om det egentliga gapet är noll. "
            f"Under {num(ALPHA, 2)} räknas resultatet här som <span class='p sig'>statistiskt säkerställt</span>. Annars visas det i "
            "<span class='p nsig'>grått</span>.</p>"
            "<h3>Tre sätt att räkna, från generöst till strängt</h3><ul>"
            "<li><strong>Newey–West på årsmedianer:</strong> varje år räknas som en observation, med hänsyn till att femårsperioderna överlappar. Görs för alla år samtidigt.</li>"
            "<li><strong>Klustrade standardfel:</strong> använder alla bolagsår men tar hänsyn till att samma bolag finns med flera år och att alla bolag samma år påverkas av samma konjunktur.</li>"
            "<li><strong>t-test på årsmedianer:</strong> strängast. Perioden efter finanskrisen har då bara tre observationer.</li></ul>"
            "<h3>Regression med dummyvariabler</h3>"
            "<p>Regressionen jämför varje period och gruppen av bolag med ett utgångsläge (lågräntetiden). Varje cell visar skillnaden "
            "mot utgångsläget och p-värdet med klustrade standardfel.</p>"
            f"{regtab}"
            "<ul>"
            f"<li><strong>{GROUP_VAR}:</strong> gapet skiljer sig med {pp(g2['Koefficient'])} i modell (2) ({pval(g2['p-värde Klustrade'])}) "
            f"och {pp(g3['Koefficient'])} med kontrollvariabler i modell (3) ({pval(g3['p-värde Klustrade'])}).</li>"
            f"<li><strong>Krisen</strong> är {pp(m3k['Koefficient'])} ({pval(m3k['p-värde Klustrade'])}) när räntan hålls konstant. "
            "Räntan ingår dock själv i avkastningskravet, så det resultatet är villkorat på modellen.</li>"
            f"<li><strong>Förvärv:</strong> koefficienten motsvarar {pp(m3a['Koefficient'] * 0.10)} om förvärven är 10 % av omsättningen "
            f"({pval(m3a['p-värde Klustrade'])}). Köpt tillväxt ingår i den faktiska tillväxten men inte i bolagens investeringar.</li>"
            "<li><strong>Covid</strong> är ett enda år, så dess klustrade p-värde kan inte tolkas.</li>"
            "<li>p-värdena med klustrade standardfel bygger på t-fördelningen med 11 frihetsgrader (12 år minus 1), som Cameron och Miller (2015) rekommenderar vid få kluster.</li></ul>"
            "<h3>Residualanalys: varför klustrade standardfel behövs</h3>"
            f"<p>Residualen är det regressionen inte förklarar. Ett bolags residual hänger starkt ihop med samma bolags residual året innan "
            f"(korrelation {num(rho)}, Durbin–Watson {num(dw)}, där 2 betyder inget samband). Runs-testet visar att residualerna byter tecken "
            f"mer sällan än slumpen skulle ge ({pval(runs['p-värde'])}). Spridningen skiljer sig något mellan bolagsår (Breusch–Pagan {pval(bp['p-värde'])}). "
            "Vanliga standardfel förutsätter oberoende observationer och blir därför för små. Därför bygger rapportens slutsatser på klustrade standardfel.</p>"
            + chart("", png(config.FIGURE_DIR / "fig5_residuals.png"),
                    "Till vänster och i mitten syns om felen är jämnt spridda. Till höger: ligger punkterna längs en stigande linje "
                    "hänger ett bolags fel ihop från år till år.")
            + "</section>")


def sec_surv(D):
    jm, py = D["jmf"]["jamforelse"], D["jmf"]["per_ar"]
    fig, ax = plt.subplots(figsize=(8, 4))
    period_shading(ax)
    for col, color, name in [("Median gap point-in-time", BLUE, "Point-in-time (huvudurval)"),
                             ("Median gap gamla urvalet", ORANGE, "Gamla urvalet (dagens 45 storbolag)")]:
        ax.plot(py["År"], py[col], color=color, lw=2, marker="o", ms=6, mec="white", mew=1.5, label=name)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks(YEARS)
    nice_y(ax)
    ax.yaxis.set_major_formatter(PCTF)
    ax.set_ylabel("Gap (median)")
    ax.set_xlabel("Värderingsår (31 december)")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    ch = chart("Gap per år i de två urvalen", svg(fig),
               "Skillnaden mellan linjerna visar vad urvalet i sig gör med resultatet.")
    rows = []
    for r in jm.to_dict("records"):
        rows.append({"Urval / grupp": r["Urval / grupp"], "Bolag": r["Bolag"], "Bolagsår med lösning": r["Bolagsår med lösning"],
                     "Median gap": pct(r["Median gap alla år"], True), "Medelvärde gap": pct(r["Medel gap alla år"], True),
                     "Klustrade standardfel": pval(r.get("p kluster t(G-1)")), "Newey–West": pval(r.get("p Newey-West 4 laggar"))})
    sv, dt = old_split(D)
    sv_all = D["surv_old"]["sammanfattning"]
    dts = D["surv_old"]["skillnadstest"].set_index("definition")
    rows2 = []
    for r in sv_all.itertuples():
        rows2.append({"Large Cap mätt": r.definition, "Grupp": r.grupp, "Bolag": r.bolag,
                      "Median gap": pct(r.median_gap, True), "Medelvärde gap": pct(r.medel_gap, True),
                      "Skillnad (medel), p-värde": f"{pp(dts.loc[r.definition, 'skattning'])}, {pval(dts.loc[r.definition, 'p'])}"
                      if r.grupp == "växte in senare" else ""})
    ps = D["surv"]["skillnadstest"].iloc[0]
    return (f'<section id="overlevnadsbias"><h2>7. Urvalet och överlevnadsbias</h2>'
            "<p>Det gamla urvalet består av bolag som är stora i dag. Bolag som växte mer än väntat har därför större chans att vara med, "
            "vilket drar mot pessimism. Huvudurvalet tar i stället med alla bolag som var Large Cap vid varje årsskifte.</p>"
            + ch + "<h3>Jämförelse mellan urvalen</h3>" + table(pd.DataFrame(rows)) +
            "<p class='note'>\"Bara i point-in-time\" är bolag som var Large Cap då men inte finns i dag, eller som inte uppfyllde kravet "
            "på notering sedan 2004. \"Bara i gamla urvalet\" är bolagsår då bolaget ännu inte var Large Cap.</p>"
            "<h3>Inom det gamla urvalet: redan stora mot växte in senare</h3>"
            f"<p>Skillnaden testas direkt med en dummy och klustrade standardfel. Med Nasdaqs lista som definition är skillnaden "
            f"{pp(dt['skattning'])} ({pval(dt['p'])}), {sakert(dt['p'])}.</p>" + table(pd.DataFrame(rows2)) +
            "<h3>Inom huvudurvalet: bolag som försvinner inom fem år</h3>"
            f"<p>Bolagsår där bolaget avnoteras eller köps upp inom fem år har ett gap som i medelvärde skiljer sig med "
            f"{pp(ps['skattning'])} från övriga ({pval(ps['p'])}, {ps['bolag_i_gruppen']} bolag).</p></section>")


def sec_analysts(D):
    a2, aa = D["an_2y"], D["an_anchor"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    per = ["2009", "2012", "2020"]
    labels = ["2009–2011", "2012–2019", "2020"]
    x = np.arange(3)
    for off, df, color, name in [(-0.18, a2, AQUA, "Analytikerna mot faktisk tillväxt (2 år)"),
                                 (0.18, aa, BLUE, "Marknaden bortom analytikernas horisont")]:
        ax.bar(x + off, [row(df, p)["Median"] for p in per], width=0.34, color=color, label=name)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.yaxis.set_major_formatter(PCTF)
    nice_y(ax)
    ax.yaxis.set_major_formatter(PCTF)
    ax.set_ylabel("Gap (median)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False, fontsize=9)
    ch = chart("Analytiker och marknad per period", svg(fig),
               "Gröna staplar: hur fel analytikernas tvåårsprognos var. Blå staplar: marknadens förväntan för år 4–10, "
               "när analytikernas prognos används för de första åren. Under noll = för låg förväntan.")
    t1 = stats_table(a2.assign(Period="Analytiker: " + a2["Period"]))
    t2 = stats_table(aa.assign(Period="Marknaden år 4–10: " + aa["Period"]))
    return (f'<section id="analytiker"><h2>8. Analytikerjämförelsen</h2>'
            "<p>Analytikernas prognoser beror inte på något antaget avkastningskrav. Jämförelsen visar därför om resultaten "
            "håller även utan de antagandena. Analytikerna jämförs med faktisk tillväxt över samma två år. Marknaden jämförs med "
            "tillväxten efter analytikernas horisont, så att tidsperioderna inte blandas.</p>" + ch + t1 + t2 + "</section>")


def sec_portfolios(D):
    p = D["port"]
    pb = p[(p["Sortering"].str.startswith("B")) & (p["Urval"] == "Hela urvalet")].set_index("Portfölj")
    pa = p[(p["Sortering"].str.startswith("A")) & (p["Urval"] == "Hela urvalet")].set_index("Portfölj")
    diff = "Skillnad: underskattade minus överskattade"
    rows = [{"Sortering": r["Sortering"].split(" (")[0], "Portfölj": r["Portfölj"],
             "Alfa per år": pct(r["Alfa per år (×12)"], True),
             "95 % intervall": f"{pct(r['Alfa per år, nedre 95 %'], True)} till {pct(r['Alfa per år, övre 95 %'], True)}",
             "Alfa i andel av riskpremien": pct(r["Alfa i andel av riskpremien"], True, dec=0),
             "Beta": num(r["Beta"]), "Signifikans": pval(r["p-värde"])}
            for r in p[p["Urval"] == "Hela urvalet"].to_dict("records")]
    mrp = p["Riskpremie per år (PwC, medel 2009–2020)"].iloc[0]
    ch = chart("", png(config.FIGURE_DIR / "fig6_portfolios.png"),
               "Stapeln är avkastningen utöver vad marknadsrisken motiverar, per år, med 95 % konfidensintervall. Grön = statistiskt säkerställd. "
               "Den övre raden sorterar på framtida tillväxt och är bara beskrivande. Den nedre raden använder bara det som var känt vid årsskiftet.")
    return (f'<section id="portfoljer"><h2>9. Portföljtestet</h2>'
            "<p>Om marknaden systematiskt underskattade vissa bolag borde de ha gett högre avkastning när tillväxten väl kom. "
            "Varje årsskifte delas bolagen i tre lika stora grupper, som följs tolv månader. Avkastningen justeras för marknadsrisk "
            f"enligt CAPM (alfa). Alfa jämförs med marknadens årliga riskpremie (PwC, i medel {pct(mrp)}).</p><ul>"
            f"<li><strong>Sorterat på gapet</strong> fick de mest underskattade bolagen {pct(pa.loc['Mest underskattade', 'Alfa per år (×12)'], True)} "
            f"alfa per år ({pval(pa.loc['Mest underskattade', 'p-värde'])}). Gapet bygger dock på framtida tillväxt, som ingen kände till.</li>"
            f"<li><strong>Sorterat på det som var känt</strong> (marknaden mot analytikerna) är skillnaden {pct(pb.loc[diff, 'Alfa per år (×12)'], True)} "
            f"per år ({pct(pb.loc[diff, 'Alfa per år, nedre 95 %'], True)} till {pct(pb.loc[diff, 'Alfa per år, övre 95 %'], True)}, "
            f"{pval(pb.loc[diff, 'p-värde'])}), alltså {pct(pb.loc[diff, 'Alfa i andel av riskpremien'], True, dec=0)} av en årlig riskpremie.</li></ul>"
            + ch + table(pd.DataFrame(rows)) + "</section>")


def sec_persistence(D):
    p = D["pers"]
    g, i = p.iloc[0], p.iloc[1]
    tab = pd.DataFrame([{"Mått": r["Variabel"], "Persistens (lutning)": num(r["Persistens ρ (lutning)"]),
                         "95 % intervall": f"{num(r['Nedre 95 %'])} till {num(r['Övre 95 %'])}",
                         "Signifikans": pval(r["p-värde (ρ = 0)"]), "Bolagsår": int(r["Antal bolagsår"])} for r in p.to_dict("records")])
    ch = chart("", png(config.FIGURE_DIR / "fig7_persistence.png"),
               "Varje punkt är ett bolag ett år. En stigande linje betyder att bolag som var underskattade ett år ofta var det året efter också.")
    return (f'<section id="persistens"><h2>10. Persistens</h2>'
            f"<p>Är pessimismen bestående för samma bolag? Lutningen är {num(g['Persistens ρ (lutning)'])} för gapet och "
            f"{num(i['Persistens ρ (lutning)'])} för den implicita tillväxten (1 = helt bestående, 0 = ingen koppling). "
            "Gapets faktiska del delar fyra av fem år mellan två närliggande värderingar, så en del av persistensen är mekanisk. "
            "Den implicita tillväxten saknar sådan överlappning och visar att även marknadens egen bedömning är trög. "
            f"Med bara {len(YEARS)} år per bolag är skattningen osäker.</p>" + ch + table(tab) + "</section>")


def sec_sensitivity(D):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    names = list(D["sens"])
    ys = np.arange(len(names))[::-1]
    for (per, label), color, off in zip([("2009", "2009–2011"), ("2012", "2012–2019"), ("2020", "2020")],
                                        [BLUE, ORANGE, AQUA], [0.18, 0, -0.18]):
        ax.scatter([row(D["sens"][n], per)["Median"] for n in names], ys + off, s=70, color=color,
                   edgecolor="white", lw=1.5, zorder=3, label=label)
    ax.axvline(0, color=INK2, lw=1)
    ax.set_yticks(ys)
    ax.set_yticklabels(names)
    ax.xaxis.set_major_formatter(PCTF)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Gap (median): under noll = marknaden pessimistisk")
    ax.legend(title="Period", loc="upper right", frameon=False, fontsize=9, title_fontsize=9)
    ch = chart("Samma analys med andra antaganden", svg(fig),
               "Varje rad är en uträkning med ett ändrat antagande. Hamnar punkterna på olika sidor om nollinjen beror slutsatsen på just det antagandet.")
    rows = []
    for n, df in D["sens"].items():
        for per in ["2009", "2012", "2020", "Alla år"]:
            r = row(df, per)
            rows.append({"Antagande": n, "Period": r["Period"], "Median gap": pct(r["Median"], True),
                         "Klustrade standardfel": pval(r[P_CL], "går ej att testa (ett år)"),
                         "Newey–West": pval(r[P_NW], "endast hela perioden")})
    return (f'<section id="kanslighet"><h2>14. Känslighetsanalyser</h2>'
            "<p>Implicit tillväxt kan bara räknas fram med ett antaget avkastningskrav. Här visas hur resultatet ändras när "
            "antagandena ändras: fast riskpremie 6 %, lägsta ränta 2 %, utan bolagen med stora omstruktureringar (grupp B), "
            "fem prognosår, historisk ROIC i terminalperioden, bortfallna bolagsår satta till övre gränsen, utan avkortad faktisk "
            "tillväxt och med inflationen ersatt av målet på 2 %.</p>" + ch + table(pd.DataFrame(rows)) + "</section>")


def sec_model(D):
    t = D["till"]
    tv = t["tv_andel"]
    var = t["varianter"]
    rows = []
    for r in var.to_dict("records"):
        rows.append({"Variant": r["Variant"], "Median implicit tillväxt": pct(r.get("Median implicit tillväxt"), True),
                     "Median gap": pct(r.get("Median gap alla år"), True),
                     "Ändring mot bas, samma bolagsår (median)": pp(r["Median ändring implicit tillväxt (pe)"])
                     if pd.notna(r.get("Median ändring implicit tillväxt (pe)")) else "·"})
    tv_all = tv[tv["År"].astype(str) == "Alla år"].iloc[0]
    g1 = var[var["Variant"].str.startswith("g_T = 1 %, ROIC = WACC")].iloc[0]
    g3 = var[var["Variant"].str.startswith("g_T = 3 %, ROIC = WACC")].iloc[0]
    tvt = pd.DataFrame({"År": tv["År"].astype(str), "Median andel av EV": tv["Median TV-andel"].map(lambda v: pct(v, dec=0)),
                        "Bolagsår": tv["Antal bolagsår"]})
    return (f'<section id="modell"><h2>11. Modellens känslighet</h2>'
            f"<p><strong>Terminalvärdet</strong> står i median för {pct(tv_all['Median TV-andel'], dec=0)} av företagsvärdet.</p>"
            + table(tvt) +
            "<h3>Evig tillväxt 1, 2 och 3 %</h3>"
            "<p>I huvudspecifikationen ger nya investeringar efter prognosperioden en avkastning lika med avkastningskravet "
            "(ROIC = WACC). Då blir terminalvärdet NOPAT år 11 delat med WACC, och den eviga tillväxten påverkar bara NOPAT år 11 "
            "genom faktorn (1 + g). Tillväxten skapar inget värde, eftersom varje krona som återinvesteras ger exakt avkastningskravet. "
            f"Därför ändras den implicita tillväxten i median bara med {pp(g1['Median ändring implicit tillväxt (pe)'])} vid 1 % och "
            f"{pp(g3['Median ändring implicit tillväxt (pe)'])} vid 3 %. När ROIC i stället är bolagets historiska avkastning på ny kapital "
            "spelar den eviga tillväxten roll, vilket tabellen visar.</p>" + table(pd.DataFrame(rows)) + "</section>")


def sec_dropout(D):
    t = D["till"]
    s = t["bortfall_sammanfattning"]
    rows = [{"Utfall": summ.STATUS_SV.get(r["grupp"], r["grupp"]) if r["grupp"] != "ok (lösning)" else "Lösning finns",
             "Bolagsår": r["bolagsår"], "Median marginal": pct(r["median_marginal"]),
             "Median börsvärde (MSEK)": mkr(r["median_borsvarde_msek"]) if pd.notna(r["median_borsvarde_msek"]) else "·",
             "Andel med ROIC under WACC": pct(r["andel_roic_under_wacc"], dec=0),
             "Median faktisk tillväxt 5 år": pct(r["median_faktisk_5ar"], True)} for r in s.to_dict("records")]
    ub = t["ovre_grans"]
    base_r, ub_r = ub.iloc[0], ub.iloc[1]
    return (f'<section id="bortfall"><h2>12. Bortfall och snedvridning</h2>'
            "<p>Bolagsår utan lösning är inte slumpmässiga. Där börsvärdet är högre än modellen kan förklara har bolagen låg marginal "
            "och låg avkastning på ny kapital: marknaden förväntade sig mer än modellen kan återge. När de faller bort tas de mest "
            "optimistiska förväntningarna bort, vilket drar gapet mot pessimism.</p>" + table(pd.DataFrame(rows)) +
            f"<p>Om de i stället får modellens övre gräns som implicit tillväxt (+{mc.SOLVER_BOUNDS[1]:.0%} per år) blir mediangapet "
            f"{pp(ub_r['Median gap alla år'])} i stället för {pp(base_r['Median gap alla år'])}. Fördelning per år och bransch finns i Excel-filen.</p></section>")


def sec_rq4(D):
    r = D["till"]["fraga4_extrapolering"]
    main = r[r["Fasta effekter"] == "årsdummies"].set_index("Beroende variabel")
    gi = main.loc["Implicit tillväxt"]
    gf = main.loc["Faktisk femårstillväxt"]
    gd = main[main.index.str.startswith("Gap")].iloc[0]
    rows = [{"Beroende variabel": i, "Fasta effekter": x["Fasta effekter"],
             "Koefficient för historisk tillväxt": num(x["Koefficient historisk tillväxt"]),
             "95 % intervall": f"{num(x['Nedre 95 %'])} till {num(x['Övre 95 %'])}",
             "Signifikans": pval(x["p-värde, t(G-1)"]), "Bolagsår": int(x["Bolagsår"])}
            for i, x in zip(r["Beroende variabel"], r.to_dict("records"))]
    tolk = ("Skillnaden är positiv och säkerställd: marknaden lade mer vikt vid historisk tillväxt än den faktiska tillväxten "
            "motiverade, vilket tyder på extrapolering." if (gd["Koefficient historisk tillväxt"] > 0 and is_sig(gd["p-värde, t(G-1)"]))
            else "Skillnaden är inte både positiv och säkerställd, så resultatet ger inget stöd för extrapolering.")
    return (f'<section id="extrapolering"><h2>13. Extrapolering (forskningsfråga 4)</h2>'
            "<p>Hänger den implicita tillväxten mer ihop med bolagets historiska tillväxt (de fem senaste åren) än den faktiska "
            "tillväxten gör? Båda regresseras på historisk tillväxt med årsdummies. Skillnaden mellan koefficienterna testas genom att "
            "regressera gapet på samma variabler, vilket ger exakt skillnaden med korrekt standardfel. Extrapolering innebär att skillnaden är positiv.</p>"
            f"<p>Koefficienten är {num(gi['Koefficient historisk tillväxt'])} för implicit tillväxt och {num(gf['Koefficient historisk tillväxt'])} "
            f"för faktisk tillväxt. Skillnaden är {num(gd['Koefficient historisk tillväxt'])} ({pval(gd['p-värde, t(G-1)'])}). {tolk}</p>"
            + table(pd.DataFrame(rows)) + "</section>")


def sec_limits(D):
    base, ok = D["base"], D["ok"]
    infl = D["infl"]
    short = int(((ok["s2c_source"] == "årsmedian") & (ok["known_years"] <= mc.SALES_TO_CAPITAL_MIN_YEARS)).sum())
    ww = D["till"]["med_och_utan"]
    ws = ww[ww["Urval"].str.startswith("Utan bolagsår med för kort historik")].iloc[0]
    items = [
        ("Urvalet", "Även point-in-time-urvalet bygger på Large Cap, alltså bolag som redan var stora. Resultaten gäller storbolag."),
        ("Avkastningskravet", "Implicit tillväxt är alltid villkorad på ett antaget avkastningskrav. Låg förväntad tillväxt och högt krav på avkastning går inte att skilja åt."),
        ("Få år", "Perioden efter finanskrisen omfattar tre år och covid ett år. Skillnader mellan perioder kan beskrivas men knappt säkerställas."),
        ("Bortfall", f"{int((base['status'] != 'ok').sum())} av {len(base)} bolagsår saknar lösning eller indata. Bortfallet drar mot pessimism (avsnitt 12)."),
        ("Kort historik", f"{short} bolagsår med lösning har för kort historik före noteringen för eget kapitalbehov och får årets median. "
                          f"Utan dem är mediangapet {pp(ws['Median gap alla år'])}."),
        ("Amorteringar", "Avskrivningar på immateriella tillgångar saknas i LSEG för de flesta bolagsår och räknas då som 0, i lika hög grad i båda urvalen."),
        ("Förvärv", "Köpt tillväxt ingår i den faktiska tillväxten men inte i bolagens investeringar. Det drar resultatet mot pessimism."),
        ("Inflation", "Den faktiska tillväxten för de sista åren innehåller den oväntade inflationen 2022–2023. Med inflationen ersatt av målet blir gapet "
                      f"{pp(infl[infl['year'] == 2019]['gap_inflation_adj'].median())} i stället för {pp(ok[ok['year'] == 2019]['gap'].median())} år 2019."),
        ("Modellen", "Samma modell för alla branscher. Bolag med finansverksamhet och byggbolag passar sämre."),
    ]
    dl = "".join(f"<dt>{t}</dt><dd>{d}</dd>" for t, d in items)
    return f'<section id="begransningar"><h2>15. Begränsningar</h2><dl class="facts">{dl}</dl></section>'


def sec_conclusion(D):
    m, o = D["main"], D["old_main"]
    allr, crisis, low = row(m, "Alla år"), row(m, "2009"), row(m, "2012")
    oall = row(o, "Alla år")
    sv, dt = old_split(D)
    port = D["port"]
    pb = port[(port["Sortering"].str.startswith("B")) & (port["Urval"] == "Hela urvalet") & port["Portfölj"].str.startswith("Skillnad")].iloc[0]
    rq = D["till"]["fraga4_extrapolering"]
    gd = rq[(rq["Fasta effekter"] == "årsdummies") & rq["Beroende variabel"].str.startswith("Gap")].iloc[0]
    can, cannot = [], []
    all3 = all(is_sig(x) for x in (allr[P_CL], allr[P_YT], allr[P_NW]))
    (can if all3 else cannot).append(
        f"Att börsen över hela perioden förutsatte {riktning(allr['Median'])} tillväxt än den som blev av. Mediangapet är "
        f"{pp(allr['Median'])} per år, men bara {['inget', 'ett', 'två'][sum(is_sig(x) for x in (allr[P_CL], allr[P_YT], allr[P_NW]))]} av tre test är säkerställda: medelvärdet av alla bolagsår "
        f"{pp(allr['Medelvärde'])} ({pval(allr[P_CL])}, klustrat t(11)), medelvärdet av årsmedianerna {pp(allr['Medel av årsmedianer'])} "
        f"({pval(allr[P_YT])}, t-test; {pval(allr[P_NW])}, Newey–West)." if not all3 else
        f"Att börsen över hela perioden förutsatte {riktning(allr['Median'])} tillväxt än den som blev av (alla tre test säkerställda).")
    can.append(f"Att jämförelsen mellan urvalen visar ett större gap bland dagens storbolag ({pp(oall['Median'])}) än i "
               f"point-in-time-urvalet ({pp(allr['Median'])}). Det är en beskrivande jämförelse, inget test.")
    (can if is_sig(dt["p"]) else cannot).append(
        f"Att bolag som växte in i Large Cap senare hade ett annat gap än de som redan var stora (skillnad {pp(dt['skattning'])}, {pval(dt['p'])}).")
    (cannot if not is_sig(pb["p-värde"]) else can).append(
        f"Att skillnaden gick att tjäna pengar på med information som fanns vid årsskiftet ({pval(pb['p-värde'])}).")
    (can if is_sig(gd["p-värde, t(G-1)"]) and gd["Koefficient historisk tillväxt"] > 0 else cannot).append(
        f"Att marknaden extrapolerade historisk tillväxt (skillnad i koefficient {num(gd['Koefficient historisk tillväxt'])}, {pval(gd['p-värde, t(G-1)'])}).")
    cannot.append(f"Att perioderna skilde sig åt: 2009–2011 {pp(crisis['Median'])}, 2012–2019 {pp(low['Median'])}, med tre respektive åtta år.")
    cannot.append("Om låga förväntningar på tillväxt eller höga krav på avkastning förklarar gapet. Det beror på vilket avkastningskrav och vilken horisont man antar.")
    li = lambda xs: "".join(f"<li>{x}</li>" for x in xs)
    return (f'<section id="slutsats"><h2>16. Slutsats</h2><div class="two"><div class="col yes"><h3>Det kan vi säga</h3><ul>{li(can)}</ul></div>'
            f'<div class="col no"><h3>Det kan vi inte säga</h3><ul>{li(cannot)}</ul></div></div></section>')


TOC = [("sammanfattning", "Sammanfattning"), ("metod", "Så fungerar studien"), ("data", "Urval och data"),
       ("antaganden", "Antaganden"), ("huvudresultat", "Huvudresultat"), ("statistik", "Statistisk säkerhet"),
       ("overlevnadsbias", "Urvalet och överlevnadsbias"), ("analytiker", "Analytikerjämförelsen"), ("portfoljer", "Portföljtestet"),
       ("persistens", "Persistens"), ("modell", "Modellens känslighet"), ("bortfall", "Bortfall och snedvridning"),
       ("extrapolering", "Extrapolering (fråga 4)"), ("kanslighet", "Känslighetsanalyser"), ("begransningar", "Begränsningar"),
       ("slutsats", "Slutsats")]

CSS = """
:root{--bg:#fafaf8;--surface:#ffffff;--ink:#141413;--ink2:#52514e;--ink3:#7a7974;--line:#e4e3df;
--accent:#2a78d6;--sig:#0a6b1f;--sig-bg:#e5f3e8;--nsig:#6b6a65;--nsig-bg:#efeeea;--radius:12px}
*{box-sizing:border-box}html{color-scheme:light}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Helvetica,Arial,sans-serif}
main{max-width:900px;margin:0 auto;padding:48px 20px 96px}
header h1{font-size:2.2rem;line-height:1.15;margin:0 0 6px;letter-spacing:-0.01em}
header .kicker{font-size:.8rem;text-transform:uppercase;letter-spacing:.06em;color:var(--ink3);margin:0 0 10px}
header .subtitle{font-size:1.15rem;color:var(--ink);margin:0 0 14px;line-height:1.4}
header .authors{font-weight:600;color:var(--ink);margin:0 0 12px}
footer p{margin:0 0 4px}.printfoot{display:none}
header p{color:var(--ink2);margin:0}
nav.toc{margin:32px 0 8px;padding:20px 24px;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius)}
nav.toc h2{font-size:.85rem;text-transform:uppercase;letter-spacing:.06em;color:var(--ink3);margin:0 0 10px;border:0;padding:0}
nav.toc ol{margin:0;padding-left:22px;columns:2;column-gap:32px}
nav.toc a{color:var(--ink);text-decoration:none}nav.toc a:hover{color:var(--accent)}
section{margin-top:64px}
h2{font-size:1.5rem;margin:0 0 16px;padding-top:8px;border-top:1px solid var(--line)}
h3{font-size:1.1rem;margin:32px 0 10px}h4{margin:0;font-size:1rem}
p,li,dd{color:var(--ink)}a{color:var(--accent)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:20px;position:relative}
.card h3{margin:6px 0 8px;font-size:1.05rem;line-height:1.35}.card p{margin:0 0 12px;font-size:.95rem}
.card-num{font-size:.8rem;color:var(--ink3);font-weight:600}
.badge{display:inline-block;font-size:.78rem;font-weight:600;padding:3px 10px;border-radius:999px}
.badge.sig{background:var(--sig-bg);color:var(--sig)}.badge.part{background:#fff;color:var(--sig);border:1px solid var(--sig)}.badge.nsig,.badge.na{background:var(--nsig-bg);color:var(--nsig)}
.p{white-space:nowrap;font-variant-numeric:tabular-nums;padding:1px 6px;border-radius:6px;font-size:.9em}
.p.sig{background:var(--sig-bg);color:var(--sig);font-weight:600}.p.nsig,.p.na{background:var(--nsig-bg);color:var(--nsig)}
.flow{display:flex;flex-wrap:wrap;align-items:stretch;gap:8px;margin:24px 0}
.flow .step{flex:1 1 150px;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:14px;font-size:.92rem}
.flow .step span{display:block;font-weight:700;color:var(--accent);margin-bottom:4px}
.flow .arrow{align-self:center;color:var(--ink3);font-size:1.3rem}
.table-wrap{overflow-x:auto;margin:16px 0;border:1px solid var(--line);border-radius:var(--radius);background:var(--surface)}
table{border-collapse:collapse;width:100%;font-size:.88rem;font-variant-numeric:tabular-nums}
th{text-align:left;font-weight:600;color:var(--ink2);background:#f4f3ef;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:bottom}
td{padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}
tr:last-child td{border-bottom:0}table.example td:last-child{text-align:right;white-space:nowrap}
figure.chart{margin:28px 0;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:20px}
figcaption{margin-bottom:12px}.chart-svg,.chart-img{width:100%;height:auto;display:block}
.how{font-size:.9rem;color:var(--ink2);margin:12px 0 0}.note{font-size:.82rem;color:var(--ink3);margin:6px 0 0}
dl.facts{display:grid;grid-template-columns:200px 1fr;gap:10px 20px;margin:16px 0}
dl.facts dt{font-weight:600}dl.facts dd{margin:0}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.col{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:20px}
.col h3{margin-top:0}.col.yes{border-top:4px solid var(--sig)}.col.no{border-top:4px solid var(--nsig)}
footer{margin-top:64px;color:var(--ink3);font-size:.85rem}
@media (max-width:640px){body{font-size:16px}main{padding:28px 16px 64px}header h1{font-size:1.55rem}
nav.toc ol{columns:1}dl.facts{grid-template-columns:1fr}dl.facts dd{margin-bottom:8px}.two{grid-template-columns:1fr}
.flow .arrow{transform:rotate(90deg);flex-basis:100%;text-align:center}figure.chart{padding:14px}}
@page{size:A4;margin:16mm 14mm}
@media print{body{background:#fff;font-size:10.5pt;line-height:1.5}main{max-width:none;padding:0 0 8mm}
.printfoot{display:block;position:fixed;bottom:0;left:0;right:0;font-size:7.5pt;color:#7a7974;text-align:center}
section{margin-top:28px}h2{break-after:avoid}h3,h4{break-after:avoid}
figure.chart,.card,.col,tr,dl.facts,.flow{break-inside:avoid}.table-wrap{overflow:visible}
.cards{grid-template-columns:repeat(2,1fr)}a{color:inherit;text-decoration:none}
.p,.badge{-webkit-print-color-adjust:exact;print-color-adjust:exact}th{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


def main():
    D = load()
    body = "".join(f(D) for f in [sec_summary, sec_how, sec_data, sec_assumptions, sec_main, sec_stats, sec_surv,
                                  sec_analysts, sec_portfolios, sec_persistence, sec_model, sec_dropout, sec_rq4,
                                  sec_sensitivity, sec_limits, sec_conclusion])
    toc = "".join(f'<li><a href="#{a}">{t}</a></li>' for a, t in TOC)
    page = f"""<!doctype html>
<html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(config.THESIS_TITLE)} Resultatrapport</title>
<meta name="author" content="{esc(config.AUTHORS_TEXT)}"><meta name="description" content="{esc(config.THESIS_FULL_TITLE)}">
<style>{CSS}</style></head>
<body><main>
<header><p class="kicker">{esc(config.THESIS_INSTITUTION)}</p>
<h1>{esc(config.THESIS_TITLE)}</h1><p class="subtitle">{esc(config.THESIS_SUBTITLE)}</p>
<p class="authors">{esc(config.AUTHORS_TEXT)}</p>
<p>Resultatrapport. Huvudurvalet: alla {D['pit']['ric'].nunique()} bolag som var Large Cap på Nasdaq Stockholm vid något årsskifte {YEARS[0]}–{YEARS[-1]}. Jämförelse: dagens {int((D['companies']['gammalt_urval'] == 'ja').sum())} storbolag.
Rapporten är genererad {date.today().isoformat()} direkt från resultatfilerna.</p></header>
<nav class="toc"><h2>Innehåll</h2><ol>{toc}</ol></nav>
{body}
<footer><p><strong>{esc(config.COPYRIGHT)}</strong></p>
<p>{esc(config.THESIS_FULL_TITLE)}. {esc(config.THESIS_INSTITUTION)}.</p>
<p>Signifikansnivå {num(ALPHA, 2)}. Grönt = statistiskt säkerställt, grått = inte säkerställt.</p></footer>
<div class="printfoot">{esc(config.COPYRIGHT)} · {esc(config.THESIS_TITLE)}</div>
</main></body></html>"""
    OUT.write_text(page, encoding="utf-8")
    print(f"Sparat: {OUT} ({len(page) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
