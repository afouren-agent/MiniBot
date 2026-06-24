from __future__ import annotations

import argparse
import json
import time
from decimal import Decimal
from typing import Any

from config import load_settings
from risk import parse_market_rules, validate_order
from strategy import fixed_probe_order
from yellow_client import YellowApiError, YellowClient


def main() -> int:
    parser = argparse.ArgumentParser(description="Yellow.pro mini perps bot")
    parser.add_argument("--once", action="store_true", help="run one loop then exit")
    parser.add_argument("--live-once", action="store_true", help="allow one live order if env lock is also enabled")
    parser.add_argument("--live-roundtrip-test", action="store_true", help="open tiny live test, wait, then reduce-only close")
    parser.add_argument("--roundtrip-wait-seconds", type=int, default=3, help="seconds to wait before roundtrip close")
    parser.add_argument("--close-position", action="store_true", help="send reduce-only market close for configured market")
    parser.add_argument("--preflight", action="store_true", help="print redacted safety/config/account checks; never trades")
    parser.add_argument("--account", action="store_true", help="print signed account/position snapshot then exit")
    parser.add_argument("--transfer-to-perps", help="transfer USDT from spot to perps; requires CONFIRM_TRANSFER")
    args = parser.parse_args()

    settings = load_settings()
    client = YellowClient(
        api_key=settings.api_key,
        api_secret=settings.api_secret,
        trade_base_url=settings.trade_base_url,
    )

    if args.account:
        result = account_snapshot(settings, client)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0

    if args.preflight:
        result = preflight(settings, client)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0

    if args.transfer_to_perps:
        result = transfer_to_perps(settings, client, Decimal(args.transfer_to_perps))
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0

    if args.close_position:
        result = close_position(settings, client)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0

    if args.live_roundtrip_test:
        result = live_roundtrip_test(settings, client, wait_seconds=args.roundtrip_wait_seconds)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0

    while True:
        result = run_once(settings, client, allow_live_order=args.live_once)
        print(json.dumps(result, indent=2, sort_keys=True))
        if args.once or args.live_once:
            return 0
        time.sleep(settings.loop_seconds)


def run_once(settings: Any, client: YellowClient, *, allow_live_order: bool = False) -> dict[str, Any]:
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

    app_session_id = ""
    perps_account_source = "not_needed"
    if settings.live_unlocked:
        try:
            app_session_id, perps_account_source = resolve_perps_account(settings, client)
            position_reasons = signed_state_reasons(settings, client, app_session_id=app_session_id)
        except YellowApiError as exc:
            position_reasons = [f"perps_account_resolution_failed:{exc}"]
    else:
        position_reasons = []

    decision = validate_order(
        rules=rules,
        price=mark_price,
        amount=proposed.amount,
        leverage=settings.leverage,
        max_position_usdt=settings.max_position_usdt,
        live_unlocked=settings.live_unlocked and allow_live_order,
    )
    reasons = [*decision.reasons, *position_reasons]
    allowed = not reasons

    output: dict[str, Any] = {
        "mode": "live" if settings.live_unlocked and allow_live_order else "dry_run",
        "market": settings.market,
        "mark_price": str(mark_price),
        "proposal": {
            "side": proposed.side,
            "direction": proposed.direction,
            "type": proposed.order_type,
            "amount": str(proposed.amount),
            "leverage": str(proposed.leverage),
            "reduce_only": settings.reduce_only,
            "notional_usdt": str(proposed.notional_usdt),
        },
        "risk": {
            "allowed": allowed,
            "reasons": reasons,
        },
    }
    if settings.live_unlocked:
        output["perps_account"] = {
            "resolved": bool(app_session_id),
            "source": perps_account_source,
        }

    if not settings.live_unlocked:
        output["action"] = "no_order_dry_run"
        return output

    if not allow_live_order:
        output["action"] = "no_order_missing_live_once_flag"
        return output

    if not allowed:
        output["action"] = "blocked_by_risk"
        return output

    body = order_body_from_values(
        app_session_id=app_session_id,
        market=proposed.market,
        side=proposed.side,
        direction=proposed.direction,
        order_type=proposed.order_type,
        amount=proposed.amount,
        leverage=proposed.leverage,
        reduce_only=settings.reduce_only,
    )
    if proposed.order_type != "market":
        body["price"] = str(mark_price)

    try:
        output["order_response"] = client.place_order(body)
        output["action"] = "order_sent"
    except YellowApiError as exc:
        output["action"] = "order_failed"
        output["error"] = str(exc)
    return output


