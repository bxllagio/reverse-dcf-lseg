# Underlag till metodkapitlet

Texten beskriver varje steg så som det faktiskt är genomfört i koden. Programmet för varje steg står inom parentes. Alla antaganden finns med värde, motivering och källa i fliken "Antaganden" i `3_resultat/RESULTAT_SAMMANFATTNING.xlsx`.

## 1. Datakällor
- **LSEG Workspace** via LSEG Data Library for Python (version 2.1.1, desktop session). Data hämtades i november 2026 och kompletterades 11–12 december 2026 med de nya bolagen, 2003 samt utdelningar och återköp (`2_kod/03_fetch_all.py`). LSEG-värdena för de 45 gamla bolagen var oförändrade mellan hämtningarna.
  - Standardiserade årsbokslut per räkenskapsår 2003–2025 i miljoner kronor (modellens historik börjar 2004, 2003 används bara för historisk tillväxt), i den version som ursprungligen rapporterades (`ReportingState=Orig`). Det undviker att senare omräkningar används som om marknaden hade känt till dem.
  - Månadsvis börskurs, börsvärde, antal aktier och totalavkastning inklusive utdelningar.
  - Utbetald utdelning (`TR.CashDividendsPaid`) och återköp av egna aktier (`TR.RepurchaseRetirementOfCommon`).
  - Avnoterade bolag hämtas med LSEG:s koder med ^-suffix (till exempel `SCVb.ST^F14` för Scania).
  - Index: OMX Stockholm Benchmark Gross Index (OMXSBGI). OMXSGI finns i LSEG först från 2008 och räcker därför inte för betaberäkning från 2004.
  - Svensk tioårig statsobligationsränta (SE10YT=RR) och svensk KPI (aSECPI).
  - Analytikerkonsensus för omsättning ett till tre år framåt (I/B/E/S) per 31 december 2009–2020.
  - Växelkurs EUR/SEK per 31 december 2008 och 2009, för klassningen av Large Cap.
- **PwC, Riskpremien på den svenska aktiemarknaden**: marknadsriskpremie per år. Förstahandskällor finns i `4_kallor/pwc/`.
- **Nasdaq**: *The Nordic List* och meddelanden om segmentöversyner (`4_kallor/nasdaq/`).
- **Bolagens årsredovisningar och pressmeddelanden** (även Cision/MFN-kopior): luckor i LSEG-datan, aktieslag och strukturhändelser. Bara luckor fylls, ett LSEG-värde ändras aldrig. Varje värde har dokument, år, länk, sida och citat (`1_data/kallor_ifyllda.csv` och `teknik/pit_underlag/`). Ej hittat lämnas tomt. Oklart behandlas som bortfall. Delposter ur samma rapport får summeras när summan motsvarar LSEG:s definition, med beräkningen utskriven. Positiva belopp på raderna för förvärv och återköp (nettoinflöden) räknas som noll. Lundin Energys omsättning 2021 saknas i LSEG och är hämtad ur årsredovisningen i USD och omräknad med Riksbankens årsgenomsnitt för USD/SEK 2021 (inte LSEG:s egen omräkning), med beräkningen utskriven. Lundins värderingar 2018–2020 avkortas vid händelsen 2022 och blir urvalets mest negativa gap (oljepriset 2021 och Johan Sverdrup). De är inflytelserika observationer, och resultatet utan mycket stora händelser redovisas därför separat.
- Varje LSEG-fält kontrollerades mot Volvos årsredovisning och LSEG:s fältbeskrivningar (Data Item Browser) innan den slutliga hämtningen (`2_kod/02_verify_fields.py`).

## 2. Urval

