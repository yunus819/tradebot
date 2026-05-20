from __future__ import annotations


def position_size_by_risk(equity: float, risk_per_trade: float, entry: float, stop_loss: float) -> float:
    risk_usdt = equity * risk_per_trade
    per_unit_risk = abs(entry - stop_loss)
    if per_unit_risk <= 0:
        return 0.0
    return risk_usdt / per_unit_risk


def clamp_notional_by_leverage(size: float, entry: float, equity: float, max_leverage: float) -> float:
    max_notional = equity * max_leverage
    notional = size * entry
    if notional <= max_notional:
        return size
    return max_notional / entry

