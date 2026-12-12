"""
ALLA MODELLANTAGANDEN för reverse DCF på ett ställe.

config.py styr datainsamlingen. Den här filen styr analysen.
Ändra ett värde här och kör 05_reverse_dcf.py igen: det är hela
känslighetsanalysen. Varje körning sparar en kopia av antagandena i
resultatfilen (fliken "antaganden"), så att varje tabell i uppsatsen
kan kopplas till exakt de antaganden som gav den.
"""

# ---------------------------------------------------------------------------
# Värderingstidpunkter
# ---------------------------------------------------------------------------
VALUATION_YEARS = list(range(2009, 2021))   # värdering per 31 dec varje år
MODEL_HISTORY_START_YEAR = 2004   # modellens historik (marginal, sales-to-capital) börjar här som tidigare.
                                  # 2003 hämtas bara för historisk femårstillväxt (forskningsfråga 4).
INFO_LAG_MONTHS = 3
# Ett räkenskapsår räknas som KÄNT vid värderingsdagen först om det slutade minst
# INFO_LAG_MONTHS månader tidigare. Per 31 dec 2009 är alltså FY2008 basår för
# bolag med kalenderår (bokslutskommunikén för 2009 kommer först i feb 2010),
# medan Addtech (bokslut 31 mars) har FY som slutade mars 2009 som basår.

# ---------------------------------------------------------------------------
# Modell
# ---------------------------------------------------------------------------
MODEL = "revenue"
# "revenue": huvudmodell. Omsättningen växer med g i FORECAST_YEARS år, med
#            normaliserad rörelsemarginal och återinvestering via
#            sales-to-capital (Rappaport & Mauboussin 2001; Damodaran 2012).
#            Implicit g är då direkt jämförbar med faktisk omsättningstillväxt.
# "fcf":     robusthet. Normaliserat fritt kassaflöde växer med g i
#            FORECAST_YEARS år, sedan Gordon-tillväxt.

FORECAST_YEARS = 10          # prognosperiod (competitive advantage period)
TERMINAL_GROWTH = 0.02       # evig tillväxt efter prognosperioden (Riksbankens inflationsmål)
TERMINAL_ROIC = "wacc"
# Avkastning på nya investeringar efter prognosperioden.
# "wacc": tillväxten skapar inget värde i evighet (konkurrensen har eroderat
#         överavkastningen). Då blir terminalvärdet NOPAT/WACC och oberoende av
#         TERMINAL_GROWTH. Försiktigt och vanligt antagande (Damodaran).
# Ett tal, t.ex. 0.15: bolaget behåller 15 % ROIC i evighet (känslighetsanalys).

MARGIN_YEARS = 3             # normaliserad EBIT-marginal = summa EBIT / summa omsättning, senaste N kända år
FCF_YEARS = 3                # (bara MODEL="fcf") normaliserat FCF = snitt av senaste N kända år

CAPITAL_RELEASE = False      # True: krympande bolag frigör kapital (negativ investering). Kan ge två lösningar.

SALES_TO_CAPITAL_YEARS = 5   # omsättningsökning / nettoinvesteringar, senaste N kända år
SALES_TO_CAPITAL_MIN_YEARS = 3  # minst så många år (panelen börjar 2004, så 2009 har bara 4)
SALES_TO_CAPITAL_BOUNDS = (0.5, 10.0)
# Nettoinvestering = capex - av- och nedskrivningar + ökning av rörelsekapital.
# Om historiken ger ett orimligt eller negativt värde används medianen för
# samma värderingsår i urvalet (och det markeras i kolumnen s2c_source).
# OBS: förvärv ingår inte i capex. För förvärvsdrivna bolag ser tillväxten
# därför "gratis" ut, och värdet hamnar mot den övre gränsen. Diskutera det.

TAX_RATE = "statutory"       # "statutory" (svensk bolagsskatt) eller "effective" (snitt, senaste 3 år)
STATUTORY_TAX = {            # svensk bolagsskattesats per inkomstår (faktiskt gällande)
    **{y: 0.28 for y in range(2003, 2009)},
    **{y: 0.263 for y in range(2009, 2013)},
    **{y: 0.22 for y in range(2013, 2019)},
    2019: 0.214, 2020: 0.214,
    **{y: 0.206 for y in range(2021, 2031)},
}
# A4: vid värderingen används den skattesats som var BESLUTAD för varje framtida år, inte
# bara den som gällde år t. (beslutsår, första inkomstår, skattesats).
TAX_LEGISLATION = [
    (2008, 2009, 0.263),
    (2012, 2013, 0.22),
    (2018, 2019, 0.214),
    (2018, 2021, 0.206),
]

# A2: IFRS 16 (från 2019) flyttar leasing till avskrivningar men inte till capex, så
# kapitalbehovet ser för litet ut. Från värderingsåret IFRS16_S2C_FROM_VALUATION_YEAR räknas
# sales-to-capital bara på räkenskapsår som slutade före IFRS16_FIRST_FYEND.
IFRS16_FIRST_FYEND = "2019-12-31"
IFRS16_S2C_FROM_VALUATION_YEAR = 2020