### Point-in-time-urvalet (huvudanalys)
- För varje 31 december 2009–2020 ingår alla bolag med primärnotering på Nasdaq Stockholm Large Cap den dagen, även bolag som senare avnoterats, köpts upp eller flyttats ned. Ett bolag ingår bara de år det var Large Cap. Kravet "noterad sedan 2004" gäller inte här, eftersom det i sig är en överlevnadsregel.
- **Källa till vem som var Large Cap:** Nasdaqs officiella förteckning *The Nordic List*, arkiverad på web.archive.org (`4_kallor/nasdaq/`). För varje år används den senaste listan före 31 december. Segmentbyten gäller från januari, så listan visar segmentet vid årsskiftet. För 2012 finns ingen lista bevarad. Där används Nasdaqs egna meddelanden om segmentöversynerna i januari 2012 och januari 2013 (`teknik/pit_underlag/large_cap_2012_kallor.csv`). LSEG:s historiska sammansättning av indexet OMX Stockholm Large Cap gick inte att få fram.
- Bolag som avnoterades mellan listans datum och 31 december räknas inte (Axis 2018). Bolag som noterades direkt på Large Cap efter listans datum räknas (Dometic 2015, Arjo 2017), med källa i årsredovisning eller Nasdaqs pressmeddelande.
- **Samma uteslutningar som i det gamla urvalet:** banker, försäkringsbolag, fastighetsbolag, investmentbolag, bolag med säte eller primärnotering utomlands, samt SCA. Gränsfall: Evolution och Bonava ingår (svenska bolag, Bonava är bostadsutvecklare som JM), Intrum utesluts (köper fordringsportföljer), Hakon Invest utesluts (investmentbolag). ICA Gruppen ingår från 2015, eftersom ICA AB konsoliderades först från mars 2013 och basåren 2012 och 2013 därför inte är jämförbara. Av samma skäl börjar ICA:s historik (marginal och sales-to-capital) 2014, det första hela året med ICA AB konsoliderat: bara hela, jämförbara år räknas. Hakon Invests år och det delvis konsoliderade 2013 används alltså inte.
- **Bolag som avnoteras inom fem år** (uppköp, fusion eller avnotering): faktisk tillväxt räknas till det sista hela räkenskapsåret före avnoteringen, och bolagsåret flaggas. Avnoteringsdatumet kommer från LSEG-kodens ^-suffix. Regeln gäller alla bolag, även de som fortsätter att rapportera efter avnoteringen (Scania, ICA Gruppen, Swedish Match). **Motivering:** efter avnoteringen finns inget marknadspris att jämföra med, och datakvaliteten efter avnoteringen är inte säker (Swedish Match har till exempel 18 MSEK i omsättning i LSEG för 2023, efter uppköpet). Resultaten redovisas med och utan dessa bolagsår, och som robusthet med hela tillväxten för Scania och ICA Gruppen.
- **Mycket stora händelser (över 50 % av omsättningen):** se avsnittet nedan. Faktisk tillväxt mäts till året före händelsen och bolagsåret flaggas.

### Det gamla urvalet (jämförelse)
- 45 bolag som i dag är noterade på Nasdaq Stockholm Large Cap och som har varit noterade sedan senast 2004, med samma uteslutningar. Det behålls som jämförelse, så att det syns vad urvalet i sig gör med resultatet.

### Grupp B (robusthet)
- **Tröskel:** en strukturhändelse (avknoppning, fusion, förvärv eller avyttring) vars omsättning är minst 20 % av bolagets omsättning året före. Tröskeln räknas på **händelsens omsättning**, för en enskild händelse eller sammanlagt för flera händelser inom samma femårsfönster. **Motivering:** en så stor förändring gör att omsättningen före och efter inte längre mäter samma verksamhet, och då blir faktisk tillväxt missvisande.
- **Mätsätt, exemplet NCC:** Bonava-segmentets omsättning 2015 var 20,9 % av NCC:s omsättning. NCC:s egen omsättning krympte bara 15,0 %, eftersom NCC:s bygguppdrag åt Bonava blev extern försäljning. Regeln avser händelsens omsättning, alltså 20,9 %, och NCC ingår i B.
- Electrolux (Electrolux Professional 2020, 7,8 %) klarar inte tröskeln och ingår i A. NetEnt räknas inte till B, eftersom storleken på köpet av Red Tiger (2019) inte hittades i en godkänd källa.
- Storleken är hämtad ur bolagens årsredovisningar och pressmeddelanden, med källa per händelse (`teknik/pit_underlag/grupp_b_forslag.csv` för de nya bolagen och `grupp_b_gamla_kontroll.csv` för det gamla urvalet).
- Grupp B ingår i huvudanalysen och tas bort i en robusthetskörning.

