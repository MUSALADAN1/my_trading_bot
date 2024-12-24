"""
MT5 connectivity test.
Usage:
  - set environment variables MT5_LOGIN, MT5_PASSWORD, MT5_SERVER (or create .env)
  - run: python scripts/mt5_connect_test.py
Prints MT5 version, account info, symbol info and a recent tick for the test symbol.
"""
# scripts/mt5_connect_test.py (top of file)
# scripts/mt5_connect_test.py (add near top)
import os
import pytest

# Avoid running the MT5 integration tests unless explicitly enabled.
# Default: skip on CI and developer machines. To enable set RUN_MT5_TESTS=1



# Only run this module's tests when RUN_MT5_TESTS=1 (safe default is to skip)
if os.getenv("RUN_MT5_TESTS", "0") != "1":
    pytest.skip("Skipping MT5 integration tests (set RUN_MT5_TESTS=1 to enable)", allow_module_level=True)
from pathlib import Path

# try to load .env automatically if present
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except Exception:
    pass

try:
    import MetaTrader5 as mt5
except Exception as e:
    print("ERROR: failed to import MetaTrader5:", e)
    raise

MT5_LOGIN = os.getenv("MT5_LOGIN")
MT5_PASSWORD = os.getenv("MT5_PASSWORD")
MT5_SERVER = os.getenv("MT5_SERVER")
MT5_TERMINAL = os.getenv("MT5_TERMINAL_PATH")
symbol = os.getenv("MT5_TEST_SYMBOL", "EURUSD")

print("== MT5 Connect Test ==")
print("MT5_LOGIN:", "SET" if MT5_LOGIN else "NOT SET")
print("MT5_SERVER:", MT5_SERVER)
print("MT5_TERMINAL_PATH:", MT5_TERMINAL)
print("Test symbol:", symbol)
print("Initializing MT5...")

# Attempt initialization
try:
    if MT5_TERMINAL:
        ok = mt5.initialize(path=MT5_TERMINAL,
                            login=int(MT5_LOGIN) if MT5_LOGIN else None,
                            password=MT5_PASSWORD, server=MT5_SERVER)
    else:
        ok = mt5.initialize(login=int(MT5_LOGIN) if MT5_LOGIN else None,
                            password=MT5_PASSWORD, server=MT5_SERVER)
except Exception as e:
    print("MT5 initialize() raised an exception:", e)
    raise

if not ok:
    err = mt5.last_error()
    print("MT5 initialize() failed:", err)
    mt5.shutdown()
    raise SystemExit(1)

print("MT5 initialized. version:", mt5.version())

# show account info
acct = mt5.account_info()
print("Account info:", acct)

# ensure symbol is visible and show symbol/tick info
if not mt5.symbol_select(symbol, True):
    print("symbol_select failed:", mt5.last_error())
else:
    info = mt5.symbol_info(symbol)
    tick = mt5.symbol_info_tick(symbol)
    print("Symbol info:", {
        "name": info.name if info else None,
        "point": info.point if info else None,
        "digits": info.digits if info else None,
        "trade_contract_size": getattr(info, 'trade_contract_size', None) if info else None,
        "volume_min": getattr(info, 'volume_min', None) if info else None,
        "volume_step": getattr(info, 'volume_step', None) if info else None
    })
    print("Latest tick:", tick)

print("Shutting down MT5 connection.")
mt5.shutdown()
print("Done.")