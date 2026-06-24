from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN
from typing import Any


@dataclass(frozen=True)
class MarketRules:
    symbol: str
    status: str
    tick_size: Decimal
    step_size: Decimal
    min_qty: Decimal
    max_qty: Decimal
    min_notional: Decimal
    max_leverage: Decimal
    maintenance_margin_rate: Decimal


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reasons: list[str]


def parse_market_rules(exchange_info: dict[str, Any], symbol: str) -> MarketRules:
    for market in exchange_info.get("symbols", []):
        if market.get("symbol") != symbol:
            continue
        filters = {item["filter_type"]: item["config"] for item in market.get("filters", [])}
        return MarketRules(
            symbol=symbol,
            status=market["status"],
            tick_size=Decimal(filters["PRICE_FILTER"]["tick_size"]),
            step_size=Decimal(filters["LOT_SIZE"]["step_size"]),
            min_qty=Decimal(filters["LOT_SIZE"]["min_qty"]),
            max_qty=Decimal(filters["LOT_SIZE"]["max_qty"]),
            min_notional=Decimal(filters["MIN_NOTIONAL"]["min_notional"]),
            max_leverage=Decimal(market["max_allowed_leverage"]),
            maintenance_margin_rate=Decimal(market["maintenance_margin_rate"]),
        )
    raise ValueError(f"Market not found: {symbol}")


def floor_to_step(value: Decimal, step: Decimal) -> Decimal:
    if step <= 0:
        return value
    units = (value / step).to_integral_value(rounding=ROUND_DOWN)
    return units * step


def amount_for_notional(notional_usdt: Decimal, price: Decimal, step: Decimal) -> Decimal:
    return floor_to_step(notional_usdt / price, step)


def validate_order(
    *,
    rules: MarketRules,
    price: Decimal,
    amount: Decimal,
    leverage: Decimal,
    max_position_usdt: Decimal,
    live_unlocked: bool,
) -> RiskDecision:
    reasons: list[str] = []
    notional = price * amount
    if not live_unlocked:
        reasons.append("dry_run_live_lock")
    if rules.status.upper() != "TRADING":
        reasons.append(f"market_not_trading:{rules.status}")
    if amount < rules.min_qty:
        reasons.append(f"amount_below_min:{amount}<{rules.min_qty}")
    if amount > rules.max_qty:
        reasons.append(f"amount_above_max:{amount}>{rules.max_qty}")
    if floor_to_step(amount, rules.step_size) != amount:
        reasons.append("amount_not_step_aligned")
    if notional < rules.min_notional:
        reasons.append(f"notional_below_min:{notional}<{rules.min_notional}")
    if notional > max_position_usdt:
        reasons.append(f"notional_above_max_position:{notional}>{max_position_usdt}")
    if leverage > rules.max_leverage:
        reasons.append(f"leverage_above_max:{leverage}>{rules.max_leverage}")
    return RiskDecision(allowed=not reasons, reasons=reasons)
