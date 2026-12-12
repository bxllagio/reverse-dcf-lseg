"""
STEG 3c: Bygg point-in-time-urvalet: alla bolag med primärnotering på Nasdaq Stockholm
Large Cap vid varje 31 december 2009-2020.

Källor (i den ordning handledaren angav):
  a) LSEG:s historiska sammansättning av OMX Stockholm Large Cap-index: finns inte
     (TR.IndexConstituentRIC och TR.IndexJL* för .OMXSLCPI/.OMXSLCGI är tomma, testat 2026-12-11).
  b) Nasdaq: "The Nordic List", Nasdaqs officiella förteckning över alla noterade bolag med
     segment, arkiverad på web.archive.org (filerna ligger i 4_kallor/nasdaq/). För varje år
     används den senaste listan FÖRE 31 december. Segmentbyten gäller från januari, så
     listan visar segmentet vid årsskiftet. Nasdaqs "Changes to the list 2020" för 2020.
  c) 2012: ingen Nasdaq-lista finns. Bolagens årsredovisningar och pressmeddelanden
     (teknik/pit_underlag/large_cap_2012_kallor.csv).
Därtill: avnoteringar mellan listdatum och 31 december (LSEG-kodens ^-suffix anger
månad och år), och bolag noterade direkt på Large Cap efter listdatum.

Uteslutningar som i det gamla urvalet: banker, försäkringsbolag, fastighetsbolag,
investmentbolag, bolag med säte eller primärnotering utomlands, SCA. Beslutade gränsfall
(2026-12-11): Evolution och Bonava ingår, Intrum utesluts, Hakon Invest utesluts.
ICA Gruppen ingår från 2015 (beslut 2026-12-12, samma motivering som för Hakon Invest). Kravet "noterad sedan 2004" gäller inte.

Sparar 1_data/pit_large_cap.xlsx med flikarna urval, uteslutna, listor.
Kör:  python 2_kod/03c_pit_urval.py
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))

import pandas as pd

import config

NASDAQ_DIR = config.BASE_DIR / "4_kallor" / "nasdaq"
LISTOR = {   # värderingsår -> (fil, listans datum)
    2009: ("65904_the_nordic_list_dec_4__2009.xls", "2009-12-04"),
    2010: ("68959_the_nordic_list_june_8__2010.xls", "2010-06-08"),
    2011: ("73823_the_nordic_list_mar_18_2011.xls", "2011-03-18"),
    2013: ("88639_the_nordic_list_october31-10-2013.xls", "2013-10-31"),
    2014: ("96071_the-nordic-list-nov-13--2014.xlsx", "2014-11-13"),
    2015: ("100514_the-nordic-list-october-12--2015.xlsx", "2015-10-12"),
    2016: ("103919_the-nordic-list-november-1---2016.xlsx", "2016-11-01"),
    2017: ("106737_the-nordic-list-october-27--2017.xlsx", "2017-10-27"),
    2018: ("109576_the-nordic-list-november-2-2018.xlsx", "2018-11-02"),
    2019: ("110306_the-nordic-list-december-4-2019.xlsx", "2019-12-04"),
    2020: ("110499_the-nordic-list-august-4-2020.xlsx", "2020-08-04"),
}
# Kontroll: listan efter januariöversynen ska skilja sig bara genom segmentbyten.
KONTROLL = {2010: "72546_the_nordic_list_jan_3_2011.xls"}

# Nasdaqs bolagsnamn -> LSEG-kod (alla namn som förekommer för urvalets bolag)
NAMN_RIC = {
    "AAK AB": "AAK.ST", "AarhusKarlshamn AB": "AAK.ST", "Addtech AB": "ADDTb.ST",
    "Ahlsell AB": "AHSL.ST^C19", "Alfa Laval AB": "ALFA.ST", "Arjo AB": "ARJOb.ST",
    "ASSA ABLOY AB": "ASSAb.ST", "Atlas Copco AB": "ATCOa.ST", "Attendo AB": "ATTE.ST",
    "Axfood AB": "AXFO.ST", "Axis AB": "AXIS.ST^K18", "Beijer Ref AB": "BEIJb.ST",
    "Betsson AB": "BETSb.ST", "BillerudKorsnäs AB": "BILL.ST", "Billerud AB": "BILL.ST",
    "Boliden AB": "BOL.ST", "Bonava AB": "BONAVb.ST", "Bravida Holding AB": "BRAV.ST",
    "Com Hem Holding AB": "COMH.ST^K18", "Dometic Group AB": "DOMETIC.ST",
    "Electrolux Professional AB": "EPROb.ST", "Electrolux, AB": "ELUXb.ST", "Elekta AB": "EKTAb.ST",
    "Epiroc AB": "EPIRa.ST", "Ericsson, Telefonab. L M": "ERICb.ST", "Essity AB": "ESSITYb.ST",
    "Evolution Gaming Group AB": "EVOG.ST", "Fingerprint Cards AB": "FINGb.ST",
    "Getinge AB": "GETIb.ST", "HEXPOL AB": "HPOLb.ST", "Hennes & Mauritz AB, H & M": "HMb.ST",
    "Hexagon AB": "HEXAb.ST", "Holmen AB": "HOLMb.ST", "Husqvarna AB": "HUSQb.ST",
    "ICA Gruppen AB": "ICAA.ST^A22", "Indutrade AB": "INDT.ST", "JM AB": "JM.ST",
    "LeoVegas AB": "LEOV.ST^I22", "Lifco AB": "LIFCOb.ST", "Lindab International AB": "LIAB.ST",
    "Loomis AB": "LOOMIS.ST", "Lundin Petroleum AB": "ORRON.ST", "Lundin Energy AB": "ORRON.ST",
    "Meda AB": "MEDAa.ST^H16", "Medicover AB": "MCOVb.ST", "Modern Times Group MTG AB": "MTGb.ST",
    "Munters Group AB": "MTRS.ST", "Mycronic AB": "MYCR.ST", "NCC AB": "NCCb.ST",
    "NIBE Industrier AB": "NIBEb.ST", "NetEnt AB": "NETb.ST^L20", "Nobia AB": "NOBI.ST",
    "Nolato AB": "NOLAb.ST", "Nordic Entertainment Group AB": "VPLAYb.ST", "Peab AB": "PEABb.ST",
    "SAAB AB": "SAABb.ST", "SCANIA AB": "SCVb.ST^F14", "SKF, AB": "SKFb.ST", "SSAB  AB": "SSABa.ST",
    "SSAB AB": "SSABa.ST", "SWECO AB": "SWECb.ST", "Sandvik AB": "SAND.ST",
    "Seco Tools AB": "SECOb.ST^C12", "Securitas AB": "SECUb.ST", "Skanska AB": "SKAb.ST",
    "Swedish Match AB": "SWMA.ST^A23", "Swedish Orphan Biovitrum AB": "SOBIV.ST",
    "Tele2 AB": "TEL2b.ST", "Telia Company AB": "TELIA.ST", "TeliaSonera AB": "TELIA.ST",
    "Thule Group AB": "THULE.ST", "Trelleborg AB": "TRELb.ST", "Vitrolife AB": "VITR.ST",
    "Volvo, AB": "VOLVb.ST", "ÅF AB": "AFRY.ST", "ÅF Pöyry AB": "AFRY.ST",
}

UTESLUTNA = {   # Nasdaqs namn -> skäl
    **{n: "bank, försäkring eller finansbolag" for n in [
        "Skandinaviska Enskilda Banken", "Svenska Handelsbanken", "Swedbank AB ser A", "Swedbank AB pref",
        "Nordea Bank AB", "Nordea Bank Abp", "Arion Banki hf.", "Arion banki hf.", "Avanza Bank Holding AB",
        "Collector AB", "Resurs Holding AB", "EQT AB"]},
    "Intrum Justitia AB": "finansbolag (köper fordringsportföljer), beslut 2026-12-11",
    "Intrum AB": "finansbolag (köper fordringsportföljer), beslut 2026-12-11",
    **{n: "fastighetsbolag" for n in [
        "Atrium Ljungberg AB", "Castellum AB", "Fabege AB", "Fastighets AB Balder", "Fastighets AB Balder pref.",
        "Fastpartner AB", "Fastpartner AB pref.", "Hemfosa Fastigheter AB", "Hemfosa Fastigheter AB pref",
        "Hufvudstaden AB", "Klövern AB", "Klövern AB pref.", "Kungsleden AB", "Nyfosa AB", "Pandox AB",
        "Sagax AB", "Sagax AB pref", "Samhällsbyggnadsbolaget i Norden AB", "Wallenstam AB",
        "Wihlborgs Fastigheter AB"]},
    **{n: "investmentbolag" for n in [
        "Industrivärden, AB", "Investor AB", "Kinnevik AB", "Kinnevik, Investment AB", "Latour, Investmentab.",
        "Lundbergföretagen AB, L E", "Melker Schörling AB", "Ratos AB", "Ratos AB pref", "Ratos AB pref.",
        "Hakon Invest AB"]},
    **{n: "säte eller primärnotering utomlands" for n in [
        "ABB Ltd", "AstraZeneca PLC", "Autoliv Inc.", "Stora Enso Oyj", "Lundin Mining Corporation",
        "Millicom International Cellular S.A.", "Africa Oil Corp.", "EnQuest plc", "SEMAFO Inc.", "Tieto Oyj",
        "TietoEVRY Oyj", "Ahlstrom-Munksjö Oyj", "Veoneer, Inc.", "Kindred Group Plc", "Unibet Group Plc",
        "Oriflame Cosmetics S.A,", "Oriflame Holding AG", "Alliance Oil Company Ltd.",
        "Alliance Oil Company Ltd. SDB pref", "Fenix Outdoor International AG", "TRATON SE"]},
    "Svenska Cellulosa AB SCA": "SCA (Essity-avknoppningen 2017), som i gamla urvalet",
}

MANAD = "ABCDEFGHIJKL"


def avnoterad(ric):
    """(år, månad) från LSEG:s ^-suffix, t.ex. ^K18 = november 2018. None om aktiv."""
    if "^" not in ric:
        return None
    suf = ric.split("^")[1]
    return 2000 + int(suf[1:]), MANAD.index(suf[0]) + 1


def las_lista(fil):
    f = NASDAQ_DIR / fil
    x = pd.ExcelFile(f)
    sheet = [n for n in x.sheet_names if n.strip().lower() == "nordic list"][0]
    d = pd.read_excel(f, sheet_name=sheet, header=None).iloc[:, :7]
    d.columns = ["name", "cur", "exch", "seg", "sector", "short", "isin"]
    d = d[(d["exch"] == "STO") & (d["seg"].astype(str).str.upper() == "LARGE")].copy()
    d["company"] = (d["name"].str.replace(r"\s*,?\s*(ser\.|series|Ser\.)\s*\w+$", "", regex=True)
                    .str.replace(r"\s+(SDB|ADR)$", "", regex=True).str.strip())
    return sorted(d["company"].unique())


def main():
    rader, utesl, listinfo, okanda = [], [], [], []
    for year, (fil, datum) in LISTOR.items():
        bolag = las_lista(fil)
        listinfo.append({"year": year, "fil": fil, "listdatum": datum, "antal_large_cap_sto": len(bolag)})
        for c in bolag:
            if c in UTESLUTNA:
                utesl.append({"year": year, "bolag": c, "skal": UTESLUTNA[c]})
                continue
            ric = NAMN_RIC.get(c)
            if ric is None:
                okanda.append((year, c))
                continue
            d = avnoterad(ric)
            if d and d[0] <= year:              # avnoterad under året: inte noterad 31 dec
                utesl.append({"year": year, "bolag": c, "skal": f"avnoterad före 31 dec ({ric})"})
                continue
            rader.append({"ric": ric, "nasdaq_namn": c, "year": year, "kalla": f"Nasdaq Nordic List {datum}"})

    # 2012 ur årsredovisningar och pressmeddelanden
    k12 = pd.read_csv(config.TEKNIK_DIR / "pit_underlag" / "large_cap_2012_beslut.csv")
    for r in k12.itertuples():
        if r.large_2012 == "ja":
            rader.append({"ric": r.ric, "nasdaq_namn": r.bolag, "year": 2012, "kalla": r.kalla})
        elif r.large_2012 == "nej":
            continue
        else:
            rader.append({"ric": r.ric, "nasdaq_namn": r.bolag, "year": 2012,
                          "kalla": "ERSÄTTNING: börsvärde >= 1 mdr EUR 31 dec 2012 (ingen godkänd källa)"})

    # Noterade direkt på Large Cap efter listdatum men före 31 december
    tillagg = pd.read_csv(config.TEKNIK_DIR / "pit_underlag" / "large_cap_tillagg.csv")
    for r in tillagg.itertuples():
        rader.append({"ric": r.ric, "nasdaq_namn": r.bolag, "year": int(r.year), "kalla": r.kalla})

    if okanda:
        raise SystemExit(f"Okända Nasdaq-namn (lägg till i NAMN_RIC eller UTESLUTNA): {okanda}")
    u = pd.DataFrame(rader).drop_duplicates(["ric", "year"])
    # ICA Gruppen först från 2015 (beslut 2026-12-12): Hakon Invest var investmentbolag till 2013
    # och ICA AB konsoliderades först från 27 mars 2013, så basåren 2012 och 2013 är inte jämförbara.
    u = u[~((u["ric"] == "ICAA.ST^A22") & (u["year"] < 2015))]
    bolag = pd.read_excel(config.COMPANIES_FILE)[["ric", "namn", "gammalt_urval"]]
    u = u.merge(bolag, on="ric", how="left").sort_values(["year", "namn"])
    with pd.ExcelWriter(config.PIT_FILE, engine="openpyxl") as xw:
        u[["ric", "namn", "year", "gammalt_urval", "nasdaq_namn", "kalla"]].to_excel(xw, sheet_name="urval", index=False)
        pd.DataFrame(utesl).to_excel(xw, sheet_name="uteslutna", index=False)
        pd.DataFrame(listinfo).to_excel(xw, sheet_name="listor", index=False)
    print(u.groupby("year").size().to_string())
    print(f"Sparat {config.PIT_FILE}: {len(u)} bolagsår, {u['ric'].nunique()} bolag")


if __name__ == "__main__":
    main()
