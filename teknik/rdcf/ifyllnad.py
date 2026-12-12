"""
Fyller luckor i LSEG-panelen med värden ur bolagens årsredovisningar (1_data/kallor_ifyllda.csv).

Regler (beslutade av författarna 2026-12-02):
  - Bara luckor fylls. Ett värde som finns i LSEG ändras aldrig.
  - status "hittat": värdet används. "ingen post (0)": 0 används.
  - status "oklart" eller "ej hittat": inget värde (bortfall). Undantag: avskrivningar som bara
    är tryckta som delposter i samma rapport får summeras. Summan och beräkningen står i
    kolumnerna varde_berakning_msek och berakning i källfilen.
  - Positiva belopp på raderna för förvärv och återköp (nettoinflöden) räknas som 0.
  - Belopp i MEUR används inte (panelen är i SEK enligt LSEG:s omräkning) och loggas.
  - A3: bolag som aldrig redovisar lager (konsultbolag) får lager 0.
Tecken följer LSEG: capex, återköp och förvärv negativa (utbetalningar), utdelning
(TR.CashDividendsPaid) positiv, avskrivningar och balansposter positiva.
"""
import numpy as np
import pandas as pd

import config

# källfilens variabel -> (kolumn i panelen eller "acquisitions", tecken)
VARIABLER = {
    "Återköp av aktier":          ("buybacks", "utbetalning"),
    "Utdelning utbetald":         ("dividends_paid", "positiv"),      # LSEG: positivt utbetalt belopp
    "Förvärv av bolag":           ("acquisitions", "utbetalning"),
    "Avskrivningar materiella":   ("depreciation", "positiv"),
    "Avskrivningar immateriella": ("amortization", "positiv"),
    "Investeringar (capex)":      ("capex", "utbetalning"),
    "Lager":                      ("inventory", "positiv"),
    "Leverantörsskulder":         ("payables", "positiv"),
    "Kundfordringar":             ("receivables", "positiv"),
    "Omsättning":                 ("revenue", "positiv"),           # Lundin 2021, omräknad med Riksbankens kurs
}
INFLODE_BLIR_NOLL = {"buybacks", "acquisitions"}


def _varde(rad):
    """Värde i MSEK med LSEG:s tecken, eller (nan, orsak)."""
    kol, typ = VARIABLER[rad["variabel"]]
    status = rad["status"]
    if status == "ingen post (0)":
        return 0.0, "ingen post (0)"
    if status == "oklart":
        v = rad.get("varde_berakning_msek")
        if kol in ("depreciation", "amortization") and pd.notna(v):
            return abs(float(v)), "summa av delposter (beslut 2)"
        return np.nan, "oklart: bortfall (beslut 3)"
    if status != "hittat":
        return np.nan, status
    if rad["enhet"] == "MEUR" or pd.isna(rad["varde_msek"]):
        return np.nan, "belopp i MEUR eller saknas: används inte"
    v = float(rad["varde_msek"])
    if typ == "positiv":
        return abs(v), "hittat"
    if v > 0 and kol in INFLODE_BLIR_NOLL:
        return 0.0, "positivt belopp (nettoinflöde) räknat som 0"
    return -abs(v), "hittat"


def fyll(panel: pd.DataFrame, forvarv: pd.DataFrame):
    """Returnerar (panel, förvärv, logg). Logg: en rad per fylld eller avvisad datapunkt."""
    k = pd.read_csv(config.FILLED_FILE)
    k = k[k["variabel"].isin(VARIABLER)].copy()
    panel = panel.copy()
    panel["a1_oklart"] = False
    acq = forvarv.copy()
    logg = []
    pidx = {(r, y): i for i, (r, y) in enumerate(zip(panel["ric"], panel["fiscal_year"]))}
    for rad in k.to_dict("records"):
        kol, _ = VARIABLER[rad["variabel"]]
        key = (rad["ric"], int(rad["ar"]))
        v, orsak = _varde(rad)
        post = {"ric": rad["ric"], "ar": key[1], "variabel": kol, "varde_msek": v,
                "orsak": orsak, "dokument": rad.get("dokument"), "sida": rad.get("sida")}
        if kol == "acquisitions":
            hit = (acq["ric"] == key[0]) & (acq["fiscal_year"] == key[1])
            if hit.any() and acq.loc[hit, "acquisitions"].notna().all():
                post["atgard"] = "finns i LSEG, orörd"
            elif np.isnan(v):
                post["atgard"] = "ej ifylld"
            else:
                acq = pd.concat([acq[~hit], pd.DataFrame([{"ric": key[0], "fiscal_year": key[1],
                                 "acquisitions": v, "kalla": "årsredovisning"}])], ignore_index=True)
                post["atgard"] = "ifylld"
            logg.append(post)
            continue
        i = pidx.get(key)
        if i is None:
            post["atgard"] = "år saknas i panelen"
        elif pd.notna(panel.at[panel.index[i], kol]):
            post["atgard"] = "finns i LSEG, orörd"
        elif np.isnan(v):
            post["atgard"] = "ej ifylld"
            if rad["status"] == "oklart" and kol in ("buybacks", "dividends_paid"):
                panel.at[panel.index[i], "a1_oklart"] = True     # A1 kan inte räknas: bortfall
        else:
            panel.at[panel.index[i], kol] = v
            post["atgard"] = "ifylld"
        logg.append(post)

    # A3: bolag som aldrig redovisar lager
    for ric, f in panel.groupby("ric"):
        if f["inventory"].isna().all() and f["revenue"].notna().any():
            idx = f.index[f["revenue"].notna()]
            panel.loc[idx, "inventory"] = 0.0
            logg.append({"ric": ric, "ar": None, "variabel": "inventory", "varde_msek": 0.0,
                         "orsak": "A3: redovisar aldrig lager", "atgard": f"ifylld ({len(idx)} år)"})

    # Beräknade fält om, med samma formler som 03_fetch_all.py
    panel["calc_dep_amort"] = panel["depreciation"] + panel["amortization"].fillna(0)
    panel["calc_op_working_capital"] = panel["receivables"] + panel["inventory"] - panel["payables"]
    panel["calc_net_debt"] = panel["total_debt"] - panel["cash_st_inv"]
    panel["calc_net_debt_ex_leases"] = panel["calc_net_debt"] - panel["lease_liabilities"].fillna(0)
    panel["calc_fcf"] = panel["cfo"] + panel["capex"]
    return panel, acq, pd.DataFrame(logg)
