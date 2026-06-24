from __future__ import annotations

import argparse
import json
from decimal import Decimal

from config import load_settings
from risk import parse_market_rules, validate_order
from strategy import fixed_probe_order
from volume_analysis import money
from yellow_client import YellowClient


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulate one open+close perps trade")
    parser.add_argument("--exit-move-pct", default="0", help="price move before close, e.g. 0.1 or -0.1")
    args = parser.parse_args()

    settings = load_settings()
    client = YellowClient()
    exchange_info = client.exchange_info()
    rules = parse_market_rules(exchange_info, settings.market)
    mark_price = latest_mark_price(client, settings.market)

    proposed = fixed_probe_order(
        rules=rules,
        mark_price=mark_price,
        target_notional_usdt=min(
            settings.margin_per_trade_usdt * settings.leverage,
            settings.max_position_usdt,
        ),
        leverage=settings.leverage,
        side=settings.side,
        direction=settings.direction,
        order_type=settings.order_type,
    )

    decision = validate_order(
        rules=rules,
        price=mark_price,
        amount=proposed.amount,
        leverage=settings.leverage,
        max_position_usdt=settings.max_position_usdt,
        live_unlocked=True,
    )

    exit_move_pct = Decimal(args.exit_move_pct)
    exit_price = mark_price * (Decimal("1") + exit_move_pct / Decimal("100"))
    entry_notional = proposed.amount * mark_price
    exit_notional = proposed.amount * exit_price
    round_trip_volume = entry_notional + exit_notional
    taker_fee = round_trip_volume * Decimal("0.0005")
    maker_fee = round_trip_volume * Decimal("0.0002")
    gross_pnl = gross_pnl_for_direction(
        direction=settings.direction,
        amount=proposed.amount,
        entry_price=mark_price,
        exit_price=exit_price,
    )

    result = {
        "mode": "simulation_no_live_order",
        "market": settings.market,
        "direction": settings.direction,
        "entry_price": money(mark_price),
        "exit_price": money(exit_price),
        "exit_move_pct": str(exit_move_pct),
        "amount": str(proposed.amount),
        "leverage": str(settings.leverage),
        "entry_notional_usdt": money(entry_notional),
        "exit_notional_usdt": money(exit_notional),
        "round_trip_volume_usdt": money(round_trip_volume),
        "gross_pnl_usdt": money(gross_pnl),
        "net_pnl_if_taker_usdt": money(gross_pnl - taker_fee),
        "net_pnl_if_maker_usdt": money(gross_pnl - maker_fee),
        "estimated_taker_fee_usdt": money(taker_fee),
        "estimated_maker_fee_usdt": money(maker_fee),
        "risk_allowed": decision.allowed,
        "risk_reasons": decision.reasons,
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def latest_mark_price(client: YellowClient, market: str) -> Decimal:
    rates = client.funding_rates(page_size=20)
    for row in rates.get("funding_rates", []):
        if row.get("market") == market and row.get("mark_price"):
            return Decimal(str(row["mark_price"]))
    raise RuntimeError(f"No mark price found for {market}")


def gross_pnl_for_direction(
    *,
    direction: str,
    amount: Decimal,
    entry_price: Decimal,
    exit_price: Decimal,
) -> Decimal:
    if direction == "short":
        return amount * (entry_price - exit_price)
    return amount * (exit_price - entry_price)


if __name__ == "__main__":
    raise SystemExit(main())