def preflight(settings: Any, client: YellowClient) -> dict[str, Any]:
    result: dict[str, Any] = {
        "ok": True,
        "secrets": {
            "api_key_set": bool(settings.api_key),
            "api_secret_set": bool(settings.api_secret),
            "perps_account_env_set": bool(settings.perps_account_id),
        },
        "live_lock": {
            "live_trading": settings.live_trading,
            "confirm_live_trading_set": bool(settings.confirm_live_trading),
            "live_unlocked": settings.live_unlocked,
        },
        "configured_trade": {
            "market": settings.market,
            "side": settings.side,
            "direction": settings.direction,
            "order_type": settings.order_type,
            "leverage": str(settings.leverage),
            "margin_per_trade_usdt": str(settings.margin_per_trade_usdt),
            "max_position_usdt": str(settings.max_position_usdt),
            "max_daily_loss_usdt": str(settings.max_daily_loss_usdt),
            "max_trades_per_day": settings.max_trades_per_day,
            "require_flat": settings.require_flat,
            "reduce_only": settings.reduce_only,
        },
    }

    try:
        dry_run = run_once(settings, client, allow_live_order=False)
        dry_run["mode"] = "preflight_dry_run"
        result["dry_run"] = dry_run
    except Exception as exc:  # noqa: BLE001 - preflight should report all checks.
        result["ok"] = False
        result["dry_run_error"] = str(exc)

    has_private_auth = settings.api_key and settings.api_secret
    if has_private_auth:
        account = account_snapshot(settings, client)
        result["account_snapshot"] = account
        if not account.get("ok"):
            result["ok"] = False

    return result


def close_position(settings: Any, client: YellowClient) -> dict[str, Any]:
    if not settings.live_unlocked:
        return {
            "ok": False,
            "action": "no_close_missing_live_confirm",
            "needed": "LIVE_TRADING=true and CONFIRM_LIVE_TRADING=I_ACCEPT_FULL_LOSS",
        }
    try:
        app_session_id, perps_account_source = resolve_perps_account(settings, client)
    except YellowApiError as exc:
        return {"ok": False, "action": "perps_account_resolution_failed", "error": str(exc)}

    try:
        positions = client.positions(app_session_id)
    except YellowApiError as exc:
        return {"ok": False, "action": "positions_check_failed", "error": str(exc)}

    position = find_position(positions, settings.market)
    if position is None:
        return {"ok": True, "action": "no_position_to_close", "market": settings.market}

    amount = Decimal(str(position.get("amount", "0"))).copy_abs()
    direction = direction_from_position(position, settings.direction)
    side = close_side_for_direction(direction)
    body = order_body_from_values(
        app_session_id=app_session_id,
        market=settings.market,
        side=side,
        direction=direction,
        order_type="market",
        amount=amount,
        leverage=settings.leverage,
        reduce_only=True,
    )

    try:
        return {
            "ok": True,
            "action": "close_order_sent",
            "perps_account": {"source": perps_account_source},
            "position": position,
            "order_body": scrub_order_body(body),
            "order_response": client.place_order(body),
        }
    except YellowApiError as exc:
        return {
            "ok": False,
            "action": "close_order_failed",
            "position": position,
            "order_body": scrub_order_body(body),
            "error": str(exc),
        }


