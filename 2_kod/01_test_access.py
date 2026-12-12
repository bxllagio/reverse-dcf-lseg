"""
STEG 1: Kontrollera åtkomst.

Hämtar Volvo B:s omsättning (MSEK) för räkenskapsåren 2004-2025.
Fristående skript: fungerar både i CodeBook och lokalt.
"""
# Hitta hjälpfilerna i teknik/ (config, modell, LSEG-inloggning) oavsett var skriptet körs från.
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "teknik"))
import lseg.data as ld

RIC = "VOLVb.ST"

try:
    # desktop session: pratar med Workspace på din dator. I projektet hämtas app key
    # och port via teknik/lseg_utils.py. I CodeBook (utan teknik/) räcker ld.open_session().
    try:
        from lseg_utils import open_session, setup_logging
        session = open_session(setup_logging("01_test_access"))
    except ImportError:
        session = ld.open_session()
    if session.open_state != ld.OpenState.Opened:
        raise RuntimeError("sessionen öppnades inte (se felmeddelandet ovan)")
    print("Session öppnad.")
except Exception as exc:
    print("Kunde inte öppna session:", exc)
    print("1) Är Workspace igång och är du inloggad?")
    print("2) Lokalt: finns lseg-data.config.json med din app key? (se README)")
    raise SystemExit(1)

try:
    df = ld.get_data(
        universe=[RIC],
        fields=["TR.Revenue", "TR.Revenue.periodenddate", "TR.Revenue.currency"],
        parameters={"SDate": "0", "EDate": "-22", "Period": "FY0",
                    "Frq": "FY", "Curn": "SEK", "Scale": 6},
    )
    print(df.to_string())
    print(f"\nAntal år med data: {df.iloc[:, 1].notna().sum()}")
except Exception as exc:
    msg = str(exc)
    print("Anropet misslyckades:", msg)
    if "403" in msg or "forbidden" in msg.lower():
        print("403: din licens saknar troligen API-åtkomst. Prova i CodeBook, "
              "eller kontakta biblioteket/LSEG-ansvarig på SBS.")
    elif "app" in msg.lower() and "key" in msg.lower():
        print("App key saknas/fel: skapa en via APPKEY i Workspace (se README).")
finally:
    ld.close_session()
