# bot_core/adapters/logging_adapter.py
"""
Non-invasive logging adapter wrapper.
Wraps a real adapter module and intercepts order_send / create_order calls to log to SQLite.
Usage: configure your bot to use adapter 'bot_core.adapters.logging_adapter' and set REAL_ADAPTER env var to e.g. 'bot_core.adapters.mt5_adapter'.
"""
import os, importlib, sqlite3, json, time
from pathlib import Path

DB_PATH = os.getenv("TRADE_DB", str(Path.cwd() / "trades_demo.sqlite"))
REAL_ADAPTER = os.getenv("REAL_ADAPTER", "bot_core.adapters.mt5_adapter")
# dynamic import of real adapter
_real = importlib.import_module(REAL_ADAPTER)

# ensure DB and table
_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
_cursor = _conn.cursor()
_cursor.execute("""
CREATE TABLE IF NOT EXISTS orders_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL,
  adapter TEXT,
  request TEXT,
  result TEXT
)
""")
_conn.commit()

def _log(request: dict, result: dict):
    try:
        _cursor.execute("INSERT INTO orders_log (ts, adapter, request, result) VALUES (?, ?, ?, ?)",
                        (time.time(), REAL_ADAPTER, json.dumps(request), json.dumps(result)))
        _conn.commit()
    except Exception as e:
        # never raise in adapter
        print("logging_adapter: failed to write log:", e)

# expose wrapper functions commonly named in adapters
def initialize(*args, **kwargs):
    return getattr(_real, "mt5_initialize", getattr(_real, "initialize", lambda *a, **k: True))(*args, **kwargs)

def shutdown(*args, **kwargs):
    try:
        return getattr(_real, "mt5_shutdown", getattr(_real, "shutdown", lambda *a, **k: None))(*args, **kwargs)
    finally:
        # keep DB open; do not close to allow further logs
        pass

def send_market_order(*args, **kwargs):
    """
    Generic wrapper: translates to real adapter send_market_order if available, logs request/result.
    We'll try to support both mt5_adapter.send_market_order or adapter.order_send(request).
    """
    # try common signature
    try:
        if hasattr(_real, "send_market_order"):
            req = {"args": args, "kwargs": kwargs}
            res = _real.send_market_order(*args, **kwargs)
            # convert result to serializable dict if it is object
            try:
                result_out = res._asdict() if hasattr(res, "_asdict") else (res if isinstance(res, dict) else repr(res))
            except Exception:
                result_out = repr(res)
            _log(req, result_out)
            return res
        elif hasattr(_real, "order_send"):
            # if user passed already-built request in kwargs or args[0]
            request = kwargs.get("request") or (args[0] if args else None)
            res = _real.order_send(request)
            try:
                result_out = res._asdict() if hasattr(res, "_asdict") else (res if isinstance(res, dict) else repr(res))
            except Exception:
                result_out = repr(res)
            _log(request, result_out)
            return res
        else:
            raise AttributeError("Underlying adapter does not expose send_market_order or order_send")
    except Exception as e:
        _log({"args": args, "kwargs": kwargs}, {"error": str(e)})
        raise

# fallback proxies: forward any other attribute/function access to real adapter
def __getattr__(name):
    return getattr(_real, name)
