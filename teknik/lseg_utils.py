"""Gemensamma hjälpfunktioner: loggning, session, säkra anrop med omförsök."""
import logging
import time
import warnings

warnings.filterwarnings("ignore", category=FutureWarning)   # brus inifrån lseg-data

import lseg.data as ld

import config


def setup_logging(name: str) -> logging.Logger:
    """Loggar både till skärmen och till logs/<name>.log."""
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        fh = logging.FileHandler(config.LOG_DIR / f"{name}.log", encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        logger.addHandler(fh)
        logger.addHandler(sh)
    return logger


def find_workspace_url():
    """Workspace byter port (9000-9010) vid omstart. Hitta den som svarar redo."""
    import json
    import urllib.request
    for port in range(9000, 9011):
        url = f"http://127.0.0.1:{port}"
        try:
            with urllib.request.urlopen(f"{url}/api/status", timeout=1) as r:
                if json.load(r).get("statusCode") == "ST_PROXY_READY":
                    return url
        except Exception:
            continue
    return None


def open_session(log: logging.Logger):
    """Öppnar desktop session (Workspace måste vara igång och inloggat)."""
    # App key ligger i teknik/lseg-data.config.json. lseg-data letar annars bara i
    # arbetskatalogen, så nyckeln sätts här oavsett varifrån skriptet körs.
    import json
    if config.LSEG_CONFIG_JSON.exists():
        ws = json.loads(config.LSEG_CONFIG_JSON.read_text())["sessions"]["desktop"]["workspace"]
        ld.get_config()["sessions.default"] = "desktop.workspace"
        ld.get_config()["sessions.desktop.workspace.app-key"] = ws.get("app-key", "")
    url = find_workspace_url()
    if url:
        ld.get_config()["sessions.desktop.workspace.base-url"] = url
        log.info("Workspace svarar på %s", url)
    else:
        log.warning("Hittade ingen Workspace på port 9000-9010. Är den igång och inloggad?")
    try:
        session = ld.open_session()
        if session.open_state != ld.OpenState.Opened:
            raise RuntimeError("sessionen öppnades inte (se felmeddelandet ovan)")
    except Exception as exc:
        log.error("Kunde inte öppna session: %s", exc)
        log.error("Kontrollera: Workspace igång och inloggat? App key i "
                  "lseg-data.config.json? Se README, steg 1.")
        raise
    log.info("Session öppnad (lseg-data %s)", getattr(ld, "__version__", "?"))
    return session


def safe_get_data(universe, fields, parameters=None, log=None, label=""):
    """ld.get_data med paus, omförsök och tydlig loggning. Returnerar None vid fel."""
    for attempt in range(1, config.MAX_RETRIES + 1):
        try:
            df = ld.get_data(universe=universe, fields=fields, parameters=parameters or {})
            time.sleep(config.PAUSE_SECONDS)
            if df is None or df.empty:
                log.warning("%s: tomt svar", label)
                return None
            return df
        except Exception as exc:
            wait = config.PAUSE_SECONDS * 2 ** attempt
            log.warning("%s: försök %d/%d misslyckades (%s). Väntar %d s.",
                        label, attempt, config.MAX_RETRIES, exc, wait)
            time.sleep(wait)
    log.error("%s: gav upp efter %d försök", label, config.MAX_RETRIES)
    return None


def safe_get_history(universe, fields=None, interval="monthly", start=None, end=None,
                     log=None, label=""):
    """ld.get_history med samma felhantering som safe_get_data."""
    for attempt in range(1, config.MAX_RETRIES + 1):
        try:
            df = ld.get_history(universe=universe, fields=fields, interval=interval,
                                start=start, end=end)
            time.sleep(config.PAUSE_SECONDS)
            if df is None or df.empty:
                log.warning("%s: tomt svar", label)
                return None
            return df
        except Exception as exc:
            wait = config.PAUSE_SECONDS * 2 ** attempt
            log.warning("%s: försök %d/%d misslyckades (%s). Väntar %d s.",
                        label, attempt, config.MAX_RETRIES, exc, wait)
            time.sleep(wait)
    log.error("%s: gav upp efter %d försök", label, config.MAX_RETRIES)
    return None


def batches(items, size):
    """Delar en lista i omgångar om `size` element."""
    for i in range(0, len(items), size):
        yield items[i:i + size]
