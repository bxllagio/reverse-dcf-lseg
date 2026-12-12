"""
Andel onoterade aktier ur bolagens årsredovisningar (beslut 4, 2026-12-02).

andel = onoterade registrerade aktier / alla registrerade aktier,
där "onoterade" är de aktieslag som inte är noterade (t.ex. H&M:s A-aktier, C-aktier).
Ett år per bolag: 2014 för det gamla urvalet (1_data/kallor_ifyllda.csv), och för de nya
bolagen 2014 eller första årsredovisningen efter noteringen
(teknik/pit_underlag/aktieslag_nya_bolag.csv). Bolag där något antal är "oklart" eller
"ej hittat" får ingen andel härifrån, och då används LSEG-skattningen som tidigare.
"""
import re

import numpy as np
import pandas as pd

import config


def _tal(x):
    if pd.isna(x):
        return np.nan
    d = re.sub(r"[^\d]", "", str(x))
    return float(d) if d else np.nan


def gamla_urvalet() -> dict:
    k = pd.read_csv(config.FILLED_FILE)
    k = k[k["variabel"].str.contains("2014") & ~k["variabel"].str.startswith("Egna")]
    out = {}
    for ric, f in k.groupby("ric"):
        if (f["status"].isin(["oklart", "ej hittat"])).any():
            continue
        noterade = str(f.loc[f["variabel"] == "Noterade aktieslag 2014", "varde_kalla"].iloc[0])
        if "ett aktieslag" in noterade.lower() or "stamaktie" in noterade.lower():
            out[ric] = 0.0
            continue
        listed = set(re.findall(r"\b([ABC])\b", noterade))
        antal = {}
        for v, cls in [("Antal A-aktier 2014", "A"), ("Antal B-aktier 2014", "B"), ("Antal C-aktier 2014", "C")]:
            r = f[(f["variabel"] == v) & (f["status"] == "hittat")]
            if len(r):
                antal[cls] = _tal(r["varde_kalla"].iloc[0])
        tot = sum(v for v in antal.values() if np.isfinite(v))
        if tot > 0:
            out[ric] = sum(v for c, v in antal.items() if c not in listed and np.isfinite(v)) / tot
    return out


def nya_bolag() -> dict:
    f = config.TEKNIK_DIR / "pit_underlag" / "aktieslag_nya_bolag.csv"
    if not f.exists():
        return {}
    a = pd.read_csv(f)
    rics = pd.read_csv(config.TEKNIK_DIR / "pit_underlag" / "nya_bolag.csv")[["ric", "namn"]]
    out = {}
    for namn, g in a.groupby("bolag"):
        if (g["status"] != "hittat").any():
            continue
        n = g["antal_registrerade"].map(_tal)
        tot = n.sum()
        unl = n[g["noterad"].astype(str).str.lower().str.startswith("nej")].sum()
        alias = {"evolution gaming group": "evolution", "lundin petroleum": "lundin energy"}
        key = alias.get(str(namn).lower(), str(namn).lower())
        match = rics[rics["namn"].str.lower() == key]
        if tot > 0 and len(match):
            out[match["ric"].iloc[0]] = unl / tot
    return out


def per_ar() -> dict:
    """
    Regel (beslut 2026-12-12): om aktiestrukturen ändras under perioden (konvertering,
    inlösen, nyemission eller avnotering av ett aktieslag) används andelen ur
    årsredovisningen för varje år. {ric: {värderingsår: andel}}.
    """
    f = config.TEKNIK_DIR / "pit_underlag" / "aktieslag_per_ar.csv"
    if not f.exists():
        return {}
    a = pd.read_csv(f)
    a = a[a["ar"].astype(str).str.fullmatch(r"\d{4}")]
    b = pd.read_excel(config.COMPANIES_FILE)[["ric", "namn"]]
    alias = {"afry / åf": "afry", "afry (åf)": "afry", "åf": "afry", "oem": "oem international", "nibe": "nibe industrier"}
    out = {}
    for (namn, ar), g in a.groupby(["bolag", "ar"]):
        if (g["status"] != "hittat").any():
            continue
        n = g["antal_registrerade"].map(_tal)
        if n.isna().any() or n.sum() <= 0:
            continue
        key = alias.get(str(namn).lower(), str(namn).lower())
        m = b[b["namn"].str.lower() == key]
        if not len(m):
            continue
        unl = n[g["noterad"].astype(str).str.lower().str.startswith("nej")].sum()
        out.setdefault(m["ric"].iloc[0], {})[int(ar)] = unl / n.sum()
    return out


def andelar() -> dict:
    """Ett år per bolag, utom bolag med ändrad aktiestruktur som får andel per år."""
    return {**gamla_urvalet(), **nya_bolag(), **per_ar()}
