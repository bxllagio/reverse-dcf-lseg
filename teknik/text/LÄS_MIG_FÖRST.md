Vi räknar ut hur mycket tillväxt börsen förutsatte för svenska storbolag vid varje årsskifte 2009–2020 (implicit tillväxt, räknad baklänges från börsvärdet) och jämför med hur mycket bolagen faktiskt växte. Huvudurval: alla 70 bolag som var Large Cap vid något årsskifte. Jämförelse: dagens 45 storbolag.

## Mapparna

| Mapp | Innehåll |
|---|---|
| **1_data** | `DATA.xlsx` med all rådata, `bolag.xlsx` (bolagslistan), `pit_large_cap.xlsx` (vem som var Large Cap varje år) och `kallor_ifyllda.csv` (värden ur årsredovisningar med källa). |
| **2_kod** | Programmen, numrerade. Behöver inte öppnas. |
| **3_resultat** | `RESULTAT_SAMMANFATTNING.xlsx`, `RESULTATRAPPORT.pdf` och `FORE_OCH_EFTER.xlsx`. |
| **4_kallor** | PwC:s riskpremierapporter och Nasdaqs listor över Large Cap. |
| **5_uppsats** | Metod, begränsningar och ekvationer som PDF, figurer på engelska, `RESULTS_FOR_THESIS.md` och webbrapporten. |
| **teknik** | Arbetsfiler, inställningar och loggar. Behöver inte öppnas. |

## Det här behöver du öppna

1. **3_resultat/RESULTATRAPPORT.pdf**: alla resultat i klartext med diagram (också på reverse-dcf-rapport.pages.dev).
2. **5_uppsats/RESULTS_FOR_THESIS.md**: resultaten på engelska, per forskningsfråga.
3. **3_resultat/RESULTAT_SAMMANFATTNING.xlsx**: alla siffror. Börja med fliken "Läs först".
4. **5_uppsats/**: metod, begränsningar och ekvationer som PDF.

## Huvudresultaten

1. **Mediangapet är −2,2 procentenheter per år**, men bara ett av tre test är säkerställt.
2. **Jämförelse mellan urvalen.** Bland dagens storbolag är mediangapet −2,9 procentenheter. Där var bolag som växte in senare mer underskattade (säkerställt).
3. **Skillnaderna mellan perioderna går inte att säkerställa.**
4. **Det gick inte att tjäna pengar på felbedömningen** med information som fanns vid årsskiftet.
5. **Resultatet beror på antagandena.** Med räntegolv på 2 % eller fem prognosår försvinner gapet. Med historisk avkastning på ny kapital i terminalperioden blir det större.
6. **Inget stöd för att marknaden extrapolerade historisk tillväxt** (forskningsfråga 4).

## Köra om allt

Dubbelklicka på **kor_allt.command**. Ny data från LSEG kräver inloggat Workspace och `--hamta-data`. Specifikationen är låst sedan 12 december 2026.
