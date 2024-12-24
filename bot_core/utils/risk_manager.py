# bot_core/utils/risk_manager.py
"""
Risk manager utilities for position sizing and ATR-based stops.

Features:
- compute_atr(df, period=14): returns ATR series
- pip_value(per_lot=100000, pip_size=0.0001, quote_currency='USD', conversion_rate=1.0):
    estimate pip USD value (if account currency differs, provide conversion_rate)
- position_size_by_risk(equity, risk_fraction, stop_pips, pip_value_per_lot, lot_size_units=100000):
    returns number_of_lots (float)
- compute_atr_stop(entry_price, atr, atr_multiplier, direction):
    returns suggested stop price (stop below entry for long, above for short)
- helper: price_to_pips(distance, pip_size)
Notes:
- This code assumes `pip_size` and `lot_size_units` are defined per-pair; adapt to pair-specific logic if required.
"""

from typing import Union
import pandas as pd
import numpy as np


def compute_atr(df: pd.DataFrame, period: int = 14,
                high_col: str = "high", low_col: str = "low", close_col: str = "close") -> pd.Series:
    """
    Compute Average True Range (ATR) from OHLC series.
    df: DataFrame with high/low/close columns
    returns: pd.Series aligned with df index (first values will be NaN until enough samples)
    """
    high = df[high_col]
    low = df[low_col]
    close = df[close_col]

    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(period, min_periods=1).mean()  # simple moving average ATR
    return atr


def pip_value_per_lot(lot_size_units: int = 100000, pip_size: float = 0.0001, conversion_rate: float = 1.0) -> float:
    """
    Approximate pip value per one standard lot expressed in account currency.
    - lot_size_units: e.g., 100000 for standard FX lot
    - pip_size: 0.0001 for most pairs, 0.01 for JPY pairs
    - conversion_rate: if quote currency != account currency, multiply by conversion_rate (e.g., USD conversion)
    Example: USD-quoted pair, lot_size=100000, pip_size=0.0001 => pip value = 100000 * 0.0001 = 10 USD/pip
    """
    return lot_size_units * pip_size * conversion_rate


def position_size_by_risk(equity: float,
                          risk_fraction: float,
                          stop_pips: float,
                          pip_value_one_lot: float,
                          min_lot: float = 0.01,
                          lot_step: float = 0.01) -> float:
    """
    Calculate lots to risk 'risk_fraction' of equity given a stop distance in pips.

    Returns lots (float). Rounds down to nearest lot_step and respects min_lot.
    """
    if stop_pips <= 0 or pip_value_one_lot <= 0:
        return 0.0
    risk_amount = equity * risk_fraction
    # USD risk per lot = stop_pips * pip_value_one_lot
    risk_per_lot = stop_pips * pip_value_one_lot
    if risk_per_lot <= 0:
        return 0.0
    raw_lots = risk_amount / risk_per_lot
    # round down to nearest lot_step
    lots = np.floor(raw_lots / lot_step) * lot_step
    if lots < min_lot:
        return 0.0
    return float(lots)


def compute_atr_stop(entry_price: float, atr_value: float, atr_multiplier: float = 3.0, direction: str = "long") -> float:
    """
    Compute a stop price based on ATR.
    - direction: "long" or "short"
    - For long: stop = entry_price - atr_multiplier * atr_value
    - For short: stop = entry_price + atr_multiplier * atr_value
    """
    distance = atr_multiplier * atr_value
    if direction.lower().startswith("l"):
        return float(entry_price - distance)
    else:
        return float(entry_price + distance)


def price_to_pips(price_diff: float, pip_size: float = 0.0001) -> float:
    """
    Convert a price difference into pips (as float).
    Example: price_diff=0.0050, pip_size=0.0001 -> returns 50 pips.
    """
    if pip_size <= 0:
        return 0.0
    return abs(price_diff) / pip_size
