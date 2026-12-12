> **Teknisk dokumentation.** Läs `LÄS_MIG_FÖRST.md` i projektroten först.
> Sedan 2026-11-20 gäller ny mappstruktur. Sökvägar i texten nedan avser den gamla:
> `data/` heter nu `1_data/`, skripten ligger i `2_kod/`, `results/` heter `3_resultat/detaljer/`,
> `kallor/` heter `4_kallor/` och config, modellkod, tester och loggar ligger i `teknik/`.
> Kör skripten från projektroten med `teknik/.venv/bin/python 2_kod/<steg>.py`.

# Datainsamling: reverse DCF, Nasdaq Stockholm Large Cap 2004–2025

| Fil | Vad den gör |
|---|---|
| `config.py` | Alla inställningar: år, valuta, fältnamn, omgångsstorlek, gränser för kontroller |
| `lseg_utils.py` | Session, loggning, anrop med paus och omförsök |
| `01_test_access.py` | Steg 1: testar åtkomst (Volvo B, omsättning) |
| `02_verify_fields.py` | Steg 2: testar varje kandidatfält mot Volvo B |
| `03_fetch_all.py` | Steg 3: hämtar hela urvalet |
| `04_quality_check.py` | Steg 4: flaggar avvikelser |
| `bolag.csv` | Er bolagslista (`ric,namn`). Fyll i alla ca 40 bolag |

---

## Steg 1. Kontrollera åtkomst

### A. I CodeBook (enklast, ingen app key behövs)
1. Öppna Workspace och sök på **CodeBook** i sökfältet.
2. Skapa en ny Python-notebook och klistra in innehållet i `01_test_access.py`.
3. Kör cellen. Ni ska få en tabell med ca 22 rader omsättning för Volvo B.

Ladda upp alla `.py`-filer och `bolag.csv` till CodeBook (Upload-knappen i filpanelen) och kör `!python 03_fetch_all.py` i en cell. Då kan ni köra hela urvalet där.

