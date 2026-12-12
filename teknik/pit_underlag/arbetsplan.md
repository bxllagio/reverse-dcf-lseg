# Arbetsplan slutkörning (godkänd 2026-12-11)

Status: [ ] ej gjort, [x] klart, [~] pågår

## Data
- [ ] D1 PIT-bolag: ISIN -> LSEG-RIC (även ^-koder för avnoterade)
- [ ] D2 Noterings- och avnoteringsdatum från LSEG
- [ ] D3 Hämta all LSEG-data för union (gamla 45 + nya), START_YEAR 2003, + TR.CashDividendsPaid, TR.RepurchaseRetirementOfCommon
- [ ] D4 Large Cap 31 dec 2012 via årsredovisningar (fallback 1 mdr EUR bara 2012, markerat)
- [ ] D5 Luckfyllnad nya bolag (årsredovisning, pressmeddelande; källa per datapunkt; ej hittat = bortfall)
- [ ] D6 Onoterade aktieslag nya bolag (årsredovisning)
- [ ] D7 Grupp B-förslag för nya bolag -> VISA BARDIA FÖRE ANVÄNDNING

LSEG indexhistorik (.OMXSLCPI/.OMXSLCGI, TR.IndexConstituentRIC och TR.IndexJL*): tom, testat 2026-12-11.

## Beslut (Bardia)
- Decision 1-6 (2026-12-02): Cision/MFN ok som komplement; delposter får summeras om samma rapport och LSEG-definition (visa beräkning); oklart = saknat/bortfall; rättade andelar onoterade från ÅR; Nasdaq officiell lista = "redan Large Cap 2009", 1 mdr EUR = robusthet; positiva förvärv = 0 om inte ÅR visar förvärv.
- PIT: huvudanalys. Inget 2004-krav. Evolution, Bonava in; Intrum ut; Hakon ut, ICA från 2013. Dummy "försvinner inom 5 år" i PIT. "Blev Large Cap senare" direkt gruppskillnadstest i gamla urvalet. Jämförelse samma bolagsår i båda urvalen.
- Försvinner inom 5 år: faktisk tillväxt till sista tillgängliga år, flagga, med och utan.
- Bolagsår över övre gräns: robusthet där de får övre gränsen.
- Evig tillväxt: 1/2/3 % (nästan noll vid ROIC=WACC, förklara) + variant historisk ROIC i terminal.
- 5 års prognoshorisont robusthet. TV-andel av EV per år och median.
- RQ4: implicit och faktisk på historisk 5-års tillväxt, årsdummies (+ bolagsdummies), test b_impl - b_fakt, gap på historisk.
- NW: 4 laggar huvud, 2,3,5,6 alternativ. Medel och median båda. Portföljalfa 95 % KI vs MRP.
- Inflation: dokumentera konsistens.
- Ekvationsdokument med LSEG-fält.
- GitHub privat bxllagio, kallor_ifyllda.csv med; förbered publikt utan LSEG-data, nyckel, kallor_ifyllda.csv.
- Tidigare godkänt: A1-A4, B1-B5, C, D, punkterna 1-6, t(G-1), "Ej beräknat"-formulering.

## Kod
- [ ] K1 URVAL-växel (pit/gammalt) i config, resultat i mellanresultat/<urval>
- [ ] K2 A1-A4, C-rättelser, t(11)
- [ ] K3 Nya analyser (horisont 5, TV-andel, g_T, ROIC-hist, övre gräns, RQ4, NW-laggar, medel/median, gruppdummy, samma bolagsår, alfa-KI)
- [ ] K4 Rapport, Excel, texter, ekvationer
- [ ] K5 Före/efter-tabell, granskare, README-lås, GitHub, pages.dev