def live_roundtrip_test(settings: Any, client: YellowClient, *, wait_seconds: int) -> dict[str, Any]:
    if not settings.live_unlocked:
        return {
            "ok": False,
            "action": "no_roundtrip_missing_live_confirm",
            "needed": "LIVE_TRADING=true and CONFIRM_LIVE_TRADING=I_ACCEPT_FULL_LOSS",
        }
    if settings.reduce_only:
        return {
            "ok": False,
            "action": "no_roundtrip_reduce_only_enabled",
            "needed": "REDUCE_ONLY=false for opening leg",
        }
    if wait_seconds < 0:
        return {"ok": False, "action": "bad_wait_seconds", "error": "wait_seconds must be >= 0"}

    before = account_snapshot(settings, client)
    open_result = run_once(settings, client, allow_live_order=True)
    result: dict[str, Any] = {
        "ok": False,
        "action": "roundtrip_started",
        "wait_seconds": wait_seconds,
        "before": before,
        "open": open_result,
    }

    if open_result.get("action") != "order_sent":
        result["action"] = "roundtrip_open_not_sent"
        return result

    time.sleep(wait_seconds)
    close_result = close_position(settings, client)
    after = account_snapshot(settings, client)
    result.update(
        {
            "ok": bool(close_result.get("ok")),
            "action": "roundtrip_done" if close_result.get("ok") else "roundtrip_close_failed",
            "close": close_result,
            "after": after,
            "volume_estimate": estimate_roundtrip_volume(open_result, close_result, client, settings.market),
        }
    )
    return result


def estimate_roundtrip_volume(
    open_result: dict[str, Any],
    close_result: dict[str, Any],
    client: YellowClient,
    market: str,
) -> dict[str, Any]:
    open_notional = Decimal(str(open_result.get("proposal", {}).get("notional_usdt", "0")))
    close_amount = Decimal(str(close_result.get("order_body", {}).get("amount", "0")))
    try:
        close_price = latest_mark_price(client, market)
    except Exception as exc:  # noqa: BLE001 - report estimate failure, do not hide trade result.
        return {
            "ok": False,
            "open_notional_usdt": str(open_notional),
            "error": str(exc),
        }

    close_notional = close_amount * close_price
    return {
        "ok": True,
        "open_notional_usdt": str(open_notional),
        "close_mark_price": str(close_price),
        "close_notional_usdt": str(close_notional),
        "roundtrip_volume_usdt": str(open_notional + close_notional),
    }


def order_body_from_values(
    *,
    app_session_id: str,
    market: str,
    side: str,
    direction: str,
    order_type: str,
    amount: Decimal,
    leverage: Decimal,
    reduce_only: bool,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "app_session_id": app_session_id,
        "market": market,
        "side": side,
        "direction": direction,
        "type": order_type,
        "amount": str(amount),
        "leverage": str(leverage),
    }
    if reduce_only:
        body["reduce_only"] = True
    return body


def scrub_order_body(body: dict[str, Any]) -> dict[str, Any]:
    scrubbed = dict(body)
    if scrubbed.get("app_session_id"):
        scrubbed["app_session_id"] = "<set>"
    return scrubbed


def account_snapshot(settings: Any, client: YellowClient) -> dict[str, Any]:
    try:
        app_session_id, perps_account_source = resolve_perps_account(settings, client)
    except YellowApiError as exc:
        return {"ok": False, "action": "perps_account_resolution_failed", "error": str(exc)}

    try:
        return {
            "ok": True,
            "perps_account": {"source": perps_account_source},
            "account": client.account(app_session_id),
            "positions": client.positions(app_session_id),
        }
    except YellowApiError as exc:
        return {"ok": False, "error": str(exc)}


def transfer_to_perps(settings: Any, client: YellowClient, amount: Decimal) -> dict[str, Any]:
    if settings.confirm_transfer != "I_ACCEPT_TRANSFER":
        return {
            "ok": False,
            "action": "no_transfer_missing_confirm",
            "needed": "CONFIRM_TRANSFER=I_ACCEPT_TRANSFER",
            "amount": str(amount),
        }
    try:
        app_session_id, perps_account_source = resolve_perps_account(settings, client)
    except YellowApiError as exc:
        return {"ok": False, "action": "perps_account_resolution_failed", "error": str(exc)}
    if amount <= 0:
        return {"ok": False, "error": "amount must be positive"}
    body = {
        "app_session_id": app_session_id,
        "source_account_type": "spot",
        "dest_account_type": "perps",
        "asset_symbol": "USDT",
        "amount": str(amount),
    }
    try:
        return {
            "ok": True,
            "perps_account": {"source": perps_account_source},
            "transfer_response": client.transfer(body),
        }
    except YellowApiError as exc:
        return {"ok": False, "error": str(exc)}


