from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal


Direction = Literal["long", "short"]


class TrendState(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    NEUTRAL = "neutral"


@dataclass(frozen=True)
class Candle:
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class TimeframeAnalysis:
    timeframe: str
    trend: TrendState
    structure: TrendState
    ema20: float
    ema50: float
    ema200: float
    volume_spike: bool
    swept_high: bool
    swept_low: bool
    last_close: float
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DerivativesSnapshot:
    price_change: float | None = None
    open_interest_change: float | None = None
    funding_rate: float | None = None


@dataclass(frozen=True)
class Signal:
    symbol: str
    direction: Direction | None
    score: int
    threshold: int
    entry: float
    stop_loss: float | None
    take_profit: float | None
    position_size: float | None
    reasons: list[str]
    timeframe_reports: list[TimeframeAnalysis]

