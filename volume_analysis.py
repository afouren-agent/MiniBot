from __future__ import annotations

import argparse
import json
from decimal import Decimal

from risk import amount_for_notional, parse_market_rules
from yellow_client import YellowClient


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze volume from small USDT balance")
    parser.add_argument("--account-usdt", default="10")
    parser.add_argument("--margin-per-trade-usdt", default="5")
    parser.add_argument("--round-trips", default="10")
    args = parser.parse_args()

    account_usdt = Decimal(args.account_usdt)
    margin_per_trade = min(Decimal(args.margin_per_trade_usdt), account_usdt)
    round_trips = Decimal(args.round_trips)

    client = YellowClient()
    rows = build_scenarios(
        client=client,
        account_usdt=account_usdt,
        margin_per_trade=margin_per_trade,
        round_trips=round_trips,
    )

    print(json.dumps({"scenarios": rows}, indent=2))
    return 0


def build_scenarios(
    *,
    client: YellowClient,
    account_usdt: Decimal,
    margin_per_trade: Decimal,
    round_trips: Decimal,
) -> list[dict[str, object]]:
    margin_per_trade = min(margin_per_trade, account_usdt)
    exchange_info = client.exchange_info()
    funding = client.funding_rates(page_size=20)

    prices: dict[str, Decimal] = {}
    for row in funding.get("funding_rates", []):
        if row.get("market") not in prices and row.get("mark_price"):
            prices[row["market"]] = Decimal(str(row["mark_price"]))

    rows: list[dict[str, object]] = []
    for symbol in ["ETHUSDT-PERP", "BTCUSDT-PERP"]:
        rules = parse_market_rules(exchange_info, symbol)
        price = prices[symbol]
        for leverage in [Decimal("1"), Decimal("2"), Decimal("3"), Decimal("5"), Decimal("10")]:
            target_notional = margin_per_trade * leverage
            amount = amount_for_notional(target_notional, price, rules.step_size)
            actual_notional = amount * price
            can_trade = amount >= rules.min_qty and actual_notional >= rules.min_notional
            one_round_trip_volume = actual_notional * 2
            ten_round_trip_volume = one_round_trip_volume * round_trips
            taker_fee_round_trip = one_round_trip_volume * Decimal("0.0005")
            maker_fee_round_trip = one_round_trip_volume * Decimal("0.0002")
            rows.append(
                {
                    "market": symbol,
                    "mark_price": str(price),
                    "leverage": str(leverage),
                    "margin_per_trade_usdt": str(margin_per_trade),
                    "amount": str(amount),
                    "one_way_notional_usdt": money(actual_notional),
                    "round_trip_volume_usdt": money(one_round_trip_volume),
                    f"{int(round_trips)}_round_trips_volume_usdt": money(ten_round_trip_volume),
                    "estimated_taker_fee_per_round_trip_usdt": money(taker_fee_round_trip),
                    "estimated_maker_fee_per_round_trip_usdt": money(maker_fee_round_trip),
                    "can_trade_min_size": can_trade,
                    "note": "OK" if can_trade else "below min size/notional",
                }
            )

    return rows


def money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.0001")))


if __name__ == "__main__":
    raise SystemExit(main())
