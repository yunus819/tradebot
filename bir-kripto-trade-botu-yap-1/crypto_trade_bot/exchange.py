from __future__ import annotations

from typing import Any

from crypto_trade_bot.models import Candle, DerivativesSnapshot


class ExchangeClient:
    def __init__(self, exchange_id: str, api_key: str | None = None, api_secret: str | None = None) -> None:
        try:
            import ccxt  # type: ignore
        except ImportError as exc:
            raise RuntimeError("ccxt kurulu degil. Once `pip install -r requirements.txt` calistirin.") from exc

        exchange_class = getattr(ccxt, exchange_id)
        options: dict[str, Any] = {"enableRateLimit": True}
        if api_key and api_secret:
            options.update({"apiKey": api_key, "secret": api_secret})
        self.exchange = exchange_class(options)

    def fetch_top_usdt_perpetual_symbols(self, limit: int = 200) -> list[str]:
        markets = self.exchange.load_markets()
        try:
            tickers = self.exchange.fetch_tickers()
        except Exception:
            tickers = {}
        candidates: list[tuple[str, float]] = []
        fallback: list[str] = []

        for symbol, market in markets.items():
            if not self._is_usdt_perpetual(market):
                continue
            fallback.append(symbol)

            ticker = tickers.get(symbol, {})
            quote_volume = ticker.get("quoteVolume") or ticker.get("baseVolume") or 0
            try:
                volume = float(quote_volume)
            except (TypeError, ValueError):
                volume = 0.0

            if volume > 0:
                candidates.append((symbol, volume))

        candidates.sort(key=lambda item: item[1], reverse=True)
        if candidates:
            return [symbol for symbol, _ in candidates[:limit]]
        return fallback[:limit]

    def fetch_candles(self, symbol: str, timeframe: str, limit: int) -> list[Candle]:
        rows = self.exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        return [
            Candle(
                timestamp=int(row[0]),
                open=float(row[1]),
                high=float(row[2]),
                low=float(row[3]),
                close=float(row[4]),
                volume=float(row[5]),
            )
            for row in rows
        ]

    def fetch_derivatives_snapshot(self, symbol: str) -> DerivativesSnapshot:
        funding_rate = None
        open_interest_change = None
        price_change = None

        try:
            funding = self.exchange.fetch_funding_rate(symbol)
            funding_rate = float(funding.get("fundingRate")) if funding.get("fundingRate") is not None else None
        except Exception:
            pass

        candles = self.fetch_candles(symbol, "15m", 5)
        if len(candles) >= 2:
            price_change = (candles[-1].close - candles[0].close) / candles[0].close

        try:
            history = self.exchange.fetch_open_interest_history(symbol, timeframe="15m", limit=5)
            values = [
                float(row.get("openInterestAmount") or row.get("openInterestValue") or row.get("openInterest"))
                for row in history
                if row.get("openInterestAmount") or row.get("openInterestValue") or row.get("openInterest")
            ]
            if len(values) >= 2 and values[0] > 0:
                open_interest_change = (values[-1] - values[0]) / values[0]
        except Exception:
            try:
                now_oi = self.exchange.fetch_open_interest(symbol)
                value = now_oi.get("openInterestAmount") or now_oi.get("openInterestValue") or now_oi.get("openInterest")
                open_interest_change = 0.0 if value else None
            except Exception:
                pass

        return DerivativesSnapshot(
            price_change=price_change,
            open_interest_change=open_interest_change,
            funding_rate=funding_rate,
        )

    @staticmethod
    def _is_usdt_perpetual(market: dict[str, Any]) -> bool:
        return bool(
            market.get("active", True)
            and market.get("swap")
            and market.get("linear")
            and market.get("quote") == "USDT"
        )
