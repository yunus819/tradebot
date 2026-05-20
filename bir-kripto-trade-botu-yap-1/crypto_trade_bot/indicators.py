from __future__ import annotations

from statistics import mean

from crypto_trade_bot.models import Candle, TrendState


def ema(values: list[float], period: int) -> list[float]:
    if not values:
        return []
    multiplier = 2 / (period + 1)
    output = [values[0]]
    for value in values[1:]:
        output.append((value - output[-1]) * multiplier + output[-1])
    return output


def classify_ema_trend(candles: list[Candle]) -> tuple[TrendState, float, float, float]:
    closes = [c.close for c in candles]
    if len(closes) < 200:
        raise ValueError("EMA200 icin en az 200 mum gerekli.")

    ema20 = ema(closes, 20)[-1]
    ema50 = ema(closes, 50)[-1]
    ema200 = ema(closes, 200)[-1]
    price = closes[-1]

    if price > ema50 > ema200 and ema20 > ema50:
        return TrendState.BULLISH, ema20, ema50, ema200
    if price < ema50 < ema200 and ema20 < ema50:
        return TrendState.BEARISH, ema20, ema50, ema200
    return TrendState.NEUTRAL, ema20, ema50, ema200


def volume_spike(candles: list[Candle], lookback: int = 20, multiplier: float = 1.6) -> bool:
    if len(candles) < lookback + 1:
        return False
    baseline = mean([c.volume for c in candles[-lookback - 1 : -1]])
    return baseline > 0 and candles[-1].volume >= baseline * multiplier


def recent_swings(candles: list[Candle], left_right: int = 2) -> tuple[list[tuple[int, float]], list[tuple[int, float]]]:
    highs: list[tuple[int, float]] = []
    lows: list[tuple[int, float]] = []
    for index in range(left_right, len(candles) - left_right):
        window = candles[index - left_right : index + left_right + 1]
        current = candles[index]
        if current.high == max(c.high for c in window):
            highs.append((index, current.high))
        if current.low == min(c.low for c in window):
            lows.append((index, current.low))
    return highs, lows


def classify_market_structure(candles: list[Candle]) -> TrendState:
    highs, lows = recent_swings(candles)
    if len(highs) < 2 or len(lows) < 2:
        return TrendState.NEUTRAL

    last_highs = highs[-2:]
    last_lows = lows[-2:]
    higher_high = last_highs[-1][1] > last_highs[-2][1]
    higher_low = last_lows[-1][1] > last_lows[-2][1]
    lower_high = last_highs[-1][1] < last_highs[-2][1]
    lower_low = last_lows[-1][1] < last_lows[-2][1]

    if higher_high and higher_low:
        return TrendState.BULLISH
    if lower_high and lower_low:
        return TrendState.BEARISH
    return TrendState.NEUTRAL


def detect_liquidity_sweep(candles: list[Candle], lookback: int = 30, tolerance: float = 0.0015) -> tuple[bool, bool]:
    if len(candles) < lookback + 2:
        return False, False

    previous = candles[-lookback - 1 : -1]
    last = candles[-1]
    prior_high = max(c.high for c in previous)
    prior_low = min(c.low for c in previous)

    swept_high = last.high > prior_high * (1 - tolerance) and last.close < prior_high
    swept_low = last.low < prior_low * (1 + tolerance) and last.close > prior_low
    return swept_high, swept_low

