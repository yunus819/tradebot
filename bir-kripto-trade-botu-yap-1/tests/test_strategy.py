from crypto_trade_bot.indicators import classify_ema_trend, detect_liquidity_sweep
from crypto_trade_bot.models import Candle, DerivativesSnapshot, TrendState
from crypto_trade_bot.strategy import build_signal


def candle(index: int, close: float, volume: float = 100.0) -> Candle:
    return Candle(
        timestamp=index,
        open=close - 0.5,
        high=close + 1,
        low=close - 1,
        close=close,
        volume=volume,
    )


def test_classify_ema_trend_bullish():
    candles = [candle(i, 100 + i * 0.5) for i in range(240)]
    trend, _, _, _ = classify_ema_trend(candles)
    assert trend is TrendState.BULLISH


def test_detect_liquidity_sweep_low():
    candles = [candle(i, 100) for i in range(35)]
    candles[-2] = Candle(33, 100, 101, 95, 100, 100)
    candles[-1] = Candle(34, 100, 101, 94, 96, 200)
    swept_high, swept_low = detect_liquidity_sweep(candles, lookback=30)
    assert not swept_high
    assert swept_low


def test_build_signal_waits_under_threshold():
    market_data = {
        "15m": [candle(i, 100 + i * 0.2) for i in range(240)],
        "1h": [candle(i, 100 + i * 0.2) for i in range(240)],
        "4h": [candle(i, 100 + i * 0.2) for i in range(240)],
    }
    signal = build_signal(
        "BTC/USDT:USDT",
        market_data,
        DerivativesSnapshot(),
        min_score=85,
        equity=1000,
        risk_per_trade=0.01,
        max_leverage=3,
    )
    assert signal.direction is None
    assert signal.score < 85

