# Modellens ekvationer

Ekvationerna är skrivna exakt som de är implementerade i koden. Filen och funktionen anges för varje del. Index: bolag *i*, värderingsår *t* (värdering 31 december år *t*), prognosår *k* = 1 … *N*. Alla belopp är i MSEK, i SEK enligt LSEG:s omräkning (`Curn=SEK`), som ursprungligen rapporterat (`ReportingState=Orig`).

## 1. Vilken information som används

Ett räkenskapsår är **känt** vid värderingsdagen om det slutade minst tre månader före 31 december år *t*. **Basåret** *b* är det senaste kända räkenskapsåret (`rdcf/inputs.py`, `known_history`).

*τ* = (31 dec *t* − basårets bokslutsdag) / 365,25 år. För bolag med kalenderår är *τ* ≈ 1.

## 2. Enterprise value från marknaden (`rdcf/inputs.py`, `firm_year_inputs`)

| Variabel | Ekvation | LSEG-fält |
|---|---|---|
| Börsvärde, noterade aktier | *MV*ₙₒₜ = börsvärde december år *t* | `TR.CompanyMarketCap` (månadsvärde, december) |
| Andel onoterade aktier | *u* = onoterade registrerade aktier / alla registrerade aktier, ur årsredovisningen (2014 eller första året efter noteringen). Ändrades aktiestrukturen under perioden: *u* för varje år, och ett år med oklart aktieantal faller bort. Saknas uppgiften helt: *u* = 1 − median(*MV*ₙₒₜ / *P* / *S*ₜₒₜ) | årsredovisning; annars `TR.PriceClose` (*P*), `TR.F.ComShrOutsTot` (*S*ₜₒₜ) |
| Eget kapital, alla aktieslag | *E* = *MV*ₙₒₜ / (1 − *u*) | |
| Nettoskuld vid basåret | *ND*_b = räntebärande skulder − kassa och kortfristiga placeringar (inklusive leasing) | `TR.TotalDebt`, `TR.CashAndSTInvestments` |
| Utbetalt till aktieägare efter basåret (A1) | *D* = (*Utd*_{b+1} + max(−*Åk*_{b+1}, 0)) × min(*m*/12, 1), där *m* = antal månader från basårets bokslut till 31 dec *t* | `TR.CashDividendsPaid` (positivt belopp), `TR.RepurchaseRetirementOfCommon` (negativt; saknad återköpsrad = 0) |
| Nettoskuld | *ND* = *ND*_b + *D* | |
| Minoritetsintressen | *MI* (balansräkningen, basåret) | `TR.MinorityInterestNonRedeemable` |
| **Enterprise value** | ***EV***ₘ = *E* + *ND* + *MI* | |

## 3. Indata från bokslutet

| Variabel | Ekvation | LSEG-fält |
|---|---|---|
| Omsättning basåret | *R*₀ | `TR.Revenue` |
| Normaliserad rörelsemarginal | *m* = Σ *EBIT* / Σ *R* över de tre senaste kända åren | `TR.EBIT`, `TR.Revenue` |
| Skattesats (A4) | *t*ₖ = den bolagsskatt som var **beslutad** vid 31 dec år *t* för inkomståret *t* + *k*: 26,3 % (beslut 2008), 22 % från 2013 (beslut 2012), 21,4 % 2019–2020 och 20,6 % från 2021 (beslut 2018) | |
| Rörelsekapital | *NWC* = kundfordringar + lager − leverantörsskulder (bolag som aldrig redovisar lager: lager = 0, A3) | `TR.TotalReceivablesNet`, `TR.TotalInventory`, `TR.AccountsPayable` |
| Nettoinvestering år *j* | *I*ⱼ = −*capex*ⱼ − (*avskr*ⱼ + *amort*ⱼ) | `TR.CapitalExpenditures` (negativ), `TR.DepreciationDepletion`, `TR.Amortization` (saknas = 0) |
| **Sales-to-capital** | *S/K* = (*R*_b − *R*_{b−K}) / [Σⱼ *I*ⱼ + (*NWC*_b − *NWC*_{b−K})], *K* = min(5, antal år − 1), minst 3 år. Begränsas till 0,5–10. Ogiltigt (nämnare eller täljare ≤ 0) eller för kort historik: årets median i urvalet. Från värderingsåret 2020 används bara räkenskapsår som slutade före 31 dec 2019 (IFRS 16, A2) | se ovan |

(`rdcf/inputs.py`: `normalized_margin`, `sales_to_capital`, `s2c_hist_window`, `known_tax_path`.)

## 4. Prognosen (`rdcf/model.py`, `ev_revenue_model`)

För en given tillväxt *g*:

