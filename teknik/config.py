"""
Alla inställningar för datainsamlingen på ETT ställe.

Ändra här, inte i skripten. Det gör det enkelt att beskriva
datainsamlingen i metodavsnittet: allt som styr vad som hämtas står i den här filen.

VIKTIGT: Fältnamnen nedan är KANDIDATER. Kör 02_verify_fields.py och kontrollera
varje fält i Data Item Browser (DIB) i Workspace innan den skarpa körningen.
Byt ut de fält som inte ger data eller som betyder något annat än ni tror.
"""
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Period och format
# ---------------------------------------------------------------------------
START_YEAR = 2003          # 2003 behövs för historisk femårstillväxt vid värderingen 2009
END_YEAR = 2025
CURRENCY = "SEK"
SCALE = 6                 # 6 = miljoner SEK för bokslutsdata (marknadsdata skalas inte)
TEST_RIC = "VOLVb.ST"     # Volvo B, används i test och fältverifiering

# ---------------------------------------------------------------------------
# Hämtning i omgångar
# ---------------------------------------------------------------------------
BATCH_SIZE = 5            # antal bolag per anrop
PAUSE_SECONDS = 2         # paus efter varje anrop
MAX_RETRIES = 3           # nya försök vid fel (väntetiden fördubblas varje gång)

# ---------------------------------------------------------------------------
# Kataloger
# ---------------------------------------------------------------------------
# Mappstruktur (se LÄS_MIG_FÖRST.pdf i projektroten). Det människor öppnar (Excel, PDF)
# ligger i de numrerade mapparna. Programmens arbetsfiler (CSV) ligger här i teknik/.
TEKNIK_DIR = Path(__file__).resolve().parent          # teknik/
BASE_DIR = TEKNIK_DIR.parent                           # projektroten
DATA_DIR = TEKNIK_DIR / "data"                         # rådata från LSEG (CSV, läses av koden)
DATA_EXCEL_DIR = BASE_DIR / "1_data"                   # DATA.xlsx och bolag.xlsx för läsning
RAW_DIR = DATA_DIR / "raw"
CODE_DIR = BASE_DIR / "2_kod"
# Urval. "pit" (huvudanalys): alla bolag på Nasdaq Stockholm Large Cap vid varje 31 december
# 2009-2020 enligt Nasdaqs listor (1_data/pit_large_cap.xlsx). "gammalt": de 45 bolag som var
# Large Cap vid urvalet 2026 och noterade sedan 2004 (jämförelse). Väljs med miljövariabeln URVAL.
URVAL = os.environ.get("URVAL", "pit")
if URVAL not in ("pit", "gammalt"):
    raise ValueError(f"URVAL måste vara 'pit' eller 'gammalt', inte {URVAL!r}")
URVAL_NAMN = {"pit": "Point-in-time (huvudanalys)", "gammalt": "Gamla urvalet (45 bolag)"}[URVAL]
MELLANRESULTAT_DIR = TEKNIK_DIR / "mellanresultat"
RESULTS_DIR = MELLANRESULTAT_DIR / URVAL                # detaljfiler för valt urval
SUMMARY_DIR = BASE_DIR / "3_resultat"                  # RESULTAT_SAMMANFATTNING.xlsx
FIGURE_DIR = BASE_DIR / "5_uppsats" / "figurer"
LOG_DIR = TEKNIK_DIR / "logs"
COMPANIES_FILE = DATA_EXCEL_DIR / "bolag.xlsx"
PIT_FILE = DATA_EXCEL_DIR / "pit_large_cap.xlsx"         # vilka bolag som var Large Cap varje 31 dec
FILLED_FILE = DATA_EXCEL_DIR / "kallor_ifyllda.csv"       # luckor ifyllda ur årsredovisningar        # bolagslistan, redigeras i Excel
TEXT_DIR = TEKNIK_DIR / "text"                         # textkällor till PDF:erna

