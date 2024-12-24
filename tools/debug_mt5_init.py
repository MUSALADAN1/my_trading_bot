# tools/debug_mt5_init.py
import os, sys, time

print("Python exe:", sys.executable)
print("CWD:", os.getcwd())
print("ENV MT5_TERMINAL_PATH:", os.getenv("MT5_TERMINAL_PATH"))
print("ENV MT5_LOGIN:", os.getenv("MT5_LOGIN"))
print("ENV RUN_MT5_TESTS:", os.getenv("RUN_MT5_TESTS"))

try:
    import MetaTrader5 as mt5
except Exception as e:
    print("Import MetaTrader5 failed:", e)
    print("If MetaTrader5 not installed, install with: pip install MetaTrader5")
    raise SystemExit(1)

def try_init(path=None):
    print("Attempting mt5.initialize(path=%r) ..." % path)
    ok = mt5.initialize(path) if path else mt5.initialize()
    print("initialize returned:", ok)
    try:
        err = mt5.last_error()
        print("mt5.last_error():", err)
    except Exception as e:
        print("Could not call mt5.last_error():", e)
    return ok

# try using env var path
path = os.getenv("MT5_TERMINAL_PATH")
if path:
    try_init(path)
else:
    try_init()

print("Done. If initialize failed, check path, install, and run terminal manually.")
