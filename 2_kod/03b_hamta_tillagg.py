"""
STEG 3b: Hämta tilläggsdata för de ekonometriska analyserna (steg 09-12).

Sparar NYA filer i teknik/data/ och rör inte de befintliga:
  bransch.csv          GICS-sektor per bolag (kontrollvariabel i regressionen)
  forvarv.csv          utbetalning för förvärv av bolag per räkenskapsår (MSEK, negativt tal)
                       = TR.AcquisitionOfBusiness, ursprungligen rapporterat (förvärvsintensitet)
  se3m_monthly.csv     svensk 3-månaders statsskuldväxel, månadsvis (riskfri ränta i CAPM-testet)

Kräver att Workspace är igång. Kör:  python 2_kod/03b_hamta_tillagg.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import pandas as pd
import lseg.data as ld

import config
from lseg_utils import batches, open_session, safe_get_data, safe_get_history, setup_logging

log = setup_logging("03b_hamta_tillagg")


def main():
    rics = pd.read_excel(config.COMPANIES_FILE)["ric"].tolist()
    open_session(log)
    try:
        # Bransch
        frames = []
        for b in batches(rics, config.BATCH_SIZE):
            d = safe_get_data(b, ["TR.GICSSector"], {}, log, f"bransch {b}")
            if d is not None:
                d = d.iloc[:, :2].copy()
                d.columns = ["ric", "gics_sektor"]
                frames.append(d)
        pd.concat(frames).to_csv(config.DATA_DIR / "bransch.csv", index=False)
        log.info("Sparat bransch.csv")

        # Förvärv (kassaflöde), samma parametrar som övriga bokslutsdata
        f = "TR.AcquisitionOfBusiness"
        frames = []
        for b in batches(rics, config.BATCH_SIZE):
            d = safe_get_data(b, [f, f"{f}.periodenddate"], config.FUNDAMENTAL_PARAMS, log, f"förvärv {b}")
            if d is not None:
                d = d.iloc[:, :3].copy()
                d.columns = ["ric", "acquisitions", "period_end"]
                frames.append(d)
        a = pd.concat(frames)
        a["period_end"] = pd.to_datetime(a["period_end"], errors="coerce")
        a = a.dropna(subset=["period_end"])
        a["fiscal_year"] = a["period_end"].dt.year
        a = a.sort_values("period_end").drop_duplicates(["ric", "fiscal_year"], keep="last")
        a.to_csv(config.DATA_DIR / "forvarv.csv", index=False)
        log.info("Sparat forvarv.csv (%d rader)", len(a))

        # Kort riskfri ränta
        h = safe_get_history("SE3MT=RR", interval="monthly", start=f"{config.START_YEAR - 1}-12-01",
                             end=f"{config.END_YEAR}-12-31", log=log, label="SE3M")
        h = h.reset_index()
        h.columns = [str(c) for c in h.columns]
        h = h.rename(columns={h.columns[0]: "Date"})
        h.to_csv(config.DATA_DIR / "se3m_monthly.csv", index=False)
        log.info("Sparat se3m_monthly.csv")
    finally:
        ld.close_session()


if __name__ == "__main__":
    main()
