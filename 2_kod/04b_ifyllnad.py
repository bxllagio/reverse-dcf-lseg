"""
STEG 4b: Fyll luckor i LSEG-datan med värden ur bolagens årsredovisningar.

Läser  teknik/data/panel.csv och forvarv.csv (rå LSEG-data, ändras inte)
       1_data/kallor_ifyllda.csv (värden med källa och sidnummer)
Sparar teknik/data/panel_ifylld.csv och forvarv_ifylld.csv (används av modellen)
       teknik/logs/ifyllnad_logg.csv (varje datapunkt: ifylld, orörd eller avvisad, och varför)

Bara luckor fylls. Ett värde som finns i LSEG ändras aldrig. Reglerna står i teknik/rdcf/ifyllnad.py.

Kör:  python 2_kod/04b_ifyllnad.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import pandas as pd

import config
from rdcf.ifyllnad import fyll


def main():
    panel = pd.read_csv(config.DATA_DIR / "panel.csv")
    forvarv = pd.read_csv(config.DATA_DIR / "forvarv.csv")
    forvarv["kalla"] = "LSEG"
    filled, acq, logg = fyll(panel, forvarv)
    filled.to_csv(config.DATA_DIR / "panel_ifylld.csv", index=False)
    acq.sort_values(["ric", "fiscal_year"]).to_csv(config.DATA_DIR / "forvarv_ifylld.csv", index=False)
    logg.to_csv(config.LOG_DIR / "ifyllnad_logg.csv", index=False)
    print("Ifyllnad ur årsredovisningar:")
    print(logg.groupby(["variabel", "atgard"]).size().to_string())


if __name__ == "__main__":
    main()
