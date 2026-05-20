from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict
from typing import Any

from crypto_trade_bot.config import Settings
from crypto_trade_bot.exchange import ExchangeClient
from crypto_trade_bot.strategy import build_signal


def print_signal(signal) -> None:
    payload = asdict(signal)
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def analyze_symbol(symbol: str, settings: Settings, client: ExchangeClient):
    market_data = {
        timeframe: client.fetch_candles(symbol, timeframe, settings.candle_limit)
        for timeframe in settings.timeframes
    }
    derivatives = client.fetch_derivatives_snapshot(symbol)
    return build_signal(
        symbol=symbol,
        market_data=market_data,
        derivatives=derivatives,
        min_score=settings.min_score,
        equity=settings.account_equity_usdt,
        risk_per_trade=settings.risk_per_trade,
        max_leverage=settings.max_leverage,
    )


def run_once(symbol: str, settings: Settings, client: ExchangeClient | None = None) -> None:
    client = client or ExchangeClient(settings.exchange_id, settings.api_key, settings.api_secret)
    signal = analyze_symbol(symbol, settings, client)
    print_signal(signal)

    if signal.direction and not settings.dry_run:
        raise NotImplementedError("Gercek emir gonderme bilincli olarak kapali. Once execution modulu eklenmeli.")


def run_top_scan(limit: int, settings: Settings) -> None:
    client = ExchangeClient(settings.exchange_id, settings.api_key, settings.api_secret)
    symbols = client.fetch_top_usdt_perpetual_symbols(limit)
    results: list[dict[str, Any]] = []

    for index, symbol in enumerate(symbols, start=1):
        try:
            signal = analyze_symbol(symbol, settings, client)
            results.append(
                {
                    "rank": index,
                    "symbol": signal.symbol,
                    "direction": signal.direction or "wait",
                    "score": signal.score,
                    "entry": signal.entry,
                    "stop_loss": signal.stop_loss,
                    "take_profit": signal.take_profit,
                    "position_size": signal.position_size,
                    "reasons": signal.reasons,
                }
            )
            print(f"[{index}/{len(symbols)}] {symbol}: {signal.direction or 'wait'} {signal.score}/{signal.threshold}")
        except Exception as exc:
            results.append({"rank": index, "symbol": symbol, "direction": "error", "error": str(exc)})
            print(f"[{index}/{len(symbols)}] {symbol}: hata - {exc}")

    actionable = [item for item in results if item.get("direction") in {"long", "short"}]
    watchlist = sorted(
        [item for item in results if item.get("direction") != "error"],
        key=lambda item: int(item.get("score", 0)),
        reverse=True,
    )[:20]

    print(
        json.dumps(
            {
                "scanned": len(symbols),
                "signals": actionable,
                "top_watchlist": watchlist,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Kripto trade sinyal botu")
    parser.add_argument("--symbol", default="BTC/USDT:USDT", help="Ornek: BTC/USDT:USDT")
    parser.add_argument("--top", type=int, default=0, help="En hacimli USDT perpetual paritelerini tara. Ornek: --top 200")
    parser.add_argument("--interval", type=int, default=300, help="Dongu araligi saniye")
    parser.add_argument("--once", action="store_true", help="Tek analiz yap ve cik")
    args = parser.parse_args()

    settings = Settings.from_env()
    while True:
        if args.top > 0:
            run_top_scan(args.top, settings)
        else:
            run_once(args.symbol, settings)
        if args.once:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
