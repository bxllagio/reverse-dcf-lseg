"""
KÖR OM HELA ANALYSEN med ett kommando.

Från projektroten:
    teknik/.venv/bin/python 2_kod/kor_allt.py              (analys på befintlig data, ca 2 min)
    teknik/.venv/bin/python 2_kod/kor_allt.py --hamta-data (hämtar först ny data från LSEG,
                                                            kräver att Workspace är igång, ca 20 min)
eller dubbelklicka på kor_allt.command i projektroten.
Skapar om alla Excel-filer, PDF:er och figurer.

Stegen körs i ordning. Stoppar direkt om något steg misslyckas.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

KOD = Path(__file__).resolve().parent
PY = sys.executable

FORBEREDELSE = [
    ("04 Kvalitetskontroll",                 ["04_quality_check.py"]),
    ("04b Luckor ur årsredovisningar",       ["04b_ifyllnad.py"]),
    ("03c Point-in-time-urval ur Nasdaqs listor", ["03c_pit_urval.py"]),
]
# Körs en gång per urval (URVAL=pit är huvudanalysen, URVAL=gammalt jämförelsen)
PER_URVAL = [
    ("05 Reverse DCF, bas",                  ["05_reverse_dcf.py"]),
    ("05 Reverse DCF, utan grupp B",         ["05_reverse_dcf.py", "--exclude-group", "B", "--tag", "utan_B"]),
    ("05 Reverse DCF, räntegolv 2 %",        ["05_reverse_dcf.py", "--rantegolv", "0.02", "--tag", "rf_golv_2pct"]),
    ("05 Reverse DCF, fast premie 6 %",      ["05_reverse_dcf.py", "--fast-premie", "--tag", "mrp_fast_6pct"]),
    ("05 Reverse DCF, evig tillväxt 1 %",    ["05_reverse_dcf.py", "--evig-tillvaxt", "0.01", "--tag", "evig_1pct"]),
    ("05 Reverse DCF, evig tillväxt 3 %",    ["05_reverse_dcf.py", "--evig-tillvaxt", "0.03", "--tag", "evig_3pct"]),
    ("05 Reverse DCF, historisk ROIC",       ["05_reverse_dcf.py", "--terminal-roic-historisk", "--tag", "roic_hist"]),
    ("05 Reverse DCF, historisk ROIC, g 1 %", ["05_reverse_dcf.py", "--terminal-roic-historisk",
                                               "--evig-tillvaxt", "0.01", "--tag", "roic_hist_1pct"]),
    ("05 Reverse DCF, historisk ROIC, g 3 %", ["05_reverse_dcf.py", "--terminal-roic-historisk",
                                               "--evig-tillvaxt", "0.03", "--tag", "roic_hist_3pct"]),
    ("05 Reverse DCF, horisont 5 år",        ["05_reverse_dcf.py", "--horisont", "5", "--tag", "horisont_5"]),
    ("05 Reverse DCF, Scania och ICA med hela tillväxten", ["05_reverse_dcf.py", "--full-tillvaxt",
                                               "SCVb.ST^F14,ICAA.ST^A22", "--tag", "full_tillvaxt_scania_ica"]),
    ("06 Periodanalys",                      ["06_period_analysis.py"]),
    ("07 Robusthet",                         ["07_robustness.py"]),
    ("08 Överlevnadsbias",                   ["08_survivorship.py"]),
    ("11 Regression med dummyvariabler",     ["11_regression.py"]),
    ("12 Residualanalys",                    ["12_residualanalys.py"]),
    ("13 Portföljtest med alfa",             ["13_portfoljer.py"]),
    ("14 Persistens (AR(1))",                ["14_persistens.py"]),
    ("18 Tilläggsanalyser",                  ["18_tillagg.py"]),
]
# Gamla urvalet först, så att point-in-time (huvudanalysen) skriver figurerna sist.
URVAL_ORDNING = ["gammalt", "pit"]
SLUT = [
    ("19 Jämförelse mellan urvalen",         ["19_jamforelse.py"]),
    ("20 Före och efter slutgranskningen",   ["20_fore_efter.py"]),
    ("15 Resultatrapport (HTML)",            ["15_rapport.py"]),
    ("09 Sammanfattning (Excel)",            ["09_sammanfattning.py"]),
    ("10 Figurer",                           ["10_figurer.py"]),
    ("16 Rådata som Excel (1_data/DATA.xlsx)", ["16_data_excel.py"]),
    ("21 Resultat på engelska (RESULTS_FOR_THESIS.md)", ["21_results_for_thesis.py"]),
    ("17 PDF:er",                            ["17_pdf.py"]),
]


def kor(namn, cmd, urval="pit"):
    print(f"\n=== {namn}" + (f" [{urval}]" if cmd[0][:2] in TYST + ("06", "07", "08", "18") else "") + " ===",
          flush=True)
    env = {**os.environ, "URVAL": urval,
           "PYTHONPYCACHEPREFIX": str(KOD.parent / "teknik" / "__pycache__")}  # ingen cache i 2_kod
    r = subprocess.run([PY, str(KOD / cmd[0]), *cmd[1:]], cwd=KOD.parent, env=env,
                       stdout=subprocess.DEVNULL if cmd[0][:2] in TYST else None)
    if r.returncode != 0:
        sys.exit(f"\nSteget '{namn}' ({urval}) misslyckades. Inget efter det har körts.")


TYST = ("05", "11", "12", "13", "14")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hamta-data", action="store_true", help="hämta ny data från LSEG först (steg 03)")
    args = ap.parse_args()
    hamta = [("03 Hämta data från LSEG", ["03_fetch_all.py"]),
             ("03b Hämta tilläggsdata (bransch, förvärv, kort ränta)", ["03b_hamta_tillagg.py"])]
    for namn, cmd in (hamta if args.hamta_data else []) + FORBEREDELSE:
        kor(namn, cmd)
    for urval in URVAL_ORDNING:
        for namn, cmd in PER_URVAL:
            kor(namn, cmd, urval)
    for namn, cmd in SLUT:
        kor(namn, cmd)
    print("\nKlart. Öppna LÄS_MIG_FÖRST.pdf eller 3_resultat/RESULTATRAPPORT.pdf")


if __name__ == "__main__":
    main()