# ---------------------------------------------------------------------------
# Uppsatsen: titel och författare. Används i ALLA filer (PDF, webbsida, Excel, figurer).
# Ändra här, kör sedan kor_allt.command.
# ---------------------------------------------------------------------------
THESIS_TITLE = "Vad förutsatte börsen?"
THESIS_SUBTITLE = "En reverse DCF-studie av marknadsimplicerad tillväxt i svenska storbolag 2009–2020"
THESIS_FULL_TITLE = f"{THESIS_TITLE} {THESIS_SUBTITLE}"
THESIS_INSTITUTION = "Kandidatuppsats i finansiering, Stockholm Business School, Stockholms universitet"
AUTHORS = ["Bardia Ghahremani", "Sam Honarvar", "Ulf Rehnström"]
AUTHORS_TEXT = ", ".join(AUTHORS[:-1]) + " och " + AUTHORS[-1]
COPYRIGHT = f"© 2026 {AUTHORS_TEXT}. Alla rättigheter förbehållna."
PNG_METADATA = {"Title": THESIS_FULL_TITLE, "Author": AUTHORS_TEXT, "Copyright": COPYRIGHT}


def mark_workbook(wb, title_suffix=""):
    """Sätter titel, författare och upphovsrätt i en Excel-fils egenskaper."""
    wb.properties.title = THESIS_FULL_TITLE + (f" ({title_suffix})" if title_suffix else "")
    wb.properties.creator = AUTHORS_TEXT
    wb.properties.lastModifiedBy = AUTHORS_TEXT
    wb.properties.description = COPYRIGHT
    wb.properties.subject = THESIS_INSTITUTION
LSEG_CONFIG_JSON = TEKNIK_DIR / "lseg-data.config.json"   # app key, läses av lseg_utils.py

# ---------------------------------------------------------------------------
# Parametrar för bokslutsdata (årsvis, räkenskapsår)
# SDate/EDate är RELATIVA räkenskapsår: 0 = senaste rapporterade året,
# -22 = 22 år bakåt. Skriptet filtrerar sedan fram START_YEAR..END_YEAR.
# ---------------------------------------------------------------------------
FUNDAMENTAL_PARAMS = {
    "SDate": "0",
    "EDate": "-23",
    "Period": "FY0",
    "Frq": "FY",
    "Curn": CURRENCY,
    "Scale": SCALE,
    # "Orig" = siffrorna som de ursprungligen rapporterades (ingen look-ahead).
    # "Rsdt" = senare omräknade siffror. Kontrollera parameternamnet i DIB
    # (fliken Parameters för t.ex. TR.Revenue). Ta bort raden om den ger fel.
    "ReportingState": "Orig",
}

# ---------------------------------------------------------------------------
# Bokslutsfält: variabelnamn i panelen -> LSEG-fält (KANDIDATER)
# ---------------------------------------------------------------------------
# Verifierade mot Volvo B 2026-11-15 (se logs/field_verification.csv).
FUNDAMENTAL_FIELDS = {
    "revenue":            "TR.Revenue",
    "ebit":               "TR.EBIT",
    # TR.DepreciationAmort finns bara 2019-. Kassaflödets två poster täcker hela perioden:
    "depreciation":       "TR.DepreciationDepletion",   # avskrivningar, 2003-
    "amortization":       "TR.Amortization",            # immateriella, från ca 2009
    "capex":              "TR.CapitalExpenditures",     # NEGATIVT tal (utbetalning)
    "receivables":        "TR.TotalReceivablesNet",
    "inventory":          "TR.TotalInventory",
    "payables":           "TR.AccountsPayable",
    "current_assets":     "TR.TotalCurrentAssets",
    "current_liab":       "TR.TotalCurrentLiabilities",
    "cash_st_inv":        "TR.CashAndSTInvestments",
    "total_debt":         "TR.TotalDebt",
    "lease_liabilities":  "TR.CapitalLeaseObligations",  # hoppar 2019 (IFRS 16)
    # OBS: LSEG:s nettoskuld = skuld - kassa + minoritet. Använd calc_net_debt i DCF:en.
    "net_debt_lseg":      "TR.NetDebt",
    "minority_interest":  "TR.MinorityInterestNonRedeemable",  # minoritet i balansräkningen
    "pretax_income":      "TR.IncomeBeforeTax",
    "income_tax":         "TR.ProvisionForIncomeTaxes",
    "cash_taxes_paid":    "TR.CashTaxesPaid",
    "cfo":                "TR.CashFromOperatingActivities",
    # LSEG:s FCF avviker kraftigt från CFO + capex (Volvo 2025: -7 036 mot 19 466).
    # Hämtas för jämförelse, men använd calc_fcf.
    "fcf_lseg":           "TR.FreeCashFlow",
    # Totalt antal aktier, ALLA aktieslag inkl. onoterade (miljoner). Justerat för
    # splittar och emissioner på samma sätt som kurserna. Används för att räkna upp
    # börsvärdet, eftersom TR.CompanyMarketCap bara omfattar NOTERADE aktieslag.
    "total_shares":       "TR.F.ComShrOutsTot",
    "dividends_paid":     "TR.CashDividendsPaid",          # utbetald utdelning (POSITIVT belopp), A1
    "buybacks":           "TR.RepurchaseRetirementOfCommon", # återköp av egna aktier (negativt), A1
}

