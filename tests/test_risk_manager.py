# tests/test_risk_manager.py
import pandas as pd
import numpy as np
import pytest
from bot_core.utils import risk_manager as rm

def make_ohlc():
    data = {
        "high": [1.1000, 1.1010, 1.1020, 1.1035, 1.1040, 1.1050],
        "low":  [1.0980, 1.0990, 1.1000, 1.1010, 1.1020, 1.1030],
        "close":[1.0990, 1.1005, 1.1015, 1.1025, 1.1030, 1.1040]
    }
    return pd.DataFrame(data)

def test_atr_basic():
    df = make_ohlc()
    atr = rm.compute_atr(df, period=3)
    assert isinstance(atr, pd.Series)
    # ATR should be positive and finite
    assert (atr.dropna() > 0).all()

def test_pip_value_and_position_size():
    pip_val = rm.pip_value_per_lot(lot_size_units=100000, pip_size=0.0001, conversion_rate=1.0)
    assert pytest.approx(pip_val, rel=1e-6) == 10.0  # 10 USD per pip per standard lot for USD-quoted
    # If equity $10,000, risk 1% = $100, stop 50 pips -> lots = 100 / (50 * 10) = 0.2
    lots = rm.position_size_by_risk(equity=10000, risk_fraction=0.01, stop_pips=50, pip_value_one_lot=pip_val, min_lot=0.01, lot_step=0.01)
    assert pytest.approx(lots, rel=1e-6) == 0.2

def test_atr_stop_computation():
    df = make_ohlc()
    atr = rm.compute_atr(df, period=3).iloc[-1]
    entry = 1.1050
    stop_long = rm.compute_atr_stop(entry_price=entry, atr_value=atr, atr_multiplier=2.5, direction="long")
    # stop must be less than entry for long
    assert stop_long < entry
    stop_short = rm.compute_atr_stop(entry_price=entry, atr_value=atr, atr_multiplier=2.5, direction="short")
    assert stop_short > entry
