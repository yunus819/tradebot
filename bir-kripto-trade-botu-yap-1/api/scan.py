from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from crypto_trade_bot.config import Settings
from crypto_trade_bot.exchange import ExchangeClient
from crypto_trade_bot.main import analyze_symbol


def _int_param(params: dict[str, list[str]], name: str, default: int, minimum: int, maximum: int) -> int:
    raw = params.get(name, [str(default)])[0]
    try:
        value = int(raw)
    except ValueError:
        value = default
    return max(minimum, min(maximum, value))


def _signal_payload(signal, rank: int) -> dict:
    return {
        "rank": rank,
        "symbol": signal.symbol,
        "direction": signal.direction or "wait",
        "score": signal.score,
        "threshold": signal.threshold,
        "entry": signal.entry,
        "stop_loss": signal.stop_loss,
        "take_profit": signal.take_profit,
        "position_size": signal.position_size,
        "reasons": signal.reasons,
        "timeframes": [
            {
                "timeframe": report.timeframe,
                "trend": report.trend.value,
                "structure": report.structure.value,
                "volume_spike": report.volume_spike,
                "swept_high": report.swept_high,
                "swept_low": report.swept_low,
                "last_close": report.last_close,
                "notes": report.notes,
            }
            for report in signal.timeframe_reports
        ],
    }


def build_scan_response(params: dict[str, list[str]]) -> dict:
    top = _int_param(params, "top", 200, 1, 200)
    offset = _int_param(params, "offset", 0, 0, 199)
    batch_size = _int_param(params, "batchSize", 10, 1, 25)
    if offset >= top:
        batch_size = 0
    else:
        batch_size = min(batch_size, top - offset)

    settings = Settings.from_env()
    client = ExchangeClient(settings.exchange_id, settings.api_key, settings.api_secret)
    symbols = client.fetch_top_usdt_perpetual_symbols(top)
    selected = symbols[offset : offset + batch_size]

    results = []
    errors = []
    for batch_index, symbol in enumerate(selected, start=offset + 1):
        try:
            signal = analyze_symbol(symbol, settings, client)
            results.append(_signal_payload(signal, batch_index))
        except Exception as exc:
            error = {"rank": batch_index, "symbol": symbol, "direction": "error", "error": str(exc)}
            results.append(error)
            errors.append(error)

    ranked = sorted(
        [item for item in results if item.get("direction") != "error"],
        key=lambda item: int(item.get("score", 0)),
        reverse=True,
    )

    return {
        "success": True,
        "dry_run": settings.dry_run,
        "top": top,
        "offset": offset,
        "batch_size": batch_size,
        "scanned": len(results),
        "total_symbols": len(symbols),
        "next_offset": offset + len(selected) if offset + len(selected) < top else None,
        "results": results,
        "signals": [item for item in results if item.get("direction") in {"long", "short"}],
        "top_watchlist": ranked[:20],
        "errors": errors,
    }


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        try:
            payload = build_scan_response(params)
            status = 200
        except Exception as exc:
            payload = {"success": False, "error": str(exc)}
            status = 500

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