# Alternativ som 02_verify_fields.py också testar (för dokumentation av valet).
FIELD_ALTERNATIVES = {
    "revenue":           ["TR.TotalRevenue"],
    "depreciation":      ["TR.DepreciationAmort"],
    "capex":             ["TR.PurchaseOfFixedAssets"],
    "pretax_income":     ["TR.NetIncomeBeforeTaxes"],
    "minority_interest": ["TR.MinorityInterest"],   # = minoritetens andel av resultatet, ej balans
}

# Rapportvaluta (hämtas UTAN Curn för att se om bolaget bytt redovisningsvaluta)
CURRENCY_CHECK_FIELD = "TR.Revenue"

# ---------------------------------------------------------------------------
# Marknadsdata per bolag, månadsvis
# ---------------------------------------------------------------------------
MARKET_FIELDS = {
    "price":        "TR.PriceClose",
    "market_cap":   "TR.CompanyMarketCap",   # HELA bolaget, alla aktieslag (verifierat)
    "shares_out":   "TR.SharesOutstanding",  # bara DETTA aktieslag (Volvo B: 1,59 mdr av 2,03)
    "total_return": "TR.TotalReturn",        # periodavkastning inkl. utdelning, i procent
}
MARKET_PARAMS = {
    "SDate": f"{START_YEAR - 1}-12-01",   # dec året innan, så att jan START_YEAR får avkastning
    "EDate": f"{END_YEAR}-12-31",
    "Frq": "M",
    "Curn": CURRENCY,
}
# TR.TotalReturn levereras i procent (5.2 = 5,2 %). Verifierat i steg 2.
TOTAL_RETURN_IN_PERCENT = True

# ---------------------------------------------------------------------------
# Index och ränta
# ---------------------------------------------------------------------------
# OBS: LSEG har .OMXSGI först från 2008-01. För beta 2004- används OMXSBGI
# (Benchmark Gross, från 2003). Alla tre sparas så att valet kan robusthetstestas.
INDEX_RICS = [".OMXSBGI", ".OMXSGI", ".OMXS30GI"]
INDEX_FIELD = "TR.PriceClose"
RATE_RIC = "SE10YT=RR"           # svensk 10-årig statsobligation (benchmark)
KPI_RIC = "aSECPI"              # svensk KPI, indexnivå månadsvis (för inflationsjustering)
RATE_FIELD = "B_YLD_1"           # avkastning i procent (stängning, bid). Alla kolumner sparas ändå.

# ---------------------------------------------------------------------------
# Analytikerkonsensus (valfritt), I/B/E/S
# ---------------------------------------------------------------------------
FETCH_IBES = True
IBES_FIELD = "TR.RevenueMean"
IBES_PERIODS = ["FY1", "FY2", "FY3"]
IBES_YEARS = list(range(2009, 2021))    # konsensus per 31 dec 2009..2020

# ---------------------------------------------------------------------------
# Kvalitetskontroll (04_quality_check.py)
# ---------------------------------------------------------------------------
QC_GROWTH_LIMIT = 1.00          # flagga omsättningstillväxt över +-100 %
QC_SHARES_CHANGE_LIMIT = 0.50   # flagga förändring av antal aktier över +-50 %
QC_MCAP_MISMATCH = 0.10         # kurs x aktier avviker >10 % från börsvärdet = flera aktieslag
QC_IFRS16_YEAR = 2019
QC_IFRS16_REL_REVENUE = 0.02    # nettoskuldshopp > 2 % av omsättningen
QC_IFRS16_VS_MEDIAN = 2.0       # och > 2 gånger bolagets normala årliga förändring
