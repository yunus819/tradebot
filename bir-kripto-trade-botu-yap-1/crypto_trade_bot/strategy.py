from __future__ import annotations

from crypto_trade_bot.indicators import (
    classify_ema_trend,
    classify_market_structure,
    detect_liquidity_sweep,
    recent_swings,
    volume_spike,
)
from crypto_trade_bot.models import Candle, DerivativesSnapshot, Signal, TimeframeAnalysis, TrendState
from crypto_trade_bot.risk import clamp_notional_by_leverage, position_size_by_risk


def analyze_timeframe(timeframe: str, candles: list[Candle]) -> TimeframeAnalysis:
    trend, ema20, ema50, ema200 = classify_ema_trend(candles)
    structure = classify_market_structure(candles)
    strong_volume = volume_spike(candles)
    swept_high, swept_low = detect_liquidity_sweep(candles)

    notes: list[str] = []
    if trend is TrendState.BULLISH:
        notes.append("Fiyat EMA20/50/200 uzerinde bullish.")
    elif trend is TrendState.BEARISH:
        notes.append("Fiyat EMA20/50/200 altinda bearish.")
    if structure is not TrendState.NEUTRAL:
        notes.append(f"Market structure {structure.value}.")
    if strong_volume:
        notes.append("Son mumda volume spike var.")
    if swept_low:
        notes.append("Asagi likidite sweep sonrasi geri donus var.")
    if swept_high:
        notes.append("Yukari likidite sweep sonrasi geri donus var.")

    return TimeframeAnalysis(
        timeframe=timeframe,
        trend=trend,
        structure=structure,
        ema20=ema20,
        ema50=ema50,
        ema200=ema200,
        volume_spike=strong_volume,
        swept_high=swept_high,
        swept_low=swept_low,
        last_close=candles[-1].close,
        notes=notes,
    )


def score_direction(
    direction: str,
    reports: list[TimeframeAnalysis],
    derivatives: DerivativesSnapshot,
) -> tuple[int, list[str]]:
    expected = TrendState.BULLISH if direction == "long" else TrendState.BEARISH
    opposite_sweep = "swept_low" if direction == "long" else "swept_high"
    reasons: list[str] = []
    score = 0

    trend_hits = sum(1 for report in reports if report.trend is expected)
    if trend_hits >= 2:
        score += 20
        reasons.append(f"{trend_hits}/3 zaman diliminde trend {expected.value}.")

    structure_hits = sum(1 for report in reports if report.structure is expected)
    if structure_hits >= 2:
        score += 20
        reasons.append(f"{structure_hits}/3 zaman diliminde market structure {expected.value}.")

    if any(report.volume_spike for report in reports):
        score += 15
        reasons.append("Volume spike hareketi destekliyor.")

    if any(getattr(report, opposite_sweep) for report in reports):
        score += 20
        reasons.append("Likidite sweep sonrasi yon teyidi var.")

    if derivatives.price_change is not None and derivatives.open_interest_change is not None:
        oi_supports_long = derivatives.price_change > 0 and derivatives.open_interest_change > 0
        oi_supports_short = derivatives.price_change < 0 and derivatives.open_interest_change > 0
        if (direction == "long" and oi_supports_long) or (direction == "short" and oi_supports_short):
            score += 15
            reasons.append("Open interest yeni pozisyon girisini destekliyor.")

    if derivatives.funding_rate is not None:
        funding = derivatives.funding_rate
        healthy_long = direction == "long" and -0.0005 <= funding <= 0.0008
        healthy_short = direction == "short" and -0.0008 <= funding <= 0.0005
        if healthy_long or healthy_short:
            score += 10
            reasons.append("Funding asiri kalabalik degil.")

    return score, reasons


def build_signal(
    symbol: str,
    market_data: dict[str, list[Candle]],
    derivatives: DerivativesSnapshot,
    min_score: int,
    equity: float,
    risk_per_trade: float,
    max_leverage: float,
) -> Signal:
    reports = [analyze_timeframe(timeframe, candles) for timeframe, candles in market_data.items()]
    long_score, long_reasons = score_direction("long", reports, derivatives)
    short_score, short_reasons = score_direction("short", reports, derivatives)

    direction = None
    score = max(long_score, short_score)
    reasons = long_reasons if long_score >= short_score else short_reasons
    if score >= min_score:
        direction = "long" if long_score >= short_score else "short"

    entry = reports[0].last_close
    stop_loss = None
    take_profit = None
    position_size = None

    if direction:
        base_candles = next(iter(market_data.values()))
        _, lows = recent_swings(base_candles)
        highs, _ = recent_swings(base_candles)
        if direction == "long" and lows:
            stop_loss = lows[-1][1]
            risk = entry - stop_loss
            take_profit = entry + risk * 2 if risk > 0 else None
        elif direction == "short" and highs:
            stop_loss = highs[-1][1]
            risk = stop_loss - entry
            take_profit = entry - risk * 2 if risk > 0 else None

        if stop_loss and take_profit:
            raw_size = position_size_by_risk(equity, risk_per_trade, entry, stop_loss)
            position_size = clamp_notional_by_leverage(raw_size, entry, equity, max_leverage)

    return Signal(
        symbol=symbol,
        direction=direction,
        score=score,
        threshold=min_score,
        entry=entry,
        stop_loss=stop_loss,
        take_profit=take_profit,
        position_size=position_size,
        reasons=reasons,
        timeframe_reports=reports,
    )

