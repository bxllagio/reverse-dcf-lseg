# Kända begränsningar

Listan är ordnad efter hur mycket varje punkt kan påverka slutsatserna. Alla siffror finns i `3_resultat/RESULTAT_SAMMANFATTNING.xlsx` och `5_uppsats/RESULTS_FOR_THESIS.md`.

## 1. Urval och överlevnadsbias
Huvudurvalet tar med alla bolag som var Large Cap vid varje årsskifte, även bolag som senare avnoterats eller köpts upp. Det minskar överlevnadsbiasen men tar inte bort den helt: Large Cap är i sig bolag som redan har vuxit, och resultaten gäller storbolag. Bland dagens 45 storbolag är gapet större än i huvudurvalet. Där är bolag som växte in i Large Cap efter 2009 tydligt mer underskattade än de som redan var stora, vilket visar hur mycket ett urval av överlevare kan påverka resultatet.

## 2. Resultatet beror på antagandena
Implicit tillväxt kan bara räknas fram med ett antaget avkastningskrav och en antagen prognoshorisont. Det går inte att skilja "marknaden förväntade sig låg tillväxt" från "marknaden krävde högre avkastning än modellen antar" (ett gemensamt hypotesproblem). Med räntegolv på 2 % eller fem prognosår i stället för tio försvinner gapet. Med bolagets historiska avkastning på ny kapital i terminalperioden blir det större. Den eviga tillväxten påverkar däremot nästan inte resultatet när avkastningen på ny kapital antas vara lika med avkastningskravet. Terminalvärdet står i median för omkring 63 % av företagsvärdet.

## 3. Få år ger svag statistik
Perioden efter finanskrisen omfattar tre år och covid ett år. Skillnader mellan perioderna kan beskrivas men inte säkerställas. Newey–West bygger på tolv årsmedianer och är därför osäkert. Valet av antal laggar redovisas med alternativ.

## 4. Bortfall
Bolagsår utan entydig lösning är inte slumpmässiga. Där börsvärdet är högre än modellen kan förklara har bolagen låg marginal och låg avkastning på ny kapital. När de faller bort tas de mest optimistiska förväntningarna bort, vilket drar gapet mot pessimism. Robusthetsvarianten där de får modellens övre gräns visar hur mycket. Bolagsår där utdelning, återköp eller aktieantal är oklart i årsredovisningen faller också bort, enligt regeln att inte gissa.

## 5. Kort historik och amorteringar
Bolag som noterades under perioden saknar ofta historik före noteringen. Deras kapitalbehov (sales-to-capital) ersätts då med årets median, och resultatet redovisas också utan dessa bolagsår. Prospekt är granskade av Finansinspektionen och skulle kunna fylla luckorna, men har inte använts. Amorteringar av immateriella tillgångar saknas i LSEG för de flesta bolagsår och räknas som 0, i ungefär lika hög grad i båda urvalen (82 % och 87 % av raderna).

## 6. Förvärv och strukturhändelser
Förvärv ingår inte i bolagens investeringar men i deras faktiska tillväxt. För förvärvsdrivna bolag jämförs därför marknadens förväntan med en faktisk tillväxt som innehåller köpta intäkter. Bolag med strukturhändelser på minst 20 % av omsättningen (grupp B) tas bort i en robusthetskörning. Vid händelser över 50 % mäts faktisk tillväxt bara fram till året före händelsen.

## 7. Avknoppningar mellan bokslut och värderingsdag
När ett bolag delar ut en verksamhet mellan basårets bokslut och värderingsdagen gäller börsvärdet bolaget efter avknoppningen, medan omsättning, marginal och nettoskuld kommer från bokslutet före. Det gäller till exempel Atlas Copco 2018 (Epiroc), Getinge 2017 (Arjo), NCC 2016 (Bonava), MTG 2019 (NENT) och Electrolux 2020 (Electrolux Professional). Den implicita tillväxten blir då för låg. Den faktiska tillväxten påverkas åt samma håll, så gapet påverkas mindre. Bolagen ingår till största delen i grupp B, som tas bort i en robusthetskörning.

## 8. Inflation
Den faktiska tillväxten mäts i löpande priser. För värderingsåren 2016–2020 innehåller den inflationen 2022–2023, som ingen väntade sig. Med inflationen ersatt av målet på 2 % ändras gapet något. Real tillväxt blandas aldrig med en nominell diskonteringsränta.

## 9. Antaganden i modellen
- Samma modell för alla branscher. Bolag med finansverksamhet (Volvo) och byggbolag passar sämre.
- Normaliserad marginal över tre år kan ge mycket hög implicit tillväxt efter svaga år. Därför redovisas medianer.
- Bransch är dagens indelning, inte den som gällde då.
- Hexagon och Betsson redovisar i euro. Deras tillväxt innehåller valutaeffekter.
- Modellens första år är till stor del känt vid årsskiftet, eftersom niomånadersrapporten redan finns.
- Portföljsortering B jämför tioårig implicit tillväxt med analytikernas tvååriga prognos.

## 10. De ekonometriska tilläggen
- Räntan ingår i avkastningskravet, så dess koefficient i regressionen är delvis mekanisk.
- Persistensen i gapet är delvis mekanisk, eftersom femårsperioderna överlappar.
- Portföljtestet som sorterar på gapet använder framtida information och är bara beskrivande. Portföljernas alfa testas med normalfördelning, inte t-fördelning.
- A1 underskattar utbetalningarna något för bolag med brutet räkenskapsår som betalar utdelning tidigt i året (Addtech, Elekta).
- Tre- och tioårstillväxten avkortas inte vid avnotering eller mycket stora händelser och används bara beskrivande.

## 11. Datakällor
- Riskpremierna för 2009–2019 kommer från ett diagram i PwC:s rapport från 2019. Värdet för 2020 kommer från en studie gjord under covid (mars–maj 2020).
- Large Cap 2012 bygger på Nasdaqs meddelanden om segmentöversynerna, eftersom ingen lista finns bevarad.
- Andelen onoterade aktier bygger på ett år per bolag, utom för bolag där aktiestrukturen ändrades (då per år). Är aktieantalet oklart ett år faller bolagsåret bort (Saab 2018, Fingerprint Cards 2016).
- Bolag som fortsätter rapportera efter avnoteringen (Scania, ICA Gruppen) mäts bara till avnoteringen. Robusthetstabellen visar resultatet med hela tillväxten.
- Volvos nettoskuld innehåller finansbolagets upplåning för kundfinansiering.
