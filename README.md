# Vad förutsatte börsen?

En reverse DCF-studie av marknadsimplicerad tillväxt i svenska storbolag 2009–2020.
Kandidatuppsats i finansiering, Stockholm Business School, Stockholms universitet.
Bardia Ghahremani, Sam Honarvar och Ulf Rehnström.

För varje bolag på Nasdaq Stockholm Large Cap och varje 31 december 2009–2020 räknar koden baklänges från företagsvärdet och tar fram den omsättningstillväxt som priset förutsätter (implicit tillväxt). Den jämförs med den tillväxt som blev av de följande fem åren.

## Vad som finns i repot

| Mapp | Innehåll |
|---|---|
| `2_kod/` | Alla steg, numrerade. `kor_allt.py` kör hela analysen. |
| `teknik/rdcf/` | Modellen: indata, reverse DCF, WACC, faktisk tillväxt, ifyllnad, aktieslag, ekonometri. |
| `teknik/config.py`, `teknik/model_config.py` | Datainsamling och alla modellantaganden. |
| `teknik/tests/` | Tester av modellen (`python teknik/tests/test_model.py`). |
| `teknik/text/` | Metodunderlag, begränsningar, ekvationer (källtexter till PDF:erna). |
| `teknik/pit_underlag/` | Underlag för point-in-time-urvalet, grupp B, aktieslag och utdelningar, med källa per datapunkt. |
| `1_data/bolag.xlsx`, `1_data/pit_large_cap.xlsx` | Bolagslistan och vilka bolag som var Large Cap varje år. |
| `4_kallor/nasdaq/` | Nasdaqs listor (The Nordic List) som urvalet bygger på. |

## Vad som INTE finns i repot

- **LSEG-data** (`teknik/data/`, `1_data/DATA.xlsx`) och resultat som bygger på den. LSEG:s villkor tillåter inte vidarespridning.
- **App key** till LSEG (`teknik/lseg-data.config.json`).
- PwC:s riskpremierapporter (upphovsrättsskyddade). Värdena står i `teknik/model_config.py` med källa.

## Köra

Kräver Python 3.13, LSEG Workspace (inloggat på samma dator) och en egen app key.

```bash
python3 -m venv teknik/.venv
teknik/.venv/bin/pip install lseg-data pandas numpy scipy statsmodels openpyxl matplotlib markdown
# skapa teknik/lseg-data.config.json med din app key (se teknik/README_teknisk.md, steg 1)
teknik/.venv/bin/python 2_kod/kor_allt.py --hamta-data   # hämtar från LSEG och kör allt (ca 45 min)
teknik/.venv/bin/python 2_kod/kor_allt.py                # kör om analysen på befintlig data
```

`kor_allt.py` kör först förberedelsen (kvalitetskontroll, ifyllnad ur årsredovisningar, point-in-time-urvalet), sedan hela analysen för båda urvalen (`URVAL=gammalt` och `URVAL=pit`), och sist jämförelse, rapport, Excel, figurer och PDF:er. PDF:erna kräver Google Chrome.

## Specifikation

Specifikationen är låst. Datum och innehåll står i `teknik/README_teknisk.md`, avsnittet "Låst specifikation".

© Bardia Ghahremani, Sam Honarvar och Ulf Rehnström.
