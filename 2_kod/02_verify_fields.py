"""
STEG 2: Verifiera fältnamn mot ett testbolag.

För varje kandidatfält (och alternativ) i config.py skrivs ut:
  - LSEG:s egen beskrivning av fältet (kolumnrubriken som returneras)
  - hur många år som har data, första och sista år
  - senaste värdet, så att ni kan jämföra med årsredovisningen
Resultatet sparas i logs/field_verification.csv.

Kör, jämför 2-3 värden mot Volvos årsredovisning, och uppdatera config.py.
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import pandas as pd

import config
from lseg_utils import open_session, safe_get_data, safe_get_history, setup_logging
import lseg.data as ld

log = setup_logging("02_verify_fields")
open_session(log)
ric = config.TEST_RIC
rows = []


def check_fundamental(var, field, params, note=""):
    df = safe_get_data([ric], [field, f"{field}.periodenddate"], params, log, f"{var}:{field}")
    if df is None:
        rows.append({"variable": var, "field": field, "lseg_label": None, "years_with_data": 0,
                     "first_year": None, "last_year": None, "latest_value": None, "note": note})
        return
    label = df.columns[1]
    vals = pd.to_numeric(df.iloc[:, 1], errors="coerce")
    dates = pd.to_datetime(df.iloc[:, 2], errors="coerce")
    ok = vals.notna() & dates.notna()
    years = dates[ok].dt.year
    rows.append({
        "variable": var, "field": field, "lseg_label": label,
        "years_with_data": int(ok.sum()),
        "first_year": int(years.min()) if ok.any() else None,
        "last_year": int(years.max()) if ok.any() else None,
        "latest_value": vals[ok].iloc[dates[ok].argmax()] if ok.any() else None,
        "note": note,
    })


# 1) Bokslutsfält + alternativ
for var, field in config.FUNDAMENTAL_FIELDS.items():
    check_fundamental(var, field, config.FUNDAMENTAL_PARAMS, "huvudkandidat")
    for alt in config.FIELD_ALTERNATIVES.get(var, []):
        check_fundamental(var, alt, config.FUNDAMENTAL_PARAMS, "alternativ")

# 2) Originalrapporterat vs omräknat (visar om ReportingState-parametern fungerar)
params_no_rs = {k: v for k, v in config.FUNDAMENTAL_PARAMS.items() if k != "ReportingState"}
check_fundamental("revenue", "TR.Revenue", params_no_rs, "utan ReportingState")
check_fundamental("revenue", "TR.Revenue", {**params_no_rs, "ReportingState": "Rsdt"}, "ReportingState=Rsdt")

# 3) Marknadsfält (månadsvis)
for var, field in config.MARKET_FIELDS.items():
    df = safe_get_data([ric], [field, f"{field}.date"], config.MARKET_PARAMS, log, f"{var}:{field}")
    n = 0 if df is None else int(pd.to_numeric(df.iloc[:, 1], errors="coerce").notna().sum())
    rows.append({"variable": var, "field": field,
                 "lseg_label": None if df is None else df.columns[1],
                 "years_with_data": None, "first_year": None, "last_year": None,
                 "latest_value": None if df is None else df.iloc[-1, 1],
                 "note": f"månadsvärden: {n}"})
    if var == "total_return" and df is not None:
        print("\nKontroll av TR.TotalReturn (procent eller decimal?):")
        print(df.tail(6).to_string())

# 4) Index och ränta
idx = safe_get_data(config.INDEX_RICS, [config.INDEX_FIELD, f"{config.INDEX_FIELD}.date"],
                    config.MARKET_PARAMS, log, "index")
print("\nIndex, sista raderna:")
print(None if idx is None else idx.tail(3).to_string())

rate = safe_get_history(config.RATE_RIC, interval="monthly", start="2004-01-01",
                        end=f"{config.END_YEAR}-12-31", log=log, label="ränta")
print("\nSE 10 år, tillgängliga kolumner (välj avkastningskolumnen, t.ex. B_YLD_1):")
print(None if rate is None else rate.tail(3).to_string())

# 5) I/B/E/S
if config.FETCH_IBES:
    f = [f"{config.IBES_FIELD}(Period={p})" for p in config.IBES_PERIODS]
    ib = safe_get_data([ric], f, {"SDate": "2015-12-31", "Curn": "SEK", "Scale": 6}, log, "ibes")
    print("\nI/B/E/S konsensus per 2015-12-31:")
    print(None if ib is None else ib.to_string())

out = pd.DataFrame(rows)
out.to_csv(config.LOG_DIR / "field_verification.csv", index=False)
pd.set_option("display.width", 200)
print("\n" + out.to_string())
print(f"\nSparat: {config.LOG_DIR / 'field_verification.csv'}")
ld.close_session()
