from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from bot import account_snapshot, close_position, live_roundtrip_test
from config import load_settings
from yellow_client import YellowClient


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a guarded live volume session")
    parser.add_argument("--duration-seconds", type=int, default=300)
    parser.add_argument("--roundtrip-wait-seconds", type=int, default=2)
    parser.add_argument("--pause-seconds", type=int, default=2)
    parser.add_argument("--max-roundtrips", type=int, default=60)
    parser.add_argument("--max-loss-usdt", default="0.15")
    parser.add_argument("--jsonl-out", default="live-volume-session.jsonl")
    parser.add_argument("--summary-out", default="live-volume-session-summary.json")
    args = parser.parse_args()

    settings = load_settings()
    client = YellowClient(
        api_key=settings.api_key,
        api_secret=settings.api_secret,
        trade_base_url=settings.trade_base_url,
    )

    result = run_session(
        settings=settings,
        client=client,
        duration_seconds=args.duration_seconds,
        roundtrip_wait_seconds=args.roundtrip_wait_seconds,
        pause_seconds=args.pause_seconds,
        max_roundtrips=args.max_roundtrips,
        max_loss_usdt=Decimal(args.max_loss_usdt),
        jsonl_path=Path(args.jsonl_out),
    )
    Path(args.summary_out).write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def run_session(
    *,
    settings: Any,
    client: YellowClient,
    duration_seconds: int,
    roundtrip_wait_seconds: int,
    pause_seconds: int,
    max_roundtrips: int,
    max_loss_usdt: Decimal,
    jsonl_path: Path,
) -> dict[str, Any]:
    started_at = datetime.now(UTC)
    deadline = time.monotonic() + duration_seconds
    start_snapshot = account_snapshot(settings, client)
    start_balance = account_balance_usdt(start_snapshot)
    total_volume = Decimal("0")
    completed_roundtrips = 0
    failed_roundtrips = 0
    stop_reason = "duration_complete"

    with jsonl_path.open("w") as log:
        log_event(log, {"event": "session_start", "snapshot": start_snapshot})

        while time.monotonic() < deadline and completed_roundtrips < max_roundtrips:
            current_snapshot = account_snapshot(settings, client)
            current_balance = account_balance_usdt(current_snapshot)
            loss = start_balance - current_balance
            if loss >= max_loss_usdt:
                stop_reason = "max_loss_hit"
                break

            roundtrip = live_roundtrip_test(
                settings,
                client,
                wait_seconds=roundtrip_wait_seconds,
            )
            log_event(log, {"event": "roundtrip", "result": roundtrip})

            if not roundtrip.get("ok"):
                failed_roundtrips += 1
                stop_reason = "roundtrip_failed"
                close_result = close_position(settings, client)
                log_event(log, {"event": "emergency_close", "result": close_result})
                break

            completed_roundtrips += 1
            total_volume += Decimal(
                str(roundtrip.get("volume_estimate", {}).get("roundtrip_volume_usdt", "0"))
            )
            time.sleep(pause_seconds)

    final_snapshot = account_snapshot(settings, client)
    final_balance = account_balance_usdt(final_snapshot)
    final_loss = start_balance - final_balance
    summary = {
        "ok": True,
        "started_at": started_at.isoformat(),
        "ended_at": datetime.now(UTC).isoformat(),
        "duration_seconds_requested": duration_seconds,
        "completed_roundtrips": completed_roundtrips,
        "failed_roundtrips": failed_roundtrips,
        "stop_reason": stop_reason,
        "market": settings.market,
        "start_balance_usdt": str(start_balance),
        "final_balance_usdt": str(final_balance),
        "loss_usdt": str(final_loss),
        "total_roundtrip_volume_usdt": str(total_volume),
        "avg_volume_per_roundtrip_usdt": (
            str(total_volume / completed_roundtrips)
            if completed_roundtrips
            else "0"
        ),
        "positions_final": final_snapshot.get("positions"),
        "account_final": final_snapshot.get("account"),
        "jsonl_log": str(jsonl_path),
    }
    with jsonl_path.open("a") as log:
        log_event(log, {"event": "session_end", "summary": summary})
    return summary


def account_balance_usdt(snapshot: dict[str, Any]) -> Decimal:
    account = snapshot.get("account") or {}
    if account.get("total_account_balance") is not None:
        return Decimal(str(account["total_account_balance"]))
    return Decimal("0")


def log_event(log: Any, event: dict[str, Any]) -> None:
    event["timestamp"] = datetime.now(UTC).isoformat()
    log.write(json.dumps(event, sort_keys=True) + "\n")
    log.flush()


if __name__ == "__main__":
    raise SystemExit(main())