### Mycket stora händelser (över 50 %)
- Gäller bara **enskilda** händelser, inte summor inom fönstret (därför avkortas inte Tele2). Händelserna är Billerud 2012 (Korsnäs), SSAB 2014 (Rautaruukki), Sweco 2015 (Grontmij), Sobi 2010 (fusionen), MTG 2019 (NENT) och Lundin Energy 2022 (Aker BP).
- Omsättningen före och efter är inte samma bolag. Faktisk tillväxt mäts därför till året före händelsen, och bolagsåret flaggas.
- **Minsta längd:** en avkortad faktisk tillväxt (vid mycket stor händelse eller när bolaget försvinner) måste omfatta minst två räkenskapsår efter basåret. Kortare tillväxt är för kort för att vara meningsfull. Bolagsåret faller då bort ur huvudanalysen och flaggas. Resultaten redovisas med och utan de avkortade bolagsåren, och med de korta ettårsvärdena som robusthet.

- RIC-koderna kontrollerades mot LSEG: rätt bolag, rätt börs (`2_kod/00_verify_rics.py`). Avnoterade bolag har LSEG-koder med ^-suffix, framtagna via ISIN ur Nasdaqs listor.

## 3. Modellen
Bygger på Rappaport & Mauboussin (2001) och Damodaran (2012) (`teknik/rdcf/model.py`). Alla ekvationer med LSEG-fält finns i `5_uppsats/ekvationer.pdf`.
- Omsättningen antas växa med en konstant takt g i tio år. Rörelsemarginalen är bolagets genomsnitt för de tre senaste kända åren. Har bolaget kortare historik används de år som finns (till exempel ICA Gruppen 2015 och 2016, eftersom ICA:s historik börjar 2014).
- **Skatten** är den svenska bolagsskattesats som var beslutad vid värderingsdagen för varje framtida år (A4). Värderingen 31 december 2012 använder alltså 22 % från 2013, och värderingen 2018 använder 21,4 % för 2019–2020 och 20,6 % därefter.
- Bolaget investerar för att växa. Hur mycket som krävs styrs av hur mycket omsättningen historiskt ökat per investerad krona (sales-to-capital, fem år). Saknas historik används årets median i urvalet. Från värderingen 2020 används bara räkenskapsår före IFRS 16, eftersom leasingavskrivningar annars ser ut som investeringar som inte syns i capex (A2). Bolag som aldrig redovisar lager får lager 0 (A3).
- Efter tio år växer bolaget med 2 % per år, och den tillväxten antas inte skapa något värde (avkastningen på nya investeringar är lika med avkastningskravet). Då blir terminalvärdet NOPAT år 11 delat med WACC, och den eviga tillväxten påverkar nästan inte resultatet.
- Den implicita tillväxten är det g som gör att modellens företagsvärde blir lika med marknadens: börsvärde plus nettoskuld plus minoritetsintressen.
- **Nettoskulden** kommer från senaste kända bokslut. Utdelningar och återköp som betalats ut efter bokslutet och före värderingsdagen har lämnat bolaget och läggs därför till nettoskulden (A1). Beloppet är nästa räkenskapsårs utbetalningar gånger den andel av året som passerat, högst ett helt år. För bolag med brutet räkenskapsår som betalar utdelning tidigt i räkenskapsåret (Addtech, Elekta) underskattas beloppet något. Utdelningarna är omkring 2 % av företagsvärdet, så effekten är liten. Saknas utdelningen i både LSEG och årsredovisningen faller bolagsåret bort. En saknad återköpsrad i LSEG betyder inga återköp.
- **Börsvärdet omfattar alla aktieslag.** LSEG:s börsvärde räknar bara noterade aktieslag. Andelen onoterade aktier (onoterade registrerade aktier delat med alla registrerade aktier) tas ur årsredovisningen, för ett år per bolag (2014, eller första året efter noteringen). **Regel:** om aktiestrukturen ändras under perioden (konvertering, inlösen eller avnotering av ett aktieslag) används andelen för varje år.
- Lösaren söker g mellan −50 % och +100 % per år. När ingen entydig lösning finns redovisas skälet i stället för ett tal. Modellen testades genom att lösaren fick hitta tillbaka till kända tillväxttakter (`teknik/tests/test_model.py`).

