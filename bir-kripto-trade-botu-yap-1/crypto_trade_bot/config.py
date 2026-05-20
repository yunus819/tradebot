from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    exchange_id: str
    dry_run: bool
    min_score: int
    account_equity_usdt: float
    risk_per_trade: float
    max_leverage: float
    api_key: str | None
    api_secret: str | None
    timeframes: tuple[str, ...] = ("15m", "1h", "4h")
    candle_limit: int = 260

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            exchange_id=os.getenv("EXCHANGE_ID", "binanceusdm"),
            dry_run=_env_bool("DRY_RUN", True),
            min_score=int(os.getenv("MIN_SCORE", "85")),
            account_equity_usdt=float(os.getenv("ACCOUNT_EQUITY_USDT", "1000")),
            risk_per_trade=float(os.getenv("RISK_PER_TRADE", "0.01")),
            max_leverage=float(os.getenv("MAX_LEVERAGE", "3")),
            api_key=os.getenv("BINANCE_API_KEY") or None,
            api_secret=os.getenv("BINANCE_API_SECRET") or None,
        )