def signed_state_reasons(
    settings: Any,
    client: YellowClient,
    *,
    app_session_id: str | None = None,
) -> list[str]:
    reasons: list[str] = []
    if app_session_id is None:
        try:
            app_session_id, _ = resolve_perps_account(settings, client)
        except YellowApiError as exc:
            return [f"perps_account_resolution_failed:{exc}"]

    if settings.require_flat:
        try:
            positions = client.positions(app_session_id)
        except YellowApiError as exc:
            return [f"positions_check_failed:{exc}"]
        if has_open_positions(positions):
            reasons.append("open_position_exists")

    return reasons


def resolve_perps_account(settings: Any, client: YellowClient) -> tuple[str, str]:
    configured = str(getattr(settings, "perps_account_id", "") or "").strip()
    if configured:
        return configured, "env"

    accounts = client.accounts()
    app_session_id = first_app_session_id(accounts)
    if app_session_id:
        return app_session_id, "auto"
    raise YellowApiError("No perps account was found for this API key")


def first_app_session_id(payload: Any) -> str:
    for account in iter_account_candidates(payload):
        raw = (
            account.get("app_session_id")
            or account.get("appSessionId")
            or account.get("app_session")
        )
        if raw:
            return str(raw)
    return ""


def iter_account_candidates(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        candidates: list[dict[str, Any]] = []
        for item in payload:
            candidates.extend(iter_account_candidates(item))
        return candidates

    if not isinstance(payload, dict):
        return []

    candidates = []
    if any(key in payload for key in ("app_session_id", "appSessionId", "app_session")):
        candidates.append(payload)

    for key in ("accounts", "perps_accounts", "perpetual_accounts", "data", "items", "results"):
        value = payload.get(key)
        if isinstance(value, (dict, list)):
            candidates.extend(iter_account_candidates(value))
    return candidates


def has_open_positions(positions: Any) -> bool:
    if not positions:
        return False
    if isinstance(positions, dict):
        candidates = positions.get("positions", [])
    else:
        candidates = positions
    for position in candidates:
        amount = Decimal(str(position.get("amount", "0")))
        if amount != 0:
            return True
    return False


def find_position(positions: Any, market: str) -> dict[str, Any] | None:
    if not positions:
        return None
    candidates = positions.get("positions", []) if isinstance(positions, dict) else positions
    for position in candidates:
        position_market = position.get("market") or position.get("symbol")
        amount = Decimal(str(position.get("amount", "0")))
        if position_market == market and amount != 0:
            return position
    return None


def close_side_for_direction(direction: str) -> str:
    normalized = direction.lower()
    if normalized == "long":
        return "sell"
    if normalized == "short":
        return "buy"
    raise ValueError(f"Unsupported direction: {direction}")


def direction_from_position(position: dict[str, Any], fallback: str) -> str:
    raw_direction = position.get("direction") or position.get("position_side")
    if raw_direction:
        normalized = str(raw_direction).lower()
        if normalized in {"long", "short"}:
            return normalized

    amount = Decimal(str(position.get("amount", "0")))
    if amount < 0:
        return "short"
    return fallback.lower()


def latest_mark_price(client: YellowClient, market: str) -> Decimal:
    rates = client.funding_rates(page_size=20)
    for row in rates.get("funding_rates", []):
        if row.get("market") == market and row.get("mark_price"):
            return Decimal(str(row["mark_price"]))
    raise RuntimeError(f"No mark price found for {market}")


if __name__ == "__main__":
    raise SystemExit(main())