## 4. Avkastningskrav
- Avkastningskravet är en vägd kapitalkostnad (WACC) med vikter efter marknadsvärde.
- Kostnaden för eget kapital beräknas med CAPM: riskfri ränta plus beta gånger marknadsriskpremien.
- **Riskfri ränta:** den tioåriga statsräntan i december varje år.
- **Marknadsriskpremie:** PwC:s studie publicerad samma år, 4,5–7,7 %. PwC mäter premien mot den rådande tioåriga statsräntan (PwC 2019, fotnot 2), så premien läggs på den faktiska räntan.
- **Beta:** 60 månaders avkastning mot OMXSBGI, justerat mot 1 enligt Blume (1975). Med färre än 36 månader (nynoterade bolag) används årets median i urvalet.
- **Lånekostnad:** riskfri ränta plus 1,5 procentenheter, efter skatt.

## 5. Tidpunkter
- Börsvärde och ränta mäts sista handelsdagen i december år t.
- Bokslutet är det senaste räkenskapsår som slutade minst tre månader före värderingsdagen. För bolag med kalenderår är det år t−1. Nettoskulden tas från samma balansräkning, justerad för utdelningar och återköp därefter. Diskonteringen tar hänsyn till den faktiska tiden mellan bokslut och värderingsdag (brutna räkenskapsår).
- PwC:s enkät görs på våren år t och var alltså känd vid värderingen.
- Analytikerprognoserna avser 31 december år t. FY1 är basåret plus ett, även för brutna räkenskapsår.

## 6. Jämförelse med faktisk tillväxt
- **Faktisk tillväxt:** genomsnittlig årlig omsättningstillväxt från basåret och fem år framåt. Tre och tio år redovisas också, men bara femårstillväxten avkortas vid avnotering och mycket stora händelser (se avsnitt 2). Tre- och tioårstillväxten används bara beskrivande.
- **Gap:** implicit tillväxt minus faktisk tillväxt. Negativt gap betyder att marknaden var pessimistisk.
- **Inflation:** implicit tillväxt kommer ur en nominell WACC och är nominell. I den inflationsjusterade varianten ersätts den faktiska inflationen med 2 %, så att även den faktiska tillväxten är nominell med förväntad inflation. Real tillväxt blandas aldrig med en nominell diskonteringsränta.

