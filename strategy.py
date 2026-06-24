from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from risk import MarketRules, amount_for_notional


@dataclass(frozen=True)
class ProposedOrder:
    market: str
    side: str
    direction: str
    order_type: str
    amount: Decimal
    leverage: Decimal
    reference_price: Decimal
    notional_usdt: Decimal


def fixed_probe_order(
    *,
    rules: MarketRules,
    mark_price: Decimal,
    target_notional_usdt: Decimal,
    leverage: Decimal,
    side: str,
    direction: str,
    order_type: str,
) -> ProposedOrder:
    amount = amount_for_notional(target_notional_usdt, mark_price, rules.step_size)
    notional = amount * mark_price
    return ProposedOrder(
        market=rules.symbol,
        side=side,
        direction=direction,
        order_type=order_type,
        amount=amount,
        leverage=leverage,
        reference_price=mark_price,
        notional_usdt=notional,
    )
