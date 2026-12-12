"""
STEG 0: Kontrollera att varje RIC i bolag.csv är rätt bolag och har data sedan 2004.

Skriver ut LSEG:s namn på bolaget, börs, första månad med kurs och antal år
med omsättning. Allt sparas i logs/ric_verification.csv.
Rätta bolag.csv där namnet inte stämmer eller historiken är för kort.
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import pandas as pd

import config
from lseg_utils import batches, open_session, safe_get_data, setup_logging
import lseg.data as ld

log = setup_logging("00_verify_rics")
companies = pd.read_excel(config.COMPANIES_FILE)
open_session(log)
rows = []
for batch in batches(companies["ric"].tolist(), config.BATCH_SIZE):
    names = safe_get_data(batch, ["TR.CommonName", "TR.ExchangeName"], {}, log, f"namn {batch}")
    price = safe_get_data(batch, ["TR.PriceClose", "TR.PriceClose.date"],
                          {"SDate": "2003-12-01", "EDate": "2006-12-31", "Frq": "M"}, log, f"kurs {batch}")
    rev = safe_get_data(batch, ["TR.Revenue", "TR.Revenue.periodenddate"],
                        config.FUNDAMENTAL_PARAMS, log, f"oms {batch}")
    for ric in batch:
        row = {"ric": ric}
        if names is not None:
            n = names[names.iloc[:, 0] == ric]
            if len(n):
                row["lseg_namn"], row["borsplats"] = n.iloc[0, 1], n.iloc[0, 2]
        if price is not None:
            p = price[price.iloc[:, 0] == ric].dropna()
            row["forsta_kursmanad"] = str(p.iloc[:, 2].min())[:7] if len(p) else None
        if rev is not None:
            r = rev[rev.iloc[:, 0] == ric].dropna()
            yrs = pd.to_datetime(r.iloc[:, 2], errors="coerce").dt.year
            row["ar_med_omsattning"] = int(yrs.between(config.START_YEAR, config.END_YEAR).sum())
            row["forsta_ar"] = int(yrs.min()) if len(yrs) else None
        rows.append(row)

out = companies[["ric", "namn", "grupp"]].merge(pd.DataFrame(rows), on="ric", how="left")
out["kontrollera"] = (out["lseg_namn"].isna() | (out["ar_med_omsattning"].fillna(0) < 22)
                      | (out["forsta_kursmanad"].fillna("9999") > "2004-01"))
out.to_csv(config.LOG_DIR / "ric_verification.csv", index=False)
pd.set_option("display.width", 200)
print(out.to_string(index=False))
print(f"\n{out['kontrollera'].sum()} RIC att kontrollera. Sparat i logs/ric_verification.csv")
ld.close_session()