## 7. Statistiska tester
- **Median och medelvärde redovisas båda.** Medianen beskriver det typiska bolaget och är huvudmåttet i texten. Testerna och regressionerna gäller medelvärden. Bredvid varje p-värde står vilket medelvärde som testas.
- Bolagsåren är inte oberoende. Samma bolag förekommer flera år, alla bolag samma år delar ränta och konjunktur, och femårsperioderna överlappar. Därför används tre test (`2_kod/07_robustness.py`):
    1. Regression av gapet på perioddummies med standardfel klustrade på både bolag och år. Med bara 12 år räknas p-värdet med t-fördelning med G − 1 = 11 frihetsgrader, där G är det minsta antalet kluster (Cameron & Miller 2015). Testar medelvärdet av alla bolagsår.
    2. t-test på årsmedianer, där varje år räknas som en observation. Det är det strängaste testet. Testar medelvärdet av årsmedianerna.
    3. Newey–West på de tolv årsmedianerna, för hela perioden, med t-fördelning. **Huvudval 4 laggar**, eftersom de överlappande femårsfönstren ger beroende i minst fyra år. 2, 3, 5 och 6 laggar redovisas som alternativ. Med tolv observationer är testet osäkert, och det skrivs som en begränsning.
- För 2020, som bara är ett år, redovisas inget p-värde.
- **Skillnader mellan grupper** testas direkt med en dummy och klustrade standardfel (bolag och år, t(G − 1)), separat från testen av varje grupp mot noll.

## 8. Robusthets- och känslighetsanalyser
- Fast marknadsriskpremie på 6 % alla år, och räntegolv på 2 % för den riskfria räntan.
- Utan grupp B.
- Prognoshorisont 5 år i stället för 10.
- Evig tillväxt 1, 2 och 3 % med ROIC = WACC, och samma tre med bolagets historiska avkastning på ny kapital (marginal efter skatt gånger sales-to-capital) som ROIC i terminalperioden. Terminalvärdets andel av företagsvärdet redovisas per år och i median.
- Bolagsår där börsvärdet är högre än modellen kan förklara får modellens övre gräns (+100 % per år) som implicit tillväxt.
- Med och utan bolagsår med avkortad faktisk tillväxt, och utan bolagsår med för kort historik (sales-to-capital = årets median).
- Inflationsjusterad faktisk tillväxt: den faktiska inflationen ersätts med Riksbankens mål på 2 %.
- Analytikerförankrad modell: analytikernas prognos används för år 1–3, så att den implicita tillväxten gäller år 4–10. Analytikernas egen prognos jämförs med faktisk tillväxt över samma två år.
- Jämförelse mellan urvalen, även för bolagsår som finns i båda (`2_kod/19_jamforelse.py`).
- I det gamla urvalet: bolag som redan var Large Cap 31 december 2009 enligt Nasdaqs lista (huvudmått) jämförs med bolag som växte in senare. Robusthet: börsvärde minst 1 miljard euro 31 december 2009 och 2008 (`2_kod/08_survivorship.py`).

## 9. Regression med dummyvariabler (`2_kod/11_regression.py`)
- Gapet skattas med OLS på perioddummies (krisen 2009–2011, covid 2020) och en gruppdummy: i point-in-time "försvinner inom fem år", i det gamla urvalet "växte in i Large Cap senare". Referensen är lågräntetiden.
- Tre modeller stegvis: (1) bara perioder, (2) plus gruppdummyn, (3) plus kontrollvariabler.
- Kontrollvariablerna är riskfri ränta, logaritmen av börsvärdet, bransch (GICS-sektor från LSEG, med industri som referens och telekom och dagligvaror sammanslagna) och förvärvsintensitet: summan av utbetalningar för förvärv de tre senaste kända åren delat med omsättningen samma år (LSEG `TR.AcquisitionOfBusiness`, kompletterat ur årsredovisningar). Ett år utan förvärvsrad räknas som noll.
- Standardfel redovisas på tre sätt: vanliga OLS, robusta mot heteroskedasticitet (HC1) och klustrade på bolag och år med t(G − 1).
- Den riskfria räntan ingår själv i avkastningskravet. Covid är ett enda år, så dess klustrade standardfel kan inte tolkas.

## 10. Residualanalys (`2_kod/12_residualanalys.py`)
- På modell (3): Breusch–Pagan-test för heteroskedasticitet, Durbin–Watson och korrelation mellan ett bolags residual och samma bolags residual året innan, samt ett Wald–Wolfowitz runs-test på residualernas tecken inom bolag, summerat över bolag.
- Residualerna är autokorrelerade inom bolag, delvis för att femårsperioderna för faktisk tillväxt överlappar. Det motiverar klustrade standardfel.