### B. Lokalt på er dator
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install lseg-data pandas openpyxl
```
1. **Workspace måste vara igång och inloggat på samma dator.** Desktop session pratar med Workspace-programmet, inte direkt med internet.
2. Skapa en app key: skriv `APPKEY` i Workspaces sökfält och öppna **App Key Generator**. Välj ett namn (t.ex. `uppsats`), kryssa i **EDP API** och klicka på *Register New App*. Kopiera nyckeln.
3. Skapa filen `lseg-data.config.json` i projektmappen:
```json
{
  "sessions": {
    "default": "desktop.workspace",
    "desktop": { "workspace": { "app-key": "KLISTRA_IN_ER_NYCKEL" } }
  }
}
```
4. Kör `python 01_test_access.py`.

Lägg inte config-filen med nyckeln i ett publikt GitHub-repo.

### Om något går fel
| Symptom | Trolig orsak | Åtgärd |
|---|---|---|
| Sessionen öppnas inte, "connection refused" eller timeout | Workspace är inte igång eller inte inloggat | Starta Workspace, logga in och vänta tills det laddat klart. Kör igen. |
| "App key" saknas eller är ogiltig | Ingen config-fil, eller fel nyckel | Gör punkt 2–3 ovan. Kontrollera att filen ligger i samma mapp som skriptet. |
| **403 / Forbidden** | Universitetets licens saknar API-åtkomst för ert konto | Testa i CodeBook. Fungerar det där har licensen API-rätt men bara inne i Workspace, så kör allt i CodeBook. Fungerar inget: kontakta biblioteket på SU och fråga efter "Workspace Data API / Data Library access". |
| Tomma värden men inget fel | Fältet finns men saknar data för bolaget eller perioden | Gå till steg 2. |

---

## Steg 2. Bekräfta fältnamn (gissa inte)

Fälten i `config.py` är **kandidater**. Gör så här för varje fält:

1. **Data Item Browser (DIB):** skriv `DIB` i Workspaces sökfält. Sök på t.ex. *revenue*, *capital expenditure*, *net debt*. Öppna fältet och läs:
   - **Definition.** Är det rätt begrepp? T.ex. inkluderar `TR.NetDebt` leasingskulder?
   - **Parameters.** Kontrollera att `Period`, `Frq`, `Curn`, `Scale` och rapportstatus (`ReportingState`, original eller omräknat) finns.
   - Klistra in `VOLVb.ST` som instrument och se förhandsvisningen.
2. **Formula Builder i Excel-tillägget** (valfritt). Där visas samma fält med beskrivning.
3. **Kör `python 02_verify_fields.py`.** För varje kandidat och alternativ visas LSEG:s egen rubrik på fältet, antal år med data och senaste värde. Allt sparas i `logs/field_verification.csv`.
4. **Stäm av 2–3 värden mot Volvos årsredovisning** (t.ex. nettoomsättning och rörelseresultat 2019). Notera eventuella skillnader. LSEG standardiserar, så det kan avvika något från bolagets egna rubriker.
5. Uppdatera `FUNDAMENTAL_FIELDS` i `config.py` med de fält ni valt. Spara `field_verification.csv` som bilaga.

Saker att kontrollera särskilt:
- **Capex** är normalt negativt i kassaflödesdata (utbetalning). Bestäm teckenkonvention.
- **Rörelsekapital.** Skriptet hämtar komponenterna och räknar `calc_op_working_capital = kundfordringar + lager − leverantörsskulder`. Det är renare för DCF än totala omsättningstillgångar.
- **Skatt.** Både kostnadsförd skatt (för effektiv skattesats) och betald skatt (kassaflöde) hämtas.
- **Antal aktier och börsvärde.** För bolag med A- och B-aktier: kontrollera att `TR.CompanyMarketCap` avser **hela bolaget** (alla aktieslag) och inte bara B-aktien.
- **TR.TotalReturn.** Kontrollera om värdet är i procent (5,2) eller decimal (0,052) och sätt `TOTAL_RETURN_IN_PERCENT`.
- **Räntan.** `02_verify_fields.py` visar vilka kolumner `SE10YT=RR` har. Välj avkastningskolumnen (t.ex. `B_YLD_1`) och dokumentera den.
- **"Endast slutliga siffror".** LSEG:s årsdata bygger på årsredovisningen. Parametern för originalrapporterat respektive omräknat (`ReportingState=Orig` eller `Rsdt`) avgör om ni får siffran som marknaden såg då eller senare omräkningar. `Orig` undviker look-ahead bias. Verifiera parameterns namn i DIB. Om den ger fel, ta bort raden i `config.py` och skriv i metoden vilken version ni fick.

---

## Steg 3. Hämta hela urvalet

1. Fyll i `bolag.csv` med alla bolag (RIC-kod och namn). RIC hittar ni genom att söka på bolaget i Workspace. Koden står i rubriken, t.ex. `VOLVb.ST`.
2. Kör:
```bash
python 03_fetch_all.py             # allt, ca 10–20 min för 40 bolag
python 03_fetch_all.py --no-ibes   # utan analytikerkonsensus
```

**Så fungerar det:**
- Bolagen hämtas **5 åt gången** (`BATCH_SIZE`), med **2 sekunders paus** efter varje anrop (`PAUSE_SECONDS`). Det håller er väl under LSEG:s gränser för desktop session (några anrop per sekund och ett dagligt tak).
- **Ett fält per anrop**, tillsammans med periodens slutdatum. Då hamnar varje värde på rätt räkenskapsår även om fälten har olika antal år.
- Vid fel görs **3 nya försök** med allt längre väntan. Ger anropet ändå inget svar loggas det i `logs/failed_requests.csv` och skriptet fortsätter.
- **Saknade värden** blir tomma celler, inte borttagna rader. Panelen har alltid exakt `antal bolag × 22 år` rader. Varje tom cell listas i `logs/missing.csv`.
- Allt loggas med tidsstämpel i `logs/03_fetch_all.log`.

**Resultat:**
| Fil | Innehåll |
|---|---|
| `data/panel.csv`, `data/panel.xlsx` | En rad per bolag och räkenskapsår. Excel har även fliken `metadata` (exakta fält och parametrar) och `saknas` |
| `data/market_monthly_stocks.csv` | Månadsvis kurs, börsvärde, antal aktier och totalavkastning per bolag (för beta) |
| `data/index_monthly.csv` | OMXSBGI, OMXSGI och OMXS30GI månadsvis, nivå och avkastning |
| `data/se10y_monthly.csv` | Svensk 10-årsränta månadsvis. Årsskiftet = decemberraden |
| `data/ibes_revenue_consensus.csv` | Konsensus för omsättning FY1–FY3 per 31 dec 2009–2020 |
| `data/raw/` | Råsvar, för spårbarhet |

Kolumner med prefixet `calc_` är egna beräkningar (rörelsekapital, effektiv skatt, tillväxt, marginal). `price_dec`, `market_cap_dec` och `tsr_calendar_year` avser **kalenderåret**, även för bolag med brutet räkenskapsår.

---

## Steg 4. Kvalitetskontroll

```bash
python 04_quality_check.py
```
Ger `logs/qc_flags.csv` med en rad per flagga, plus en sammanfattning. Flaggorna är: saknade år, tillväxt över ±100 %, omsättning ≤ 0, valutabyte, annan redovisningsvaluta än SEK, IFRS 16-hopp i nettoskuld 2019, orimlig skattesats, stora förändringar i antal aktier, och om kurs × antal aktier inte stämmer med börsvärdet.

En flagga betyder **"titta på detta"**, inte "fel". Kontrollera varje flagga mot årsredovisningen och skriv ner beslutet: behåll, korrigera eller exkludera. Den tabellen är bra att ha som bilaga.

**IFRS 16.** Från 2019 tas leasingskulder upp i balansräkningen, så nettoskulden hoppar upp utan att något ekonomiskt har ändrats. Välj ett av två sätt och var konsekventa: (a) räkna nettoskuld **exklusive** leasingskulder alla år, eller (b) inkludera dem från 2019 och justera EBIT/FCF på motsvarande sätt. Kontrollera i DIB om `TR.NetDebt` inkluderar leasing.

---

## Verifierat mot LSEG 2026-11-15 (Volvo B)

Fälten i `config.py` är nu testade. Detta upptäcktes och är inbyggt i skripten:

| Fynd | Vad skripten gör |
|---|---|
| `ReportingState=Orig` fungerar och ger ibland andra värden än omräknat (Volvo 2012: 303 647 orig mot 299 814 omräknat) | Originalsiffror används, ingen look-ahead |
| `TR.NetDebt` = skuld − kassa **+ minoritetsintressen** | `calc_net_debt` = skuld − kassa. Minoritet ligger separat i `minority_interest`, så den inte dubbelräknas |
| `TR.MinorityInterest` är minoritetens andel av **resultatet** (negativt tal) | Balansposten `TR.MinorityInterestNonRedeemable` används |
| `TR.DepreciationAmort` finns bara från 2019 | `calc_dep_amort` = `TR.DepreciationDepletion` + `TR.Amortization` (amortering finns från ca 2009 och räknas som 0 före) |
| `TR.FreeCashFlow` avviker kraftigt från CFO + capex (Volvo 2025: −7 036 mot 19 466) | `calc_fcf` = CFO + capex. LSEG:s värde sparas som `fcf_lseg` för jämförelse |
| `TR.SharesOutstanding` gäller bara RIC:ens aktieslag (Volvo B = 69 % av aktierna) | Använd `market_cap_dec` (hela bolaget). `calc_implied_shares_dec` = börsvärde / kurs |
| Leasingskulder (`TR.CapitalLeaseObligations`) hoppar 2019 (Volvo 761 → 5 334) | `calc_net_debt_ex_leases` ger nettoskuld utan leasing alla år |
| `TR.TotalReturn` är i procent | Divideras med 100 |
| OMXSGI finns i LSEG först från 2008 | OMXSBGI (från 2003) hämtas också, plus OMXS30GI |
| `TR.PriceClose` är justerad för splittar och utdelade bolag | Använd börsvärdet för värdering, inte kurs × gamla aktieantal |

**Bolag med finansverksamhet** (Volvo, och t.ex. banker eller investmentbolag om de finns i urvalet): LSEG:s skulder inkluderar finansbolagets upplåning för kundfinansiering. För Volvo bör ni överväga att använda industriverksamhetens nettoskuld från årsredovisningen, eller exkludera bolag med stora finansverksamheter. Skriv ner valet.

## Metodologiska fallgropar att nämna i uppsatsen

1. **Informationstidpunkt.** Den 31 december år *t* har bolaget ännu inte rapporterat helåret *t*. Bokslutskommunikén kommer i jan–feb. En reverse DCF per årsskiftet *t* bör därför utgå från räkenskapsår *t−1* (eller rullande 12 månader till och med Q3) som bas.
2. **Survivorship bias.** Kravet att bolagen varit noterade oavbrutet 2004–2025 tar bort bolag som köpts upp, gått i konkurs eller avnoterats. Nämn det som avgränsning.
3. **A- och B-aktier.** Använd börsvärdet för hela bolaget, inte bara den aktie RIC-koden avser.
4. **Valuta.** Bolag som redovisar i EUR eller USD räknas om till SEK av LSEG. Skriv vilken kurs som används (fråga LSEG eller se DIB).

---

## Förslag till text för metodavsnittet

> Data hämtades från LSEG Workspace via LSEG Data Library for Python (version X.Y, desktop session) den [datum]. Bokslutsdata avser standardiserade årsvärden per räkenskapsår 2004–2025 i miljoner SEK, i den version som ursprungligen rapporterades. Fälten verifierades mot LSEG:s Data Item Browser och stämdes av mot Volvos årsredovisning (bilaga X). Marknadsdata (stängningskurs, börsvärde, antal aktier och totalavkastning inklusive utdelningar) hämtades månadsvis. Värden vid årsskiftet avser sista handelsdagen i december. Marknadsavkastningen mäts med OMX Stockholm Benchmark Gross Index (OMXSBGI), eftersom OMXSGI finns i LSEG först från 2008, med OMXSGI som robusthetstest, och den riskfria räntan med den svenska tioåriga statsobligationens avkastning (SE10YT=RR, fältet B_YLD_1) vid årsskiftet. Analytikerkonsensus för omsättning ett till tre år framåt hämtades från I/B/E/S per 31 december 2009–2020. Saknade värden och avvikande observationer identifierades med automatiska kontroller (bilaga Y) och bedömdes manuellt mot bolagens årsredovisningar.

Fyll i lseg-data-versionen (finns i fliken `metadata` i `panel.xlsx`) och datum.

---

# Del 2. Reverse DCF-modellen

## Projektstruktur
| Fil | Steg |
|---|---|
| `00_verify_rics.py` | Kontrollerar att RIC-koderna i `bolag.csv` är rätt bolag med data sedan 2004 |
| `01`–`04` | Datainsamling och kvalitetskontroll (del 1) |
| `model_config.py` | **Alla modellantaganden.** Ändra här för känslighetsanalys |
| `rdcf/inputs.py` | Basår, normaliserad marginal, sales-to-capital, skatt, nettoskuld, ränta |
| `rdcf/wacc.py` | Beta (60 månader mot OMXSBGI, Blume-justerad) och WACC |
| `rdcf/model.py` | Värderingsmodellerna och lösaren |
| `rdcf/realized.py` | Faktisk omsättnings-CAGR |
| `05_reverse_dcf.py` | Kör allt för alla bolag och år, sparar i `results/` |
| `tests/test_model.py` | Visar att lösaren hittar tillbaka till en känd tillväxttakt |

Senare steg (periodanalys, statistiska test, grafer) läggs som `06_...`, `07_...` och läser `results/implied_growth_long.csv`.

## Modellen (huvudmodell, `MODEL = "revenue"`)
Bygger på Rappaport & Mauboussin (2001), *Expectations Investing*, och Damodaran (2012), *Investment Valuation*. Omsättningen är den variabel som löses ut. Därför kan den implicita tillväxten jämföras direkt med faktisk omsättningstillväxt.

För år k = 1..N efter basåret:

- R_k = R_0 · (1 + g)^k
- NOPAT_k = R_k · m · (1 − t)
- Investering_k = max(0, R_k − R_{k−1}) / S2C
- FCFF_k = NOPAT_k − Investering_k
- EV(g) = Σ FCFF_k / (1 + WACC)^(k − τ) + TV / (1 + WACC)^(N − τ)
- TV = NOPAT_{N+1} · (1 − g_T / ROIC_T) / (WACC − g_T)

Implicit tillväxt = det g som löser **EV(g) = börsvärde + nettoskuld + minoritet**, per 31 december.

| Symbol | Standardval | Motivering |
|---|---|---|
| R_0 | omsättning senaste kända räkenskapsår | Räkenskapsår räknas som kända först 3 månader efter bokslut (ingen look-ahead) |
| m | EBIT / omsättning, summa senaste 3 år | Normaliserar konjunktur |
| t | svensk bolagsskatt för året | Den effektiva skatten är för volatil (se QC) |
| S2C | Δomsättning / (capex − avskrivningar + ΔNWC), 3–5 år, begränsad till 0,5–10 | Damodarans sales-to-capital. Årets median om historiken inte räcker |
| N | 10 år | Prognosperiod (competitive advantage period) |
| g_T, ROIC_T | 2 %, ROIC_T = WACC | Tillväxt efter år N skapar inget värde. Försiktigt och vanligt antagande |
| τ | år mellan basårets slut och värderingsdagen | Konsekvent med att nettoskulden tas från basårets balansräkning |
| WACC | CAPM: rf + β·MRP, rf = 10-årsränta i december, MRP = 6 %, kd = rf + 1,5 % | Marknadsvärdesvikter |

**Lösaren** söker g mellan −50 % och +100 %. Den rapporterar status i stället för ett tal när ingen entydig lösning finns:
- `ok`: entydig lösning.
- `ev_above_model_max` / `ev_below_model_min`: marknadspriset ligger utanför vad modellen kan ge.
- `growth_destroys_value`: avkastningen på nya investeringar (m·(1−t)·S2C) är lägre än WACC. Då betyder högre pris lägre tillväxt, och raden bör tolkas för sig.

**Robusthetsmodell** (`MODEL = "fcf"`): normaliserat fritt kassaflöde (CFO + capex, snitt 3 år) växer med g i N år, sedan Gordon-tillväxt.

## Köra
```bash
.venv/bin/python tests/test_model.py                        # modelltest
.venv/bin/python 05_reverse_dcf.py                          # huvudkörning
.venv/bin/python 05_reverse_dcf.py --exclude-group B --tag utan_B
```
Känslighetsanalys: ändra ett värde i `model_config.py` och kör med `--tag`, t.ex. `--tag N5` efter `FORECAST_YEARS = 5`. Varje resultatfil har fliken `antaganden` med alla värden för just den körningen.

## Kända begränsningar att diskutera
- **Deprimerad basmarginal ger orimligt hög implicit tillväxt.** Ericsson 2020 (marginal 2017–2019 med förlustår) ger 86 %. Atlas Copco 2010 (efter krisåret 2009) ger 81 %. Testa `MARGIN_YEARS = 5` eller fler som känslighetsanalys, och redovisa medianer i stället för medelvärden.
- **Bolag med finansverksamhet** (Volvo) får hög nettoskuld och låg S2C, eftersom leasingtillgångar ingår i capex. Fyra av Volvos år saknar lösning.
- **Förvärvsdriven tillväxt** syns inte i capex. S2C hamnar då mot taket, och faktisk tillväxt inkluderar köpta intäkter.

## Tidpunkter (för metodavsnittet)
- **Börsvärde och 10-årsränta:** sista handelsdagen i december år t.
- **Bokslutsdata:** senaste räkenskapsår som slutade minst 3 månader före 31 dec år t. För kalenderårsbolag är det år t−1. Nettoskulden tas från samma balansräkning, och kassaflödet för år t diskonteras därför cirka 0 år (τ ≈ 1).
- **Marknadsriskpremie:** PwC:s studie publicerad år t. Enkäten görs under våren år t, mars–maj, och är alltså känd vid värderingsdagen. PwC mäter premien mot den rådande 10-åriga statsräntan (PwC 2019, fotnot 2), och modellen gör likadant. Originalrapporter finns i `kallor/pwc/`.
- **Analytiker (I/B/E/S):** konsensus per 31 dec år t. FY1 är då det år som just slutat.

# Steg 6. Periodanalys
`06_period_analysis.py` ger antal, median, medelvärde (även trunkerat 5 %), andel optimistiska samt t-test och Wilcoxon per period och körning. Testen görs både på bolagsår och på bolagens genomsnitt, eftersom samma bolag förekommer flera år. Där ingår också jämförelsen med analytikerna, som inte bygger på något antagande om WACC.

# Steg 7. Robusthet (`07_robustness.py`)
Resultat i `results/robusthet.xlsx`. Tre kontroller:
1. **Beroende mellan observationer.** OLS på perioddummies med standardfel klustrade på bolag och år, t-test på de 12 årsmedianerna och Newey–West med 4 laggar på hela årsserien. p-värden redovisas bara för perioder med minst 3 år, så 2020 får inget.
2. **Samma horisont.** Den analytikerförankrade modellen använder analytikernas FY1–FY3 som år 1–3, och den implicita tillväxten gäller då år 4–10. Analytikernas FY1→FY3 jämförs med faktisk tillväxt över samma två år.
3. **Inflation.** Faktisk tillväxt räknas om så att den faktiska inflationen (KPI, `aSECPI`) byts mot Riksbankens mål på 2 %.

# Steg 8. Överlevnadsbias (`08_survivorship.py`)
Bolagen delas upp efter om de **redan var Large Cap**, med ett börsvärde för alla aktieslag på minst 1 mdr EUR den 31 dec 2008 respektive 2009, eller om de **växte in senare**. EUR/SEK hämtas från LSEG. Det är en approximation, eftersom Nasdaq gör sin översyn på ett genomsnittligt börsvärde. Stäm av listan i `results/overlevnadsbias.xlsx` (fliken `klassning_bolag`) mot Nasdaqs segmentsöversyner.

---
## Struktur från 2026-11-20 (version 2)
Människor öppnar bara Excel och PDF i de numrerade mapparna. Programmens arbetsfiler ligger i `teknik/`:
- `teknik/data/` rådata från LSEG (CSV). Läsbar version: `1_data/DATA.xlsx` (steg 16).
- `teknik/mellanresultat/` alla detaljresultat. Läsbar version: `3_resultat/RESULTAT_SAMMANFATTNING.xlsx` (steg 09) och `3_resultat/RESULTATRAPPORT.pdf` (steg 17).
- `teknik/text/` textkällorna till PDF:erna (LÄS_MIG_FÖRST, metod_underlag, begransningar). Redigera här och kör steg 17.
- Bolagslistan är `1_data/bolag.xlsx` och läses av programmen.

## Publicera webbrapporten
https://reverse-dcf-rapport.pages.dev ligger på Bardias privata Cloudflare-konto (öppen, noindex).
```
cp 5_uppsats/RESULTATRAPPORT.html teknik/publicera/index.html
cd teknik/publicera && npx wrangler pages deploy . --project-name reverse-dcf-rapport --branch main
```

---

## Låst specifikation (12 december 2026)

Specifikationen nedan är låst från och med **2026-12-12**. Inga antaganden, urvalsregler eller test ändras efter detta datum. Ändringar som ändå görs ska redovisas här med datum och skäl, och alla resultat körs om med `2_kod/kor_allt.py`.

**Urval**
- Huvudurval (point-in-time): alla bolag med primärnotering på Nasdaq Stockholm Large Cap vid varje 31 december 2009–2020 enligt Nasdaqs *The Nordic List* (2012: Nasdaqs meddelanden om segmentöversynerna). 70 bolag, 514 bolagsår. `1_data/pit_large_cap.xlsx`, `2_kod/03c_pit_urval.py`.
- Jämförelse: de 45 bolag som i dag är noterade på Large Cap och har varit noterade sedan 2004.
- Uteslutna: banker, försäkringsbolag, fastighetsbolag, investmentbolag (inklusive Hakon Invest), Intrum, bolag med säte eller primärnotering utomlands, SCA. Evolution och Bonava ingår. ICA Gruppen ingår från 2015, med historik från 2014.
- Grupp B: strukturhändelse minst 20 % av föregående års omsättning (händelsens omsättning, enskilt eller sammanlagt inom femårsfönstret). Mycket stora enskilda händelser (över 50 %): faktisk tillväxt till året före händelsen.
- Avnoterade bolag: faktisk tillväxt till sista hela räkenskapsåret före avnoteringen (LSEG:s ^-suffix), för alla bolag. Avkortad tillväxt kortare än 2 år faller bort.

**Modell** (`teknik/model_config.py`, ekvationer i `5_uppsats/ekvationer.pdf`)
- Omsättningsdriven reverse DCF, 10 prognosår, evig tillväxt 2 %, ROIC = WACC i terminalperioden.
- Marginal: snitt av tre senaste kända år. Sales-to-capital: fem år (minst tre), begränsad till 0,5–10, annars årets median. Från värderingen 2020 bara år före IFRS 16 (A2). Lager 0 för bolag utan lager (A3).
- Skatt: beslutad bolagsskatt per framtida år (A4).
- Nettoskuld: räntebärande skulder inklusive leasing minus kassa, plus utdelningar och återköp efter basåret (A1), plus minoritetsintressen.
- Börsvärde för alla aktieslag: andel onoterade aktier ur årsredovisningen, per år om aktiestrukturen ändrades.
- WACC: CAPM med tioårig statsränta, PwC:s riskpremie per år, beta 60 månader mot OMXSBGI med Blume-justering (0,3–2,5), skuld till ränta plus 1,5 procentenheter efter skatt.
- Information känd tre månader efter räkenskapsårets slut. Modellens historik från 2004.

**Data**
- LSEG (hämtat 11–12 december 2026, `ReportingState=Orig`, SEK). Luckor fylls bara ur årsredovisningar, pressmeddelanden och Riksbanken, med källa per datapunkt (`1_data/kallor_ifyllda.csv`, `teknik/pit_underlag/`). Oklart och ej hittat behandlas som bortfall.

**Test**
- Median och medel redovisas båda. Klustrade standardfel (bolag och år) med t(G − 1) = t(11). t-test på årsmedianer. Newey–West med 4 laggar (alternativ 2, 3, 5, 6) med t-fördelning. Gruppskillnader testas direkt med dummy.
- Robusthet: utan grupp B, räntegolv 2 %, fast riskpremie 6 %, prognoshorisont 5 år, evig tillväxt 1 och 3 %, historisk ROIC i terminalperioden, övre gränsen +100 %, utan avkortad tillväxt, utan kort historik, Scania och ICA med hela tillväxten, inflation ersatt med 2 %, analytikerförankrad modell.

**Verifiering före låsningen**
- Med alla ändringar avslagna återskapar koden exakt resultatet före slutgranskningen (median gap −3,17 %, 473 bolagsår).
- En oberoende granskare räknade om implicit tillväxt för alla 439 bolagsår med lösning (avvikelse högst 2,4e-11) och alla siffror i `5_uppsats/RESULTS_FOR_THESIS.md`.
