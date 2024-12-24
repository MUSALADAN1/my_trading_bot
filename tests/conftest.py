# tests/conftest.py
import os, sys, types
import pytest

@pytest.fixture(autouse=True)
def maybe_mock_mt5(monkeypatch):
    # If real MT5 tests are not enabled, provide a fake module
    if os.getenv("RUN_MT5_TESTS", "0") != "1":
        fake = types.SimpleNamespace()
        # minimal API used by your tests - extend as needed
        def initialize(path=None):
            print("[mt5 mock] initialize called path=", path)
            return True
        def shutdown():
            print("[mt5 mock] shutdown")
            return True
        def last_error():
            return (0, "OK - mocked")
        fake.initialize = initialize
        fake.shutdown = shutdown
        fake.last_error = last_error
        # register as module used by code (MetaTrader5)
        sys.modules['MetaTrader5'] = fake
        # sometimes code does `import mt5`; register that too
        sys.modules['mt5'] = fake
        # Also monkeypatch imported mt5 symbols if code imports directly
        monkeypatch.setitem(sys.modules, 'MetaTrader5', fake)
        monkeypatch.setitem(sys.modules, 'mt5', fake)
    yield
