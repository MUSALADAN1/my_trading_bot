# bot_core/strategies/sma_crossover.py
"""
SMA Crossover strategy example integrated with risk manager (ATR-based stop + position sizing).

This module exposes `handle_signal` which takes:
 - df_recent: pd.DataFrame with columns ['high','low','close'] (at least atr_period+1 rows)
 - symbol: str e.g. 'EUR/USD'
 - side: "long" or "short"
 - account_info: dict with 'equity' (float) and optional 'account_currency'
 - config: dict with strategy params (risk_fraction, atr_period, atr_multiplier, pip_size, etc.)

It returns a dict with entry order details or None when not placed.
"""

from typing import Optional, Dict, Any
import logging
import pandas as pd

from bot_core.utils import risk_manager as rm

logger = logging.getLogger(__name__)


def handle_signal(df_recent: pd.DataFrame,
                  symbol: str,
                  side: str,
                  account_info: Dict[str, Any],
                  config: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Evaluate signal and submit order sized by risk manager with ATR stop.
    """
    # config defaults
    risk_frac = float(config.get("risk_fraction", 0.01))
    atr_period = int(config.get("atr_period", 14))
    atr_multiplier = float(config.get("atr_multiplier", 3.0))
    pip_size = float(config.get("pip_size", 0.0001))
    lot_size_units = int(config.get("lot_size_units", 100000))
    min_lot = float(config.get("min_lot", 0.01))
    lot_step = float(config.get("lot_step", 0.01))
    conversion_rate = float(config.get("conversion_rate", 1.0))  # if account currency differs
    
    equity = float(account_info.get("equity", 10000.0))

    # Basic checks
    if df_recent is None or len(df_recent) < max(atr_period, 3):
        logger.warning("Not enough data to compute ATR or make decision")
        return None

    # compute ATR
    atr_series = rm.compute_atr(df_recent, period=atr_period, high_col="high", low_col="low", close_col="close")
    atr_val = float(atr_series.iloc[-1])
    if atr_val <= 0 or pd.isna(atr_val):
        logger.warning("ATR invalid: %s", atr_val)
        return None

    # determine entry price (last close)
    entry_price = float(df_recent["close"].iloc[-1])

    # compute stop price using ATR
    stop_price = rm.compute_atr_stop(entry_price=entry_price, atr_value=atr_val, atr_multiplier=atr_multiplier, direction=side)

    # compute stop distance in pips
    stop_pips = rm.price_to_pips(entry_price - stop_price, pip_size=pip_size)
    if stop_pips <= 0:
        logger.warning("Computed stop pips <= 0, skipping trade")
        return None

    # pip value per standard lot in account currency
    pip_val = rm.pip_value_per_lot(lot_size_units=lot_size_units, pip_size=pip_size, conversion_rate=conversion_rate)

    # compute lots using risk manager
    lots = rm.position_size_by_risk(equity=equity, risk_fraction=risk_frac, stop_pips=stop_pips, pip_value_one_lot=pip_val, min_lot=min_lot, lot_step=lot_step)
    if lots <= 0:
        logger.info("Position size computed as 0 lots (too small given min_lot/risk), skipping")
        return None

    # build order dict (adapter-specific translation later)
    order = {
        "symbol": symbol,
        "side": side,
        "type": "market",
        "lots": lots,
        "entry_price": entry_price
    }
    # stop/target details
    order["stop_price"] = stop_price
    if "profit_pips" in config:
        order["take_profit"] = entry_price + (config["profit_pips"] * pip_size if side.lower().startswith("l") else -config["profit_pips"] * pip_size)

    # NOTE: replace following calls with your order manager / broker adapter calls:
    # send_order_to_adapter(order)
    # place_stop_order(order["symbol"], "sell" if side=="long" else "buy", lots, stop_price)
    # optionally place OCO using adapter

    logger.info("Prepared order: %s", order)
    return order
