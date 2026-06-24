from __future__ import annotations

import unittest
from decimal import Decimal

from bot import (
    close_side_for_direction,
    direction_from_position,
    find_position,
    first_app_session_id,
    live_roundtrip_test,
    order_body_from_values,
    preflight,
    resolve_perps_account,
)
from risk import MarketRules, amount_for_notional, floor_to_step, validate_order
from simulate_trade import gross_pnl_for_direction
from yellow_client import YellowClient


class BotMathTests(unittest.TestCase):
    def test_floor_to_step(self) -> None:
        self.assertEqual(floor_to_step(Decimal("0.0059"), Decimal("0.001")), Decimal("0.005"))

    def test_amount_for_notional(self) -> None:
        amount = amount_for_notional(Decimal("10"), Decimal("1672.35"), Decimal("0.001"))
        self.assertEqual(amount, Decimal("0.005"))

    def test_risk_rejects_dry_run(self) -> None:
        rules = MarketRules(
            symbol="ETHUSDT-PERP",
            status="TRADING",
            tick_size=Decimal("0.01"),
            step_size=Decimal("0.001"),
            min_qty=Decimal("0.001"),
            max_qty=Decimal("1000000"),
            min_notional=Decimal("1"),
            max_leverage=Decimal("100"),
            maintenance_margin_rate=Decimal("0.005"),
        )
        decision = validate_order(
            rules=rules,
            price=Decimal("1672.35"),
            amount=Decimal("0.005"),
            leverage=Decimal("2"),
            max_position_usdt=Decimal("10"),
            live_unlocked=False,
        )
        self.assertFalse(decision.allowed)
        self.assertIn("dry_run_live_lock", decision.reasons)

    def test_long_and_short_pnl(self) -> None:
        self.assertEqual(
            gross_pnl_for_direction(
                direction="long",
                amount=Decimal("0.005"),
                entry_price=Decimal("1000"),
                exit_price=Decimal("1010"),
            ),
            Decimal("0.050"),
        )
        self.assertEqual(
            gross_pnl_for_direction(
                direction="short",
                amount=Decimal("0.005"),
                entry_price=Decimal("1000"),
                exit_price=Decimal("990"),
            ),
            Decimal("0.050"),
        )

    def test_reduce_only_order_body(self) -> None:
        body = order_body_from_values(
            app_session_id="session",
            market="ETHUSDT-PERP",
            side="sell",
            direction="long",
            order_type="market",
            amount=Decimal("0.001"),
            leverage=Decimal("1"),
            reduce_only=True,
        )
        self.assertTrue(body["reduce_only"])
        self.assertEqual(body["side"], "sell")

    def test_close_side_for_direction(self) -> None:
        self.assertEqual(close_side_for_direction("long"), "sell")
        self.assertEqual(close_side_for_direction("short"), "buy")

    def test_direction_from_position(self) -> None:
        self.assertEqual(
            direction_from_position({"amount": "0.001", "direction": "long"}, "short"),
            "long",
        )
        self.assertEqual(direction_from_position({"amount": "-0.001"}, "long"), "short")

    def test_find_position(self) -> None:
        positions = [{"market": "ETHUSDT-PERP", "amount": "0.001", "direction": "long"}]
        self.assertEqual(find_position(positions, "ETHUSDT-PERP"), positions[0])

    def test_preflight_redacts_secret_presence_only(self) -> None:
        class FakeSettings:
            api_key = "fake-key-value"
            api_secret = "fake-secret-value"
            perps_account_id = ""
            live_trading = False
            confirm_live_trading = ""
            live_unlocked = False
            market = "ETHUSDT-PERP"
            side = "buy"
            direction = "long"
            order_type = "market"
            leverage = Decimal("1")
            margin_per_trade_usdt = Decimal("2")
            max_position_usdt = Decimal("2")
            max_daily_loss_usdt = Decimal("1")
            max_trades_per_day = 1
            require_flat = True
            reduce_only = False

        class FakeClient:
            def accounts(self):
                return []

        result = preflight(FakeSettings(), FakeClient())
        self.assertTrue(result["secrets"]["api_key_set"])
        self.assertTrue(result["secrets"]["api_secret_set"])
        self.assertNotIn("fake-key-value", str(result))
        self.assertNotIn("fake-secret-value", str(result))

    def test_roundtrip_rejects_without_live_unlock(self) -> None:
        class FakeSettings:
            live_unlocked = False

        class FakeClient:
            pass

        result = live_roundtrip_test(FakeSettings(), FakeClient(), wait_seconds=0)
        self.assertEqual(result["action"], "no_roundtrip_missing_live_confirm")

    def test_auto_detects_perps_account(self) -> None:
        class FakeSettings:
            perps_account_id = ""

        class FakeClient:
            def accounts(self):
                return {"accounts": [{"app_session_id": "session-from-api"}]}

        app_session_id, source = resolve_perps_account(FakeSettings(), FakeClient())
        self.assertEqual(app_session_id, "session-from-api")
        self.assertEqual(source, "auto")

    def test_first_app_session_id_handles_nested_payloads(self) -> None:
        payload = {"data": {"items": [{"appSessionId": "nested-session"}]}}
        self.assertEqual(first_app_session_id(payload), "nested-session")


if __name__ == "__main__":
    unittest.main()