# A1: nettoskulden kommer från senaste kända bokslut, men börsvärdet gäller 31 dec år t.
# Utdelningar och återköp som betalats mellan bokslutet och värderingsdagen har lämnat
# bolaget och läggs därför till nettoskulden. Belopp: nästa räkenskapsårs utbetalningar
# (TR.CashDividendsPaid, positivt, plus återköp TR.RepurchaseRetirementOfCommon, negativt) gånger andelen av det året som
# har passerat vid värderingsdagen (högst 1). Saknad återköpsrad i LSEG = inga återköp (0).
ADJUST_NET_DEBT_FOR_DISTRIBUTIONS = True

# ---------------------------------------------------------------------------
# Enterprise value från marknaden
# ---------------------------------------------------------------------------
NET_DEBT_DEFINITION = "incl_leases"
# "incl_leases": räntebärande skulder inkl. leasing minus kassa. Konsekvent med
#                IFRS 16 från 2019 (leasingavgifter ligger då utanför EBIT och CFO).
# "ex_leases":   leasingskulder borträknade alla år (känslighetsanalys).
INCLUDE_MINORITY = True
ADJUST_UNLISTED_SHARES = True
# TR.CompanyMarketCap omfattar bara NOTERADE aktieslag. Hos t.ex. H&M, Assa Abloy,
# NIBE och Securitas är A-aktien onoterad och saknas då i börsvärdet (verifierat
# 2026-11-19: H&M 13 %, Assa 5 %, NIBE 13 %, Securitas 5 %). Andelen onoterade
# aktier per bolag = 1 - (noterade / alla), där noterade = börsvärde / kurs och
# alla = TR.F.ComShrOutsTot. Medianen över värderingsåren används, och
# börsvärdet räknas upp: eget kapital = börsvärde / (1 - andel).
UNLISTED_FRACTION_BOUNDS = (0.01, 0.40)   # andelar under 1 % räknas som 0 (brus)
UNLISTED_FRACTION_OVERRIDE = {}
# Verifierade andelar från årsredovisningen går före den framräknade, t.ex.
# {"SKAb.ST": 0.0}. Kontrollera listan i results/onoterade_andelar.csv: kvoten kan
# också fånga egna återköpta aktier, som INTE ska värderas.      # minoritetsintressen läggs till i EV (de äger en del av kassaflödet)

# ---------------------------------------------------------------------------
# Diskonteringsränta (WACC)
# ---------------------------------------------------------------------------
RATE_COLUMNS = ["B_YLD_1", "ISMA_B_YLD", "MID_YLD_1"]  # 10-årsränta: första kolumnen med värde används
RISK_FREE_FLOOR = None       # t.ex. 0.02 för känslighetsanalys med "normaliserad" ränta
MARKET_RISK_PREMIUM = 0.06   # ange källa i uppsatsen, t.ex. PwC:s Riskpremiestudie för respektive år
USE_MRP_BY_YEAR = True       # False = fast MARKET_RISK_PREMIUM alla år (känslighetsanalys)
MRP_BY_YEAR = {
    # PwC "Riskpremien på den svenska aktiemarknaden", studien PUBLICERAD år t
    # (enkät våren t) används för värdering 31 dec år t: känd vid värderingsdagen.
    # Förstahandskällor (sparade i kallor/pwc/):
    #   2009-2019: PwC 2019, diagrammet "Utveckling av marknadsriskpremien"
    #              (okt 1998 - mars 2019). Studierna feb 2009, mars 2010 ... mars 2019.
    #   2020:      PwC 2020, enkät 27 mars - 14 maj 2020 (covid), 7,7 %.
    # PwC mäter premien "givet den under mätperioden rådande räntan på en 10-årig
    # svensk statsobligation" (PwC 2019, fotnot 2). Premien ska alltså läggas på den
    # FAKTISKA 10-årsräntan, inte en normaliserad, vilket modellen gör.
    2009: 0.054, 2010: 0.046, 2011: 0.045, 2012: 0.058, 2013: 0.060, 2014: 0.056,
    2015: 0.068, 2016: 0.065, 2017: 0.065, 2018: 0.064, 2019: 0.068, 2020: 0.077,
}

BETA_INDEX = ".OMXSBGI"      # OMXSGI finns i LSEG först från 2008, OMXSBGI från 2003
BETA_MONTHS = 60             # månadsavkastningar bakåt från värderingsdagen
BETA_MIN_MONTHS = 36         # färre observationer: använd årets urvalsmedian
BETA_ADJUSTMENT = "blume"    # "blume": 0.67*beta + 0.33 (mot 1 över tid), eller None
BETA_BOUNDS = (0.3, 2.5)

DEBT_SPREAD = 0.015          # kostnad för skuld före skatt = riskfri ränta + spread
WACC_MIN_SPREAD_OVER_G = 0.01  # WACC måste vara minst TERMINAL_GROWTH + detta

# ---------------------------------------------------------------------------
# Lösare och jämförelse
# ---------------------------------------------------------------------------
SOLVER_BOUNDS = (-0.50, 1.00)    # sök implicit g mellan -50 % och +100 % per år
REALIZED_HORIZONS = [3, 5, 10]   # faktisk omsättnings-CAGR från basåret, i år
TRUNCATE_REALIZED_FOR_EXITS = True
MIN_TRUNCATED_YEARS = 2          # avkortad faktisk tillväxt kortare än så: bolagsåret faller bort (flaggas)
# Bolag som avnoteras inom horisonten: faktisk tillväxt räknas till sista tillgängliga
# räkenskapsår (minst ett helt år efter basåret) och flaggas "försvinner inom horisonten".
MAIN_HORIZON = 5                 # den horisont som används i gap-tabellen
