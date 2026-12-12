"""
STEG 16: All rådata i EN läsbar Excel-fil: 1_data/DATA.xlsx.

Programmen läser rådatan som CSV i teknik/data/. Den här filen är till för människor:
svenska kolumnnamn med enhet, en flik per datakälla, frysta rubriker och en
"Läs först"-flik som förklarar källa och enhet. Inga värden ändras, bara
presentationen (procent i decimalform visas som procent).

Kör:  python 2_kod/16_data_excel.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import importlib.util

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

import config

spec = importlib.util.spec_from_file_location("summ", config.CODE_DIR / "09_sammanfattning.py")
summ = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summ)

D = config.DATA_DIR
OUT = config.DATA_EXCEL_DIR / "DATA.xlsx"

PANEL_COLS = {
    "namn": "Bolag", "ric": "RIC-kod", "fiscal_year": "Räkenskapsår", "fiscal_year_end": "Räkenskapsårets slut",
    "reporting_currency": "Redovisningsvaluta", "revenue": "Omsättning (MSEK)", "ebit": "Rörelseresultat, EBIT (MSEK)",
    "depreciation": "Avskrivningar materiella (MSEK)", "amortization": "Avskrivningar immateriella (MSEK)",
    "capex": "Investeringar, capex (MSEK, negativt = utbetalning)", "receivables": "Kundfordringar (MSEK)",
    "inventory": "Lager (MSEK)", "payables": "Leverantörsskulder (MSEK)", "current_assets": "Omsättningstillgångar (MSEK)",
    "current_liab": "Kortfristiga skulder (MSEK)", "cash_st_inv": "Kassa och kortfristiga placeringar (MSEK)",
    "total_debt": "Räntebärande skulder inkl. leasing (MSEK)", "lease_liabilities": "Leasingskulder (MSEK)",
    "net_debt_lseg": "Nettoskuld enligt LSEG, inkl. minoritet (MSEK)", "minority_interest": "Minoritetsintressen (MSEK)",
    "pretax_income": "Resultat före skatt (MSEK)", "income_tax": "Skattekostnad (MSEK)", "cash_taxes_paid": "Betald skatt (MSEK)",
    "cfo": "Kassaflöde från rörelsen (MSEK)", "fcf_lseg": "Fritt kassaflöde enligt LSEG (MSEK)",
    "dividends_paid": "Utbetald utdelning (MSEK)", "buybacks": "Återköp av egna aktier (MSEK, negativt)",
    "total_shares": "Antal aktier, alla aktieslag (miljoner, justerat)", "price_dec": "Aktiekurs december (SEK, justerad)",
    "market_cap_dec": "Börsvärde december, noterade aktieslag (SEK)", "shares_out_dec": "Antal aktier i RIC:ens aktieslag",
    "tsr_calendar_year": "Totalavkastning kalenderår", "rf_10y_dec_pct": "10-årsränta december (procent)",
    "calc_dep_amort": "Beräknat: avskrivningar totalt (MSEK)", "calc_op_working_capital": "Beräknat: rörelsekapital (MSEK)",
    "calc_net_debt": "Beräknat: nettoskuld (MSEK)", "calc_net_debt_ex_leases": "Beräknat: nettoskuld utan leasing (MSEK)",
    "calc_fcf": "Beräknat: fritt kassaflöde, CFO + capex (MSEK)", "calc_effective_tax_rate": "Beräknat: effektiv skattesats",
    "calc_revenue_growth": "Beräknat: omsättningstillväxt", "calc_ebit_margin": "Beräknat: rörelsemarginal",
    "calc_implied_shares_dec": "Beräknat: antal noterade aktier (börsvärde / kurs)",
}
PANEL_PCT = ["Totalavkastning kalenderår", "Beräknat: effektiv skattesats", "Beräknat: omsättningstillväxt",
             "Beräknat: rörelsemarginal"]

QC_SV = {"missing_year": "Saknat år", "revenue_growth": "Extrem omsättningstillväxt", "nonpositive_revenue": "Omsättning noll eller negativ",
         "currency_change": "Byte av redovisningsvaluta", "non_sek_reporting": "Redovisar i annan valuta än SEK",
         "ifrs16_jump": "Hopp i nettoskuld 2019 (IFRS 16)", "tax_rate_outlier": "Ovanlig skattesats",
         "shares_change": "Stor ändring i antal aktier", "dual_class": "Flera aktieslag"}


def names():
    return pd.read_excel(config.COMPANIES_FILE).set_index("ric")["namn"]


def add_sheet(wb, title, df, pct=(), money=(), num=(), date_cols=(), widths=None, note=None):
    ws = wb.create_sheet(title)
    start = 1
    if note:
        ws.cell(row=1, column=1, value=note).font = Font(italic=True, color="52514E")
        start = 3
    nxt, hr = summ.write_table(ws, df, start, pct=pct, money=money, num=num)
    for j, col in enumerate(df.columns, 1):
        if col in date_cols:
            for r in range(hr + 1, hr + len(df) + 1):
                ws.cell(row=r, column=j).number_format = "yyyy-mm-dd"
    for c in ws[hr]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[hr].height = 48
    summ.finish(ws, widths=widths, freeze_row=hr)
    ws.freeze_panes = ws.cell(row=hr + 1, column=3 if df.shape[1] > 4 else 1)
    ws.auto_filter.ref = f"A{hr}:{ws.cell(row=hr, column=df.shape[1]).column_letter}{hr + len(df)}"
    return ws


def main():
    nm = names()
    wb = Workbook()
    ws = wb.active
    ws.title = "Läs först"
    ws["A1"] = f"{config.THESIS_TITLE} Rådata till studien"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"{config.AUTHORS_TEXT} · {config.THESIS_INSTITUTION} · {config.COPYRIGHT}"
    ws["A2"].font = Font(italic=True, color="52514E")
    ws["A3"] = ("All data är hämtad från LSEG Workspace i november 2026, utom bolagslistan. Programmen läser samma data "
                "från teknik/data/. Den här filen är bara till för att läsa och ändras inte av programmen.")
    tabs = pd.DataFrame([
        ("Bolag", "De 45 bolagen med grupp (A/B), kommentar och bransch.", "bolag.xlsx, LSEG TR.GICSSector"),
        ("Bokslut", "Årsbokslut per bolag och räkenskapsår 2004–2025, som de ursprungligen rapporterades, i miljoner kronor. "
                    "Kolumner som börjar med 'Beräknat' är räknade av oss.", "LSEG, fält TR.Revenue, TR.EBIT m.fl. (se teknik/config.py)"),
        ("Aktier månadsvis", "Aktiekurs, börsvärde, antal aktier och totalavkastning inklusive utdelning per månad.",
         "LSEG TR.PriceClose, TR.CompanyMarketCap, TR.SharesOutstanding, TR.TotalReturn"),
        ("Index månadsvis", "OMXSBGI, OMXSGI och OMXS30GI, nivå och månadsavkastning.", "LSEG"),
        ("Räntor", "Svensk 10-årig statsobligation och 3-månaders statsskuldväxel, avkastning i procent per år, månadsvis.",
         "LSEG SE10YT=RR och SE3MT=RR"),
        ("KPI", "Svensk konsumentprisindex, månadsvis.", "LSEG aSECPI"),
        ("Analytikerprognoser", "Analytikernas genomsnittliga prognos för omsättning 1–3 år framåt, per 31 december.", "LSEG I/B/E/S TR.RevenueMean"),
        ("Förvärv", "Utbetalningar för förvärv av bolag per räkenskapsår (negativt tal). Bara år med förvärv finns med.",
         "LSEG TR.AcquisitionOfBusiness"),
        ("Växelkurs", "EUR/SEK vid årsskiftet 2008 och 2009, för indelningen i Large Cap.", "LSEG EURSEK="),
        ("Kvalitetskontroll", "Flaggor från den automatiska kontrollen av datan. En flagga betyder 'titta på detta', inte fel.",
         "Steg 04"),
    ], columns=["Flik", "Innehåll", "Källa"])
    nxt, hr = summ.write_table(ws, tabs, 4, title="Flikarna")
    summ.finish(ws, widths=[22, 95, 55], wrap_cols=(2, 3))
    ws["A3"].alignment = Alignment(wrap_text=False)

    # Bolag
    b = pd.read_excel(config.COMPANIES_FILE)
    sect = pd.read_csv(D / "bransch.csv").set_index("ric")["gics_sektor"]
    from rdcf.ekonometri import SECTOR_SV
    b["Bransch"] = b["ric"].map(sect).map(lambda s: SECTOR_SV.get(s, {"Communication Services": "Telekom",
                                                                     "Consumer Staples": "Dagligvaror"}.get(s, s)))
    b = b.rename(columns={"ric": "RIC-kod", "namn": "Bolag", "grupp": "Grupp", "kommentar": "Kommentar",
                          "gammalt_urval": "I gamla urvalet"})
    add_sheet(wb, "Bolag", b[["Bolag", "RIC-kod", "Grupp", "I gamla urvalet", "Bransch", "Kommentar"]],
              widths=[22, 14, 8, 10, 20, 40])

    # Point-in-time-urvalet
    pit = pd.read_excel(config.PIT_FILE, sheet_name="urval").rename(columns={
        "ric": "RIC-kod", "namn": "Bolag", "year": "Large Cap 31 dec år", "gammalt_urval": "I gamla urvalet",
        "nasdaq_namn": "Namn i Nasdaqs lista", "kalla": "Källa"})
    add_sheet(wb, "Point-in-time-urval", pit[["Bolag", "RIC-kod", "Large Cap 31 dec år", "I gamla urvalet",
                                             "Namn i Nasdaqs lista", "Källa"]], widths=[22, 14, 10, 10, 28, 70],
              note="Alla bolag med primärnotering på Nasdaq Stockholm Large Cap vid varje 31 december, efter uteslutningarna. Källor i 4_kallor/nasdaq.")

    # Ifyllt ur årsredovisningar
    lg = pd.read_csv(config.LOG_DIR / "ifyllnad_logg.csv")
    lg["Bolag"] = lg["ric"].map(nm)
    lg = lg[["Bolag", "ric", "ar", "variabel", "varde_msek", "atgard", "orsak", "dokument", "sida"]].rename(columns={
        "ric": "RIC-kod", "ar": "Räkenskapsår", "variabel": "Variabel", "varde_msek": "Värde (MSEK)",
        "atgard": "Åtgärd", "orsak": "Orsak", "dokument": "Dokument", "sida": "Sida"})
    add_sheet(wb, "Ifyllt ur årsredovisningar", lg, money=["Värde (MSEK)"], widths=[20, 12, 10, 16, 14, 20, 34, 40, 8],
              note="Bara luckor i LSEG fylls. Källa, länk och citat per datapunkt finns i 1_data/kallor_ifyllda.csv.")

    # Bokslut
    p = pd.read_csv(D / "panel_ifylld.csv", parse_dates=["fiscal_year_end"])   # LSEG + ifyllda luckor
    p = p[[c for c in PANEL_COLS if c in p.columns]].rename(columns=PANEL_COLS)
    money = [c for c in p.columns if "(MSEK)" in c or "(SEK)" in c or "miljoner" in c or "aktieslag" in c]
    add_sheet(wb, "Bokslut", p, pct=PANEL_PCT, money=money, date_cols=["Räkenskapsårets slut"],
              widths=[20, 11, 10, 12, 10] + [16] * (p.shape[1] - 5))

    # Aktier månadsvis
    m = pd.read_csv(D / "market_monthly_stocks.csv")
    m["Bolag"] = m["ric"].map(nm)
    m["total_return"] = m["total_return"] / 100
    m = m[["Bolag", "ric", "month", "price", "market_cap", "shares_out", "total_return"]].rename(columns={
        "ric": "RIC-kod", "month": "Månad", "price": "Aktiekurs (SEK, justerad)",
        "market_cap": "Börsvärde, noterade aktieslag (SEK)", "shares_out": "Antal aktier i RIC:ens aktieslag",
        "total_return": "Totalavkastning under månaden"})
    add_sheet(wb, "Aktier månadsvis", m, pct=["Totalavkastning under månaden"],
              money=["Börsvärde, noterade aktieslag (SEK)", "Antal aktier i RIC:ens aktieslag"],
              num=["Aktiekurs (SEK, justerad)"], widths=[20, 11, 10, 14, 20, 18, 16])

    # Index
    i = pd.read_csv(D / "index_monthly.csv")[["ric", "month", "index_level", "index_return"]].rename(columns={
        "ric": "Index", "month": "Månad", "index_level": "Indexnivå", "index_return": "Avkastning under månaden"})
    add_sheet(wb, "Index månadsvis", i, pct=["Avkastning under månaden"], num=["Indexnivå"], widths=[12, 10, 12, 16])

    # Räntor
    r10 = pd.read_csv(D / "se10y_monthly.csv")
    r3 = pd.read_csv(D / "se3m_monthly.csv")
    r = pd.DataFrame({"Månad": pd.to_datetime(r10["Date"]).dt.strftime("%Y-%m"),
                      "10-årig statsobligation, bid (procent)": r10["B_YLD_1"],
                      "10-årig, alternativ kolumn ISMA (procent)": r10["ISMA_B_YLD"],
                      "10-årig, mittkurs (procent)": r10["MID_YLD_1"]})
    r3m = pd.DataFrame({"Månad": pd.to_datetime(r3["Date"]).dt.strftime("%Y-%m"),
                        "3-månaders statsskuldväxel, bid (procent)": r3["B_YLD_1"],
                        "3-månaders, mittkurs (procent)": r3["MID_YLD_1"]})
    r = r.merge(r3m, on="Månad", how="outer")
    add_sheet(wb, "Räntor", r, num=list(r.columns[1:]), widths=[10, 18, 18, 16, 18, 16],
              note="Avkastning i procent per år. Modellen använder december varje år. B_YLD_1 saknas december 2014, då används ISMA-kolumnen.")

    # KPI
    k = pd.read_csv(D / "kpi_monthly.csv")
    k = pd.DataFrame({"Månad": pd.to_datetime(k["Date"]).dt.strftime("%Y-%m"), "KPI (indexnivå)": k["kpi"]})
    add_sheet(wb, "KPI", k, num=["KPI (indexnivå)"], widths=[10, 16])

    # Analytiker
    a = pd.read_csv(D / "ibes_revenue_consensus.csv")
    a["Bolag"] = a["ric"].map(nm)
    a = a[["Bolag", "ric", "as_of", "rev_consensus_fy1", "rev_consensus_fy2", "rev_consensus_fy3"]].rename(columns={
        "ric": "RIC-kod", "as_of": "Prognos per", "rev_consensus_fy1": "Omsättning år 1 (MSEK)",
        "rev_consensus_fy2": "Omsättning år 2 (MSEK)", "rev_consensus_fy3": "Omsättning år 3 (MSEK)"})
    add_sheet(wb, "Analytikerprognoser", a, money=["Omsättning år 1 (MSEK)", "Omsättning år 2 (MSEK)", "Omsättning år 3 (MSEK)"],
              widths=[20, 11, 12, 16, 16, 16], note="År 1 är det räkenskapsår som just slutat vid prognosdatumet.")

    # Förvärv
    f = pd.read_csv(D / "forvarv_ifylld.csv")
    f["Bolag"] = f["ric"].map(nm)
    f = f.sort_values(["Bolag", "fiscal_year"])[["Bolag", "ric", "fiscal_year", "acquisitions"]].rename(columns={
        "ric": "RIC-kod", "fiscal_year": "Räkenskapsår", "acquisitions": "Förvärv av bolag (MSEK, negativt = utbetalning)"})
    add_sheet(wb, "Förvärv", f, money=["Förvärv av bolag (MSEK, negativt = utbetalning)"], widths=[20, 11, 12, 22])

    # Växelkurs
    fx = pd.read_csv(D / "eursek.csv").iloc[0]
    add_sheet(wb, "Växelkurs", pd.DataFrame({"Datum": ["2008-12-31", "2009-12-31"],
                                             "EUR/SEK (mittkurs)": [fx["large_cap_2008"], fx["large_cap_2009"]]}),
              num=["EUR/SEK (mittkurs)"], widths=[14, 16])

    # Kvalitetskontroll
    q = pd.read_csv(config.LOG_DIR / "qc_flags.csv")
    q["Bolag"] = q["ric"].map(nm)
    q["Kontroll"] = q["check"].map(lambda c: QC_SV.get(c, c))
    q["År"] = q["fiscal_year"].map(lambda v: "" if pd.isna(v) else int(v))
    q = q[["Bolag", "ric", "År", "Kontroll", "detail"]].rename(columns={"ric": "RIC-kod", "detail": "Detalj"})
    add_sheet(wb, "Kvalitetskontroll", q, widths=[20, 11, 7, 30, 60])

    config.mark_workbook(wb, "rådata")
    wb.save(OUT)
    print(f"Sparat: {OUT}")
    style_company_list()


def style_company_list():
    """Snyggar till bolag.xlsx (fetstil, bredd, frysta rubriker). Innehållet ändras inte."""
    from openpyxl import load_workbook
    before = pd.read_excel(config.COMPANIES_FILE)
    wb = load_workbook(config.COMPANIES_FILE)
    ws = wb.active
    ws.title = "Bolag"
    for c in ws[1]:
        c.font, c.fill = summ.BOLD, summ.HEAD_FILL
    for col, w in zip("ABCDE", [14, 22, 8, 45, 12]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"
    config.mark_workbook(wb, "bolagslista")
    wb.save(config.COMPANIES_FILE)
    assert pd.read_excel(config.COMPANIES_FILE).equals(before), "bolag.xlsx ändrades"


if __name__ == "__main__":
    main()