## 11. Portföljtest (`2_kod/13_portfoljer.py`)
- Varje 31 december delas bolagen i tre lika stora grupper. De hålls likaviktade januari–december året efter, med månadsavkastning inklusive utdelningar.
- CAPM-regression i tidsserie: portföljens avkastning utöver riskfri ränta mot marknadens (OMXSBGI). Den riskfria räntan är svensk 3-månaders statsskuldväxel (LSEG `SE3MT=RR`) omräknad till månadsränta. Alfa testas med Newey–West-standardfel (4 laggar) och normalfördelning, eftersom tidsserien har omkring 140 månader, och redovisas per år med 95 % konfidensintervall. Alfa jämförs med marknadens årliga riskpremie (PwC, medel 2009–2020).
- Två sorteringar. A: på gapet. Den bygger på framtida faktisk tillväxt och är därför bara beskrivande. B: på implicit tillväxt minus analytikernas prognos FY1→FY3, som var känd vid årsskiftet. B är det egentliga testet av om felprissättningen gick att utnyttja.

## 12. Persistens (`2_kod/14_persistens.py`)
- AR(1) i panel: gapet år t mot samma bolags gap år t−1, med standardfel klustrade på bolag och år. Inga bolagseffekter används, för att undvika Nickell-bias i en kort panel.
- Samma test görs på den implicita tillväxten, som saknar de överlappande femårsperioderna och därför visar den del som beror på marknaden.

## 13. Extrapolering, forskningsfråga 4 (`2_kod/18_tillagg.py`)
- Historisk tillväxt: genomsnittlig årlig omsättningstillväxt de fem åren fram till basåret (omsättning från 2003 hämtad för värderingen 2009).
- Implicit och faktisk tillväxt regresseras var för sig på historisk tillväxt med årsdummies, och med års- och bolagsdummies som robusthet. Standardfel klustrade på bolag och år, t(G − 1).
- Skillnaden b_implicit − b_faktisk testas genom att regressera gapet på samma variabler. Med samma bolagsår och förklaringsvariabler är gapets koefficient exakt skillnaden, och standardfelet tar hänsyn till kovariansen. Extrapolering innebär att skillnaden är positiv.

## 14. Bortfall
- Bolagsår utan lösning beskrivs efter lönsamhet, storlek, år och bransch (`2_kod/18_tillagg.py`). Där börsvärdet är högre än modellen kan förklara har bolagen låg marginal och låg avkastning på ny kapital. Att de faller bort tar bort optimistiska förväntningar och drar gapet mot pessimism. Robusthetsvarianten med övre gränsen visar hur mycket.

## Referenser att ta med
- Blume, M. E. (1975). Betas and their regression tendencies. *Journal of Finance*, 30(3), 785–795.
- Breusch, T. S. & Pagan, A. R. (1979). A simple test for heteroscedasticity and random coefficient variation. *Econometrica*, 47(5), 1287–1294.
- Cameron, A. C. & Miller, D. L. (2015). A practitioner's guide to cluster-robust inference. *Journal of Human Resources*, 50(2), 317–372.
- Damodaran, A. (2012). *Investment Valuation* (3:e uppl.). Wiley.
- Newey, W. K. & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708.
- Nickell, S. (1981). Biases in dynamic models with fixed effects. *Econometrica*, 49(6), 1417–1426.
- PwC (2019, 2020). *Riskpremien på den svenska aktiemarknaden*.
- Rappaport, A. & Mauboussin, M. J. (2001). *Expectations Investing*. Harvard Business School Press.
- Nasdaq. *The Nordic List* (2009–2020) och meddelanden om segmentöversyner (19 december 2011, 19 december 2012).
