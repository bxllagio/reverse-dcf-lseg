"""
STEG 9: Samla alla resultat i EN Excel-fil på vanlig svenska.

Läser detaljfilerna i teknik/mellanresultat/ (från steg 05-08) och skriver
3_resultat/RESULTAT_SAMMANFATTNING.xlsx. Inga beräkningar i modellen ändras här.
Statistiken för känslighetskörningarna räknas med samma testfunktion som steg 07.

Kör:  python 2_kod/09_sammanfattning.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import importlib.util

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import config
import model_config as mc

spec = importlib.util.spec_from_file_location("rob", config.CODE_DIR / "07_robustness.py")
rob = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rob)

DET = config.RESULTS_DIR
OUT = config.SUMMARY_DIR / "RESULTAT_SAMMANFATTNING.xlsx"
PERIODS = {"2009–2011 (efter finanskrisen)": "2009–2011", "2012–2019 (lågräntetiden)": "2012–2019",
           "2020 (covid)": "2020", "Alla år 2009–2020": "Alla år 2009–2020"}
YEARS = {"2009–2011": range(2009, 2012), "2012–2019": range(2012, 2020), "2020": range(2020, 2021),
         "Alla år 2009–2020": range(2009, 2021)}

STATUS_SV = {
    "ok": "Lösning finns",
    "ev_above_model_max": "Ingen lösning: börsvärdet högre än modellen kan förklara",
    "ev_below_model_min": "Ingen lösning: börsvärdet lägre än modellen kan förklara",
    "multiple_roots": "Ingen entydig lösning (två möjliga svar)",
    "nonpositive_margin": "Ingen lösning: negativ rörelsemarginal",
    "wacc_too_low": "Ingen lösning: avkastningskravet för lågt",
    "growth_destroys_value": "Lösning, men tillväxt förstör värde (tolka försiktigt)",
    "no_known_fiscal_year": "Saknar bokslut",
    "nonpositive_ev": "Ingen lösning: negativt företagsvärde",
    "missing_input:utdelning/återköp (utdelning eller återköp oklart i årsredovisningen)":
        "Bortfall: utdelning eller återköp oklart i årsredovisningen",
    "missing_input:utdelning/återköp (utdelning saknas)": "Bortfall: utdelning hittades inte",
    "missing_input:ev_market,market_cap": "Bortfall: antal aktier oklart i årsredovisningen",
    "terminal_roic_below_g": "Ingen lösning: historisk ROIC under evig tillväxt",
}

# ---------------------------------------------------------------------------
# Formatering
# ---------------------------------------------------------------------------
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=13)
HEAD_FILL = PatternFill("solid", fgColor="E8EEF5")


def write_table(ws, df, row, title=None, pct=(), pval=(), num=(), money=(), note=None):
    """Skriver en tabell med rubrik från rad `row`. Returnerar nästa lediga rad."""
    if title:
        ws.cell(row=row, column=1, value=title).font = TITLE
        row += 1
    if note:
        c = ws.cell(row=row, column=1, value=note)
        c.alignment = Alignment(wrap_text=False)
        row += 1
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=row, column=j, value=col)
        c.font, c.fill = BOLD, HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    header_row = row
    for i, rec in enumerate(df.itertuples(index=False), 1):
        for j, (col, v) in enumerate(zip(df.columns, rec), 1):
            if isinstance(v, float) and np.isnan(v):
                v = None
            c = ws.cell(row=row + i, column=j, value=v)
            if col in pct:
                c.number_format = "0.0%"
            elif col in pval:
                c.number_format = "0.000"
            elif col in num:
                c.number_format = "0.00"
            elif col in money:
                c.number_format = "#,##0"
    return row + len(df) + 2, header_row


def finish(ws, widths=None, freeze_row=None, wrap_cols=()):
    for j in range(1, ws.max_column + 1):
        letter = get_column_letter(j)
        if widths and j <= len(widths) and widths[j - 1]:
            w = widths[j - 1]
        else:
            vals = [len(str(c.value)) for c in ws[letter] if c.value is not None and c.row > 1]
            w = min(max(vals + [10]) + 2, 45)
        ws.column_dimensions[letter].width = w
    for j in wrap_cols:
        for c in ws[get_column_letter(j)]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    if freeze_row:
        ws.freeze_panes = ws.cell(row=freeze_row + 1, column=1)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_long(sfx=""):
    return pd.read_csv(DET / f"implied_growth_long{sfx}.csv")


def stats_rows(df, col, label, extra=None):
    """Median, medel, n och p-värden per period, med samma test som steg 07."""
    t, _ = rob.dependence_robust_tests(df, col, label)
    rows = []
    for nice, key in PERIODS.items():
        sub = df[df["year"].isin(YEARS[key])][col].dropna()
        def pv(test):
            r = t[(t["period"] == key) & (t["test"].str.startswith(test))]
            return r["p"].iloc[0] if len(r) else np.nan
        rows.append({
            **(extra or {}),
            "Period": nice,
            "Antal bolagsår": len(sub),
            "Antal år": len(YEARS[key]),
            "Median": sub.median(),
            "Medelvärde": sub.mean(),
            "Medel av årsmedianer": df[df["year"].isin(YEARS[key])].groupby("year")[col].median().mean(),
            "Andel optimistiska": (sub > 0).mean(),
            "p-värde, klustrade standardfel (bolag och år)": pv("OLS"),
            "p-värde, t-test på årsmedianer": pv("årsmedianer, t-test"),
            "p-värde, Newey–West på årsmedianer": pv("årsmedianer, Newey"),
        })
    diff = t[t["period"] == "2009–11 minus 2012–19"].iloc[0]
    rows.append({**(extra or {}), "Period": "Skillnad: efter krisen minus lågräntetiden (medel av årsmedianer)",
                 "Antal bolagsår": np.nan, "Antal år": np.nan, "Median": np.nan,
                 "Medelvärde": np.nan, "Medel av årsmedianer": diff["skattning"], "Andel optimistiska": np.nan,
                 "p-värde, klustrade standardfel (bolag och år)": np.nan,
                 "p-värde, t-test på årsmedianer": diff["p"],
                 "p-värde, Newey–West på årsmedianer": np.nan})
    return pd.DataFrame(rows)


PCT_STATS = ["Median", "Medelvärde", "Medel av årsmedianer", "Andel optimistiska"]
P_STATS = ["p-värde, klustrade standardfel (bolag och år)", "p-värde, t-test på årsmedianer",
           "p-värde, Newey–West på årsmedianer"]


# ---------------------------------------------------------------------------
# Flikar
# ---------------------------------------------------------------------------
def sheet_read_first(wb):
    ws = wb.active
    ws.title = "Läs först"
    ws["A1"] = f"{config.THESIS_TITLE} {config.THESIS_SUBTITLE}"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"{config.AUTHORS_TEXT} · {config.THESIS_INSTITUTION} · {config.COPYRIGHT}"
    ws["A2"].font = Font(italic=True, color="52514E")
    intro = [
        "Varje år 2009–2020 räknar modellen baklänges från börsvärdet och tar fram den tillväxt i omsättning som priset förutsätter (implicit tillväxt).",
        "Den jämförs med hur mycket bolagen faktiskt växte de följande fem åren. Skillnaden kallas gap.",
        "Negativt gap: marknaden var pessimistisk (bolagen växte mer än priset förutsatte). Positivt gap: marknaden var optimistisk.",
    ]
    for i, t in enumerate(intro, 3):
        ws.cell(row=i, column=1, value=t)
    tabs = pd.DataFrame([
        ("Huvudresultat", "Gapet per period i huvudurvalet: alla bolag som var Large Cap vid respektive årsskifte (point-in-time).",
         "Titta på Median och p-värdena. p under 0,05 betyder att resultatet troligen inte är slump. Det strängaste testet är t-test på årsmedianer."),
        ("Gamla urvalet", "Samma tabell för dagens 45 storbolag (jämförelse).",
         "Skillnaden mot huvudresultatet visar vad urvalet i sig gör."),
        ("Urval och överlevnad", "Point-in-time mot gamla urvalet, bolagsår i båda och bara i det ena, redan stora mot växte in senare, och bolag som försvinner.",
         "Skillnadstesten är direkta test med en dummy och klustrade standardfel, separat från testen mot noll."),
        ("Modellkänslighet", "Terminalvärdets andel, evig tillväxt 1-3 %, historisk ROIC, prognoshorisont 5 år, övre gränsen och avkortad tillväxt.",
         "Med ROIC = WACC påverkar den eviga tillväxten nästan inget. Det är ett resultat i sig."),
        ("Bortfall", "Bolagsår utan lösning: lönsamhet, storlek, år och bransch.", "Visar åt vilket håll bortfallet snedvrider resultatet."),
        ("Fråga 4 extrapolering", "Implicit och faktisk tillväxt regresserade på historisk femårstillväxt.",
         "Positiv och säkerställd skillnad i koefficient = marknaden extrapolerade."),
        ("Analytiker", "Marknaden jämförd med analytikernas prognoser (I/B/E/S), på samma tidshorisont.",
         "Visar om analytikerna träffade rätt och om marknaden var mer eller mindre pessimistisk än dem. Beror inte på antaganden om avkastningskrav för analytikerdelen."),
        ("Känslighet", "Samma test med andra antaganden: fast riskpremie 6 %, räntegolv 2 %, utan grupp B, fem prognosår, historisk ROIC och inflationsjusterad tillväxt.",
         "Om slutsatsen håller i alla rader är den robust. Ändras den, beror resultatet på just det antagandet."),
        ("Per bolag och år", "Alla bolagsår i huvudurvalet med implicit tillväxt, faktisk tillväxt, gap och modellens indata.",
         "Filtrera på bolag eller år. Raden Status förklarar varför vissa år saknar lösning."),
        ("Regression", "Gapet förklarat med perioder, om bolaget försvinner inom fem år och kontrollvariabler. Tre modeller stegvis och tre sorters standardfel sida vid sida.",
         "Koefficienten visar hur många procentenheter gapet skiljer jämfört med utgångsläget. Lita mest på de klustrade p-värdena (t-fördelning med 11 frihetsgrader). Covid är ett enda år och dess klustrade p-värde ska inte tolkas."),
        ("Residualanalys", "Test av om regressionens fel (residualer) uppfyller antagandena bakom vanliga standardfel.",
         "Starkt samband mellan ett bolags fel år efter år visar att vanliga standardfel blir för små. Det motiverar klustrade standardfel."),
        ("Portföljer", "Avkastningen året efter för bolag sorterade i tre grupper, justerad för marknadsrisk (alfa).",
         "Positiv alfa = slog marknaden efter risk. Sortering A använder framtida information och är bara beskrivande. Sortering B använder bara det som var känt vid årsskiftet."),
        ("Persistens", "Hänger ett bolags gap ihop från ett år till nästa?",
         "Lutning nära 1 = mycket beständigt, nära 0 = slumpmässigt. Jämför gapet med den implicita tillväxten, som saknar överlappande år."),
        ("Antaganden", "Alla modellantaganden med värde, motivering och källa.",
         "Underlag för metodkapitlet. Ändras i teknik/model_config.py."),
    ], columns=["Flik", "Vad den visar", "Hur man läser den"])
    nxt, hr = write_table(ws, tabs, 7, title="Flikarna")
    glossary = pd.DataFrame([
        ("Implicit tillväxt", "Den årliga omsättningstillväxt de kommande tio åren som börsvärdet förutsätter."),
        ("Faktisk tillväxt", "Hur mycket omsättningen faktiskt växte per år de följande fem åren (genomsnitt per år)."),
        ("Gap", "Implicit tillväxt minus faktisk tillväxt. Negativt = marknaden var pessimistisk."),
        ("Median", "Mittenvärdet. Påverkas inte av enstaka extrema bolag och är därför huvudmåttet."),
        ("Andel optimistiska", "Andel bolagsår där marknaden förutsatte mer tillväxt än det blev."),
        ("p-värde", "Sannolikheten att få ett så stort gap av ren slump om det egentliga gapet är noll. Under 0,05 brukar räknas som säkerställt."),
        ("Klustrade standardfel", "Test som tar hänsyn till att samma bolag finns med flera år och att alla bolag samma år påverkas av samma konjunktur. p-värdet räknas med t-fördelning med 11 frihetsgrader (12 år minus 1)."),
        ("Point-in-time", "Urvalet för varje år består av de bolag som var Large Cap just då, enligt Nasdaqs listor."),
        ("t-test på årsmedianer", "Strängaste testet: varje år räknas som en enda observation (12 st). Perioden 2009–2011 har då bara 3."),
        ("Newey–West", "Test på årsmedianerna som tar hänsyn till att femårsperioderna överlappar. Görs för alla år samtidigt."),
        ("Bolagsår", "Ett bolag ett visst år, t.ex. Volvo 2014."),
    ], columns=["Begrepp", "Betydelse"])
    write_table(ws, glossary, nxt, title="Ordlista")
    finish(ws, widths=[28, 70, 90], wrap_cols=(2, 3))
    for r in range(3, 6):
        ws.cell(row=r, column=1).alignment = Alignment(wrap_text=False)


def sheet_main(wb, base):
    ws = wb.create_sheet("Huvudresultat")
    ok = base[base["status"] == "ok"]
    tab = stats_rows(ok, "gap", "bas")
    med = []
    for nice, key in PERIODS.items():
        sub = ok[ok["year"].isin(YEARS[key])]
        med.append((nice, sub["implied_growth"].median(), sub[f"realized_cagr_{mc.MAIN_HORIZON}y"].median()))
    med = pd.DataFrame(med, columns=["Period", "Median implicit tillväxt", "Median faktisk tillväxt (5 år)"])
    tab = tab.merge(med, on="Period", how="left")
    tab = tab[["Period", "Antal bolagsår", "Antal år", "Median implicit tillväxt",
               "Median faktisk tillväxt (5 år)", "Median", "Medelvärde", "Andel optimistiska", *P_STATS]]
    tab = tab.rename(columns={"Median": "Median gap", "Medelvärde": "Medelvärde gap"})
    nxt, hr = write_table(ws, tab, 1, pct=["Median implicit tillväxt", "Median faktisk tillväxt (5 år)",
                                           "Median gap", "Medelvärde gap", "Andel optimistiska"], pval=P_STATS)
    fall = base["status"].map(lambda s: STATUS_SV.get(s, "Saknar indata")).value_counts().reset_index()
    fall.columns = ["Status", "Antal bolagsår"]
    write_table(ws, fall, nxt, title="Bortfall: bolagsår där modellen inte gav en lösning")
    finish(ws, widths=[42, 12, 9, 15, 15, 12, 12, 13, 22, 18, 20], freeze_row=hr, wrap_cols=())
    for c in ws[hr]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[hr].height = 45


def sheet_survivorship(wb):
    ws = wb.create_sheet("Urval och överlevnad")
    OLD = config.MELLANRESULTAT_DIR / "gammalt"
    jm = pd.read_excel(config.MELLANRESULTAT_DIR / "jamforelse_urval.xlsx", sheet_name=None)
    t = jm["jamforelse"]
    pcols = [c for c in t.columns if c.startswith("Median") or c.startswith("Medel")]
    nxt, hr = write_table(ws, t, 1, title="Point-in-time mot gamla urvalet", pct=pcols,
                          pval=["p kluster t(G-1)", "p Newey-West 4 laggar"],
                          note="\"Båda urvalen\" = bolagsår som finns i båda. Värdena kan skilja sig något, eftersom årsmedianerna för beta och "
                               "sales-to-capital räknas inom respektive urval.")
    nxt, _ = write_table(ws, jm["per_ar"], nxt, title="Per år", pct=["Median gap point-in-time", "Median gap gamla urvalet"])
    so = pd.read_excel(OLD / "overlevnadsbias.xlsx", sheet_name=None)
    nxt, _ = write_table(ws, so["sammanfattning"], nxt, title="Gamla urvalet: redan Large Cap mot växte in senare",
                         pct=["median_gap", "medel_gap", "median_implicit", "median_faktisk_5ar"])
    nxt, _ = write_table(ws, so["skillnadstest"], nxt, title="Gamla urvalet: direkt test av skillnaden (dummy, kluster bolag + år, t(G-1))",
                         pct=["skattning", "median_grupp", "median_ovriga"], pval=["p"])
    sp = pd.read_excel(DET / "overlevnadsbias.xlsx", sheet_name=None)
    nxt, _ = write_table(ws, sp["sammanfattning"], nxt, title="Point-in-time: med och utan bolag som försvinner eller har mycket stora händelser",
                         pct=["median_gap", "medel_gap", "median_implicit", "median_faktisk_5ar"])
    nxt, _ = write_table(ws, sp["skillnadstest"], nxt, title="Point-in-time: direkt test av skillnaden för bolag som försvinner inom fem år",
                         pct=["skattning", "median_grupp", "median_ovriga"], pval=["p"])
    k = so["klassning_bolag"]
    write_table(ws, k, nxt, title="Gamla urvalet: klassning per bolag (huvudmått Nasdaqs lista 4 dec 2009)",
                pct=["andel_onoterade"], num=["borsvarde_2008_mdr_eur", "borsvarde_2009_mdr_eur"])
    finish(ws, widths=[40, 22, 11, 12, 15, 15, 12, 15, 15, 15, 15, 15, 15, 15, 15], freeze_row=None)


def sheet_old_main(wb):
    ws = wb.create_sheet("Gamla urvalet")
    old = pd.read_csv(config.MELLANRESULTAT_DIR / "gammalt" / "implied_growth_long.csv")
    tab = stats_rows(old[old["status"] == "ok"], "gap", "gammalt").rename(columns={"Median": "Median gap", "Medelvärde": "Medelvärde gap"})
    nxt, hr = write_table(ws, tab, 1, title="Gamla urvalet (dagens 45 storbolag, jämförelse): gap per period",
                          pct=["Median gap", "Medelvärde gap", "Medel av årsmedianer", "Andel optimistiska"], pval=P_STATS)
    finish(ws, widths=[48, 12, 9, 12, 12, 14, 13, 22, 18, 20])


def sheet_model(wb):
    ws = wb.create_sheet("Modellkänslighet")
    t = pd.read_excel(DET / "tillagg.xlsx", sheet_name=None)
    nxt, _ = write_table(ws, t["tv_andel"], 1, title="Terminalvärdets andel av företagsvärdet",
                         pct=["Median TV-andel", "Medel TV-andel"])
    v = t["varianter"]
    nxt, _ = write_table(ws, v, nxt, title="Evig tillväxt, ROIC i terminalperioden och prognoshorisont",
                         pct=[c for c in v.columns if c.startswith(("Median", "Medel", "Största", "g_T"))],
                         note="Med ROIC = WACC är terminalvärdet NOPAT(N+1)/WACC. Den eviga tillväxten påverkar då bara faktorn (1 + g) "
                              "i NOPAT(N+1), så känsligheten för 1-3 % är nästan noll. Med historisk ROIC spelar den roll.")
    nxt, _ = write_table(ws, t["ovre_grans"], nxt, title="Bolagsår över övre gränsen satta till +100 %",
                         pct=[c for c in t["ovre_grans"].columns if c.startswith(("Median", "Medel"))])
    nxt, _ = write_table(ws, t["med_och_utan"], nxt, title="Med och utan avkortad faktisk tillväxt och kort historik",
                         pct=[c for c in t["med_och_utan"].columns if c.startswith(("Median", "Medel"))])
    write_table(ws, t["trunkerade_bolagsar"], nxt, title="Bolagsår med avkortad faktisk tillväxt",
                pct=["implied_growth", "realized_cagr_5y", "gap"])
    finish(ws, widths=[52] + [16] * 14)


def sheet_dropout(wb):
    ws = wb.create_sheet("Bortfall")
    t = pd.read_excel(DET / "tillagg.xlsx", sheet_name=None)
    nxt, _ = write_table(ws, t["bortfall_sammanfattning"], 1, title="Bolagsår utan lösning jämfört med bolagsår med lösning",
                         pct=["median_marginal", "andel_roic_under_wacc", "median_faktisk_5ar"],
                         money=["median_borsvarde_msek", "median_ev_omsattning"])
    nxt, _ = write_table(ws, t["bortfall_per_ar"], nxt, title="Per år")
    nxt, _ = write_table(ws, t["bortfall_per_bransch"], nxt, title="Per bransch (GICS)")
    write_table(ws, t["bortfall_lista"], nxt, title="Alla bolagsår utan lösning",
                pct=["margin", "wacc", "incremental_roic", "realized_cagr_5y"], money=["market_cap"])
    finish(ws, widths=[40] + [16] * 12)


def sheet_rq4(wb):
    ws = wb.create_sheet("Fråga 4 extrapolering")
    t = pd.read_excel(DET / "tillagg.xlsx", sheet_name=None)
    nxt, _ = write_table(ws, t["fraga4_extrapolering"], 1,
                         title="Implicit och faktisk tillväxt på historisk femårstillväxt (kluster bolag + år, t(G-1))",
                         num=["Koefficient historisk tillväxt", "Standardfel (kluster bolag + år)", "Nedre 95 %", "Övre 95 %"],
                         pval=["p-värde, t(G-1)"],
                         note="Gapets koefficient är exakt b_implicit minus b_faktisk (samma bolagsår och förklaringsvariabler). "
                              "Positiv skillnad = extrapolering.")
    write_table(ws, t["fraga4_data"], nxt, title="Data", pct=["hist_5ar", "implied_growth", "faktisk", "gap"])
    finish(ws, widths=[46, 30, 16, 16, 14, 12, 12, 10, 8, 30])


def sheet_analysts(wb):
    ws = wb.create_sheet("Analytiker")
    a = pd.read_excel(DET / "robusthet.xlsx", sheet_name="analytikerforankrad")
    t1 = stats_rows(a[a["status_anchored"] == "ok"], "gap_after_fy3", "anch",
                    {"Jämförelse": "Marknaden bortom analytikernas horisont: implicit tillväxt år 4–10 minus faktisk år 3–6"})
    t2 = stats_rows(a, "analyst_gap_2y", "anal",
                    {"Jämförelse": "Analytikerna: prognos FY1→FY3 minus faktisk tillväxt samma två år"})
    tab = pd.concat([t2, t1], ignore_index=True).rename(columns={"Median": "Median gap", "Medelvärde": "Medelvärde gap"})
    nxt, hr = write_table(ws, tab, 1, pct=["Median gap", "Medelvärde gap", "Andel optimistiska"], pval=P_STATS)
    finish(ws, widths=[48, 34, 11, 9, 11, 12, 12, 22, 18, 20], freeze_row=hr, wrap_cols=(1,))
    for c in ws[hr]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[hr].height = 45


def sheet_sensitivity(wb, base):
    ws = wb.create_sheet("Känslighet")
    parts = []
    ok = base[base["status"] == "ok"]
    parts.append(stats_rows(ok, "gap", "bas", {"Körning": "Bas: PwC-premie per år, faktisk ränta"}))
    for sfx, name in [("_mrp_fast_6pct", "Fast riskpremie 6 % alla år"),
                      ("_rf_golv_2pct", "Räntegolv 2 % (lägsta riskfria ränta)"),
                      ("_utan_B", "Utan grupp B (strukturhändelser minst 20 % av omsättningen)"),
                      ("_horisont_5", "Prognoshorisont 5 år"),
                      ("_roic_hist", "Historisk ROIC i terminalperioden"),
                      ("_full_tillvaxt_scania_ica", "Scania och ICA med faktisk tillväxt efter avnoteringen")]:
        d = load_long(sfx)
        parts.append(stats_rows(d[d["status"] == "ok"], "gap", sfx, {"Körning": name}))
    infl = pd.read_excel(DET / "robusthet.xlsx", sheet_name="inflationsjusterad")
    parts.append(stats_rows(infl, "gap_inflation_adj", "infl",
                            {"Körning": "Real tillväxt: faktisk inflation ersatt med 2 % (inflationsmålet)"}))
    tab = pd.concat(parts, ignore_index=True).rename(columns={"Median": "Median gap", "Medelvärde": "Medelvärde gap"})
    nxt, hr = write_table(ws, tab, 1, pct=["Median gap", "Medelvärde gap", "Andel optimistiska"], pval=P_STATS)
    finish(ws, widths=[42, 34, 11, 9, 11, 12, 12, 22, 18, 20], freeze_row=hr, wrap_cols=(1,))
    for c in ws[hr]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[hr].height = 45


def sheet_firm_year(wb, base):
    ws = wb.create_sheet("Per bolag och år")
    d = base.copy()
    d["Status"] = d["status"].map(lambda s: STATUS_SV.get(s, "Saknar indata"))
    cols = {
        "namn": "Bolag", "grupp": "Grupp", "year": "År", "Status": "Status",
        "implied_growth": "Implicit tillväxt", "realized_cagr_3y": "Faktisk tillväxt (3 år)",
        "realized_cagr_5y": "Faktisk tillväxt (5 år)", "realized_cagr_10y": "Faktisk tillväxt (10 år)",
        "gap": "Gap (implicit minus faktisk 5 år)", "market_view": "Marknadens syn",
        "wacc": "Avkastningskrav (WACC)", "beta": "Beta", "rf": "Riskfri ränta", "mrp": "Riskpremie",
        "market_cap": "Börsvärde alla aktieslag (MSEK)", "net_debt": "Nettoskuld (MSEK)",
        "ev_market": "Företagsvärde (MSEK)", "base_fiscal_year": "Basår (bokslut)",
        "revenue_base": "Omsättning basår (MSEK)", "margin": "Normaliserad rörelsemarginal",
        "s2c": "Omsättning per investerad krona", "unlisted_share_frac": "Andel onoterade aktier",
    }
    out = d[list(cols)].rename(columns=cols)
    pct = ["Implicit tillväxt", "Faktisk tillväxt (3 år)", "Faktisk tillväxt (5 år)", "Faktisk tillväxt (10 år)",
           "Gap (implicit minus faktisk 5 år)", "Avkastningskrav (WACC)", "Riskfri ränta", "Riskpremie",
           "Normaliserad rörelsemarginal", "Andel onoterade aktier"]
    nxt, hr = write_table(ws, out, 1, pct=pct, num=["Beta", "Omsättning per investerad krona"],
                          money=["Börsvärde alla aktieslag (MSEK)", "Nettoskuld (MSEK)", "Företagsvärde (MSEK)",
                                 "Omsättning basår (MSEK)"])
    finish(ws, widths=[20, 7, 7, 40] + [13] * (len(cols) - 4), freeze_row=hr)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(out) + 1}"
    for c in ws[hr]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[hr].height = 45


ASSUMPTIONS = {
    "VALUATION_YEARS": ("Värderingsår", "Ett värde per år, per 31 december, för analysperioden.", "Uppsatsens avgränsning"),
    "INFO_LAG_MONTHS": ("Fördröjning innan bokslut räknas som känt (månader)", "Ett bokslut publiceras normalt 1-3 månader efter räkenskapsårets slut. Modellen använder bara siffror marknaden kunde känna till.", "Bolagens rapporteringspraxis"),
    "MODEL": ("Modell", "Omsättningen är det som löses ut, så att den kan jämföras direkt med faktisk omsättningstillväxt.", "Rappaport & Mauboussin (2001); Damodaran (2012)"),
    "FORECAST_YEARS": ("Prognosperiod (år)", "Den period då bolaget antas kunna växa med en egen takt innan konkurrensen jämnar ut.", "Rappaport & Mauboussin (2001)"),
    "TERMINAL_GROWTH": ("Evig tillväxt efter prognosperioden", "I det långa loppet kan inget bolag växa snabbare än ekonomin. 2 % motsvarar inflationsmålet.", "Riksbanken"),
    "TERMINAL_ROIC": ("Avkastning på nya investeringar efter prognosperioden", "Antar att konkurrensen tagit bort överavkastningen, så att tillväxt därefter inte skapar värde. Försiktigt och vanligt antagande.", "Damodaran (2012)"),
    "MARGIN_YEARS": ("Antal år för normaliserad rörelsemarginal", "Genomsnitt över tre år jämnar ut enstaka bra och dåliga år.", "Damodaran (2012)"),
    "FCF_YEARS": ("Antal år för normaliserat kassaflöde (robusthetsmodell)", "Används bara i den alternativa kassaflödesmodellen.", "Damodaran (2012)"),
    "CAPITAL_RELEASE": ("Får krympande bolag frigöra kapital?", "Nej. Annars kan samma börsvärde ge två olika svar, vilket upptäcktes i modelltesterna.", "Eget val, testat i teknik/tests"),
    "SALES_TO_CAPITAL_YEARS": ("Antal år för kapitalbehov", "Hur mycket omsättningen ökat per investerad krona, mätt över fem år.", "Damodaran (2012)"),
    "SALES_TO_CAPITAL_MIN_YEARS": ("Minsta antal år för kapitalbehov", "Datan börjar 2004, så 2009 har bara fyra års historik.", "Datatillgång"),
    "SALES_TO_CAPITAL_BOUNDS": ("Gränser för kapitalbehov", "Tar bort orimliga värden. Saknas historik används årets median i urvalet.", "Eget val"),
    "TAX_RATE": ("Skattesats", "Svensk bolagsskatt. Den effektiva skatten varierar för mycket mellan år.", "Skatteverket"),
    "STATUTORY_TAX": ("Bolagsskatt per år", "28 % till 2008, 26,3 % 2009-2012, 22 % 2013-2018, 21,4 % 2019-2020, 20,6 % från 2021.", "Skatteverket"),
    "NET_DEBT_DEFINITION": ("Nettoskuld", "Räntebärande skulder inklusive leasing minus kassa. Konsekvent med IFRS 16 från 2019.", "IFRS 16"),
    "INCLUDE_MINORITY": ("Minoritetsintressen läggs till i företagsvärdet", "Minoritetsägarna äger en del av kassaflödet.", "Damodaran (2012)"),
    "ADJUST_UNLISTED_SHARES": ("Räkna med onoterade aktieslag", "LSEG:s börsvärde saknar onoterade A-aktier (t.ex. H&M). De läggs till.", "Verifierat mot LSEG-data"),
    "UNLISTED_FRACTION_BOUNDS": ("Gränser för andel onoterade aktier", "Andelar under 1 % räknas som brus.", "Eget val"),
    "UNLISTED_FRACTION_OVERRIDE": ("Manuellt kontrollerade andelar", "Tom tills ni kontrollerat andelarna mot årsredovisningarna.", "Årsredovisningar"),
    "RATE_COLUMNS": ("Källa för 10-årsräntan", "LSEG-kolumner i prioritetsordning. B_YLD_1 saknas i december 2014.", "LSEG, SE10YT=RR"),
    "RISK_FREE_FLOOR": ("Lägsta riskfria ränta", "Inget golv i basen. 2 % testas som känslighetsanalys.", "Eget val"),
    "MARKET_RISK_PREMIUM": ("Fast riskpremie (känslighetsanalys)", "Används bara när riskpremie per år är avstängd.", "Eget val"),
    "USE_MRP_BY_YEAR": ("Riskpremie per år från PwC", "Ja. Speglar hur marknadens riskaptit ändrades över tid.", "PwC Riskpremiestudien"),
    "MRP_BY_YEAR": ("Riskpremie per år", "PwC:s studie publicerad samma år, gjord på våren och alltså känd vid värderingen. Mätt mot faktisk 10-årsränta.", "PwC Riskpremiestudien 2019 (diagram 1998-2019) och 2020"),
    "BETA_INDEX": ("Marknadsindex för beta", "OMXSGI finns i LSEG först från 2008. OMXSBGI finns från 2003 och innehåller utdelningar.", "LSEG"),
    "BETA_MONTHS": ("Antal månader för beta", "Fem års månadsdata är standard.", "Vanlig praxis"),
    "BETA_MIN_MONTHS": ("Minsta antal månader för beta", "Färre månader ger osäkert beta. Då används årets median.", "Eget val"),
    "BETA_ADJUSTMENT": ("Justering av beta", "Beta dras mot 1, eftersom extremvärden tenderar att gå tillbaka över tid.", "Blume (1975)"),
    "BETA_BOUNDS": ("Gränser för beta", "Tar bort orimliga värden.", "Eget val"),
    "DEBT_SPREAD": ("Räntetillägg för lån", "Bolagens lånekostnad är högre än statens.", "Eget val"),
    "WACC_MIN_SPREAD_OVER_G": ("Minsta skillnad mellan avkastningskrav och evig tillväxt", "Annars blir värdet orimligt stort. Gäller fyra bolagsår 2019-2020.", "Damodaran (2012)"),
    "SOLVER_BOUNDS": ("Sökintervall för implicit tillväxt", "Från -50 % till +100 % per år.", "Eget val"),
    "REALIZED_HORIZONS": ("Horisonter för faktisk tillväxt (år)", "3, 5 och 10 år redovisas.", "Eget val"),
    "MAIN_HORIZON": ("Huvudhorisont för faktisk tillväxt (år)", "Fem år är långt nog att jämna ut tillfälligheter och finns för alla år till 2020.", "Datatillgång (till 2025)"),
}


def fmt_value(k, v):
    if k == "MRP_BY_YEAR":
        return ", ".join(f"{y}: {x:.1%}".replace(".", ",") for y, x in v.items())
    if k == "STATUTORY_TAX":
        return "se motivering"
    if isinstance(v, float) and k in ("TERMINAL_GROWTH", "MARKET_RISK_PREMIUM", "DEBT_SPREAD", "WACC_MIN_SPREAD_OVER_G"):
        return f"{v:.1%}".replace(".", ",")
    if k == "VALUATION_YEARS":
        return f"{v[0]}–{v[-1]}"
    if v is None:
        return "inget"
    if isinstance(v, bool):
        return "ja" if v else "nej"
    return str(v)


def sheet_assumptions(wb):
    ws = wb.create_sheet("Antaganden")
    rows = []
    for k in [k for k in vars(mc) if k.isupper()]:
        name, why, src = ASSUMPTIONS.get(k, (k, "", ""))
        rows.append({"Antagande": name, "Värde": fmt_value(k, getattr(mc, k)), "Varför": why,
                     "Källa": src, "Namn i teknik/model_config.py": k})
    nxt, hr = write_table(ws, pd.DataFrame(rows), 1)
    finish(ws, widths=[42, 40, 80, 38, 28], freeze_row=hr, wrap_cols=(1, 2, 3, 4))


def _hdr(ws, hr):
    for c in ws[hr]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[hr].height = 45


def sheet_regression(wb):
    ws = wb.create_sheet("Regression")
    x = pd.read_excel(DET / "regression.xlsx", sheet_name=None)
    coefs, info = x["koefficienter"], x["modellinfo"]
    ws.cell(row=1, column=1, value="Gap = konstant + perioddummies + växte in senare + kontrollvariabler (OLS)").font = TITLE
    ws.cell(row=2, column=1, value="Referens: lågräntetiden 2012–2019 och bolag som redan var Large Cap 2009. Koefficienter i decimalform: −0,021 = −2,1 procentenheter.")
    row, first_hr = 4, None
    for m in coefs["Modell"].unique():
        t = coefs[coefs["Modell"] == m].drop(columns="Modell")
        i = info[info["Modell"] == m].iloc[0]
        note = f"n = {i['Antal bolagsår']} bolagsår, {i['Antal bolag']} bolag, R² = {i['R²']:.3f}, justerat R² = {i['Justerat R²']:.3f}".replace(".", ",")
        row, hr = write_table(ws, t, row, title=f"Modell {m}", note=note,
                              num=[], pval=[c for c in t.columns if c != "Variabel"])
        for r in ws.iter_rows(min_row=hr + 1, max_row=hr + len(t)):
            for c in r[1:]:
                c.number_format = "0.000"
        first_hr = first_hr or hr
        _hdr(ws, hr)
    row, hr = write_table(ws, info, row, title="Sammanfattning av modellerna", num=["R²", "Justerat R²"])
    note = ("Obs: log börsvärde och 'växte in senare' mäter nästan samma sak (bolagen som växte in var små 2009). "
            "Riskfri ränta ingår själv i avkastningskravet och påverkar därför gapet mekaniskt.")
    ws.cell(row=row, column=1, value=note)
    finish(ws, widths=[44, 13, 14, 12, 14, 12, 18, 16])


def sheet_residuals(wb):
    ws = wb.create_sheet("Residualanalys")
    t = pd.read_excel(DET / "residualanalys.xlsx", sheet_name="test")
    nxt, hr = write_table(ws, t, 1, num=["Teststorhet"], pval=["p-värde"])
    _hdr(ws, hr)
    text = [
        "Vad testen visar:",
        "Breusch–Pagan: svag tendens till olika stor spridning mellan bolagsår. Det motiverar robusta standardfel (HC1).",
        "Durbin–Watson, korrelationen och runs-testet: ett bolags fel ett år hänger starkt ihop med samma bolags fel året innan.",
        "Det beror delvis på att femårsperioderna för faktisk tillväxt överlappar, och delvis på att bolag har bestående egenskaper.",
        "Följd: vanliga standardfel antar oberoende observationer och blir därför för små. Klustrade standardfel (bolag och år) tar hänsyn till det.",
        "Residualplottarna finns i 5_uppsats/figurer/fig5_residuals.png.",
    ]
    for i, line in enumerate(text):
        c = ws.cell(row=nxt + i, column=1, value=line)
        if i == 0:
            c.font = BOLD
    finish(ws, widths=[52, 14, 12, 100], freeze_row=hr, wrap_cols=(4,))


def sheet_portfolios(wb):
    ws = wb.create_sheet("Portföljer")
    t = pd.read_excel(DET / "portfoljer.xlsx", sheet_name="alfa")
    ws.cell(row=1, column=1, value="CAPM-test: portföljens överavkastning = alfa + beta × marknadens överavkastning (OMXSBGI, riskfri ränta = 3-mån statsskuldväxel)").font = TITLE
    ws.cell(row=2, column=1, value="Sortering A använder framtida faktisk tillväxt och är bara beskrivande. Sortering B använder bara information som fanns vid årsskiftet. p-värden från Newey–West (4 laggar).")
    nxt, hr = write_table(ws, t, 4, pct=["Alfa per månad", "Alfa per år (×12)", "Standardfel (Newey–West)",
                                         "Snittavkastning per år"], pval=["p-värde"], num=["Beta"])
    _hdr(ws, hr)
    finish(ws, widths=[50, 22, 40, 12, 12, 14, 10, 8, 14, 10], freeze_row=hr)


def sheet_persistence(wb):
    ws = wb.create_sheet("Persistens")
    t = pd.read_excel(DET / "persistens.xlsx", sheet_name="ar1")
    nxt, hr = write_table(ws, t, 1, num=["Persistens ρ (lutning)", "Standardfel (klustrade)", "Nedre 95 %",
                                         "Övre 95 %", "R²"], pval=["p-värde (ρ = 0)"])
    _hdr(ws, hr)
    text = ["gap(t) = konstant + ρ × gap(t−1), samma bolag, klustrade standardfel (bolag och år).",
            "Gapets faktiska del överlappar fyra av fem år mellan år t och t−1, så en del av persistensen är mekanisk.",
            "Den implicita tillväxten saknar överlappning och visar därför den del som beror på marknaden.",
            "12 år per bolag är kort, så skattningen är osäker."]
    for i, line in enumerate(text):
        ws.cell(row=nxt + i, column=1, value=line)
    finish(ws, widths=[42, 14, 14, 12, 11, 11, 8, 12, 10], freeze_row=hr)


def main():
    base = load_long()
    wb = Workbook()
    sheet_read_first(wb)
    sheet_main(wb, base)
    sheet_regression(wb)
    sheet_residuals(wb)
    sheet_old_main(wb)
    sheet_survivorship(wb)
    sheet_model(wb)
    sheet_dropout(wb)
    sheet_rq4(wb)
    sheet_analysts(wb)
    sheet_portfolios(wb)
    sheet_persistence(wb)
    sheet_sensitivity(wb, base)
    sheet_firm_year(wb, base)
    sheet_assumptions(wb)
    config.mark_workbook(wb, "resultat")
    wb.save(OUT)
    print(f"Sparat: {OUT}")


if __name__ == "__main__":
    main()