- Omsättning: *R*ₖ = *R*₀ (1 + *g*)ᵏ, *k* = 1 … *N* (*N* = 10; robusthet 5)
- NOPAT: *NOPAT*ₖ = *R*ₖ · *m* · (1 − *t*ₖ)
- Återinvestering: *Re*ₖ = max(*R*ₖ − *R*ₖ₋₁, 0) / (*S/K*) (inget kapital frigörs när omsättningen krymper)
- **FCFF**: *FCFF*ₖ = *NOPAT*ₖ − *Re*ₖ
- Nuvärde av prognosperioden: *PV* = Σₖ *FCFF*ₖ / (1 + *WACC*)^(*k* − *τ*)

## 5. Terminalvärdet

Allmän form (värdedrivarformeln, Damodaran 2012):

*TV* = *NOPAT*ₙ₊₁ · (1 − *g*_T / *ROIC*_T) / (*WACC* − *g*_T), där *NOPAT*ₙ₊₁ = *R*ₙ (1 + *g*_T) · *m* · (1 − *t*ₙ)

**Huvudspecifikationen, ROIC = WACC:**

*TV* = *NOPAT*ₙ₊₁ · (1 − *g*_T / *WACC*) / (*WACC* − *g*_T) = *NOPAT*ₙ₊₁ / *WACC*

Tillväxten efter prognosperioden skapar alltså inget värde. *g*_T påverkar bara faktorn (1 + *g*_T) i *NOPAT*ₙ₊₁. Därför är känsligheten för evig tillväxt 1–3 % nästan noll i huvudspecifikationen. Robusthet: *ROIC*_T = bolagets historiska avkastning på ny kapital, *m* (1 − *t*) · *S/K*.

**Modellens EV**: *EV*(*g*) = *PV* + *TV* / (1 + *WACC*)^(*N* − *τ*)

Terminalvärdets andel av EV = [*TV* / (1 + *WACC*)^(*N* − *τ*)] / *EV*(*g*\*).

## 6. Diskonteringsräntan (`rdcf/wacc.py`)

| Variabel | Ekvation | Källa |
|---|---|---|
| Riskfri ränta | *r*_f = svensk tioårig statsobligation, december år *t* (första av B_YLD_1, ISMA_B_YLD, MID_YLD_1 som finns) | `SE10YT=RR` |
| Marknadens riskpremie | *MRP*ₜ enligt PwC:s riskpremiestudie publicerad år *t* | PwC (4_kallor/pwc) |
| Beta | *β*ᵣₐ = cov(*r*ᵢ, *r*ₘ) / var(*r*ₘ) på 60 månadsavkastningar t.o.m. december år *t* (minst 36, annars årets median i urvalet) | `TR.TotalReturn` (bolaget), `TR.PriceClose` för `.OMXSBGI` (*r*ₘ) |
| Justerad beta (Blume) | *β* = 0,67 *β*ᵣₐ + 0,33, begränsad till 0,3–2,5 | |
| Kostnad för eget kapital | *k*_E = *r*_f + *β* · *MRP*ₜ | |
| Kostnad för skuld efter skatt | *k*_D = (*r*_f + 1,5 %) (1 − *t*₁) | |
| Vikter | *w*_E = *E* / (*E* + max(*ND*, 0)) | |
| **WACC** | *WACC* = *w*_E *k*_E + (1 − *w*_E) *k*_D | |

## 7. Lösningen (`rdcf/model.py`, `solve_implied_growth`)

Implicit tillväxt *g*\* löser *EV*(*g*\*) = *EV*ₘ för *g* mellan −50 % och +100 %. *EV*(*g*) beräknas i 151 punkter. Exakt ett teckenbyte ger lösningen med Brents metod. Annars får bolagsåret en status: över övre gränsen, under undre gränsen, flera lösningar, eller att tillväxt förstör värde. Negativ marginal och *WACC* < *g*_T + 1 % ger ingen lösning.

## 8. Jämförelsetal

- Faktisk tillväxt: *g*ᶠ = (*R*_{b+5} / *R*_b)^(1/5) − 1 (`TR.Revenue`). Bolag som avnoteras inom fem år: (*R*_L / *R*_b)^(1/(L−b)) − 1 med *L* = sista hela räkenskapsår före avnoteringen. Mycket stor händelse år *E* inom fem år: *L* = *E* − 1. Kräver *L* − *b* ≥ 2, annars bortfall. Båda flaggas.
- Gap: *gap* = *g*\* − *g*ᶠ.
- Historisk tillväxt (forskningsfråga 4): *g*ʰ = (*R*_b / *R*_{b−5})^(1/5) − 1.
- Inflationsjusterad faktisk tillväxt: (1 + *g*ᶠ) / (*KPI*_slut / *KPI*_b)^(1/år) · 1,02 − 1 (`aSECPI`). Både implicit tillväxt (från en nominell WACC) och den justerade faktiska tillväxten är **nominella**, med 2 % förväntad inflation. Real tillväxt blandas aldrig med en nominell diskonteringsränta.
