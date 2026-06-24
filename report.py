from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from bot import preflight
from config import load_settings
from volume_analysis import build_scenarios
from yellow_client import YellowClient


def main() -> int:
    parser = argparse.ArgumentParser(description="Write reproducible bot status report")
    parser.add_argument("--account-usdt", default="10")
    parser.add_argument("--margin-per-trade-usdt", default="5")
    parser.add_argument("--round-trips", default="10")
    parser.add_argument("--json-out", default="status-report.json")
    parser.add_argument("--md-out", default="status-report.md")
    args = parser.parse_args()

    settings = load_settings()
    client = YellowClient(
        api_key=settings.api_key,
        api_secret=settings.api_secret,
        trade_base_url=settings.trade_base_url,
    )
    public_client = YellowClient(trade_base_url=settings.trade_base_url)

    report = build_report(
        settings=settings,
        client=client,
        public_client=public_client,
        account_usdt=Decimal(args.account_usdt),
        margin_per_trade=Decimal(args.margin_per_trade_usdt),
        round_trips=Decimal(args.round_trips),
    )

    json_path = Path(args.json_out)
    md_path = Path(args.md_out)
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    md_path.write_text(render_markdown(report))
    print(json.dumps({"ok": True, "json": str(json_path), "markdown": str(md_path)}, indent=2))
    return 0


def build_report(
    *,
    settings: Any,
    client: YellowClient,
    public_client: YellowClient,
    account_usdt: Decimal,
    margin_per_trade: Decimal,
    round_trips: Decimal,
) -> dict[str, Any]:
    scenarios = build_scenarios(
        client=public_client,
        account_usdt=account_usdt,
        margin_per_trade=margin_per_trade,
        round_trips=round_trips,
    )
    eth_2x = next(
        row
        for row in scenarios
        if row["market"] == "ETHUSDT-PERP" and row["leverage"] == "2"
    )
    safe_first_trade = next(
        row
        for row in build_scenarios(
            client=public_client,
            account_usdt=account_usdt,
            margin_per_trade=Decimal("2"),
            round_trips=Decimal("1"),
        )
        if row["market"] == "ETHUSDT-PERP" and row["leverage"] == "1"
    )

    live_summary_exists = Path("live-roundtrip-summary.md").exists()
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "bot_status": {
            "built": True,
            "transfer_done": "previously verified: 10 USDT perps, 2 USDT spot",
            "live_trade_sent": live_summary_exists,
            "live_trade_blocker": (
                "none for tiny test; larger trades need leverage behavior check"
                if live_summary_exists
                else "missing exact user confirmation for live market order"
            ),
            "difficulty_1_to_10": 6,
        },
        "preflight": preflight(settings, client),
        "safe_first_trade": safe_first_trade,
        "volume_reference": {
            "account_usdt": str(account_usdt),
            "margin_per_trade_usdt": str(margin_per_trade),
            "round_trips": str(round_trips),
            "eth_2x_roundtrip_volume_usdt": eth_2x["round_trip_volume_usdt"],
            "eth_2x_10_roundtrips_volume_usdt": eth_2x["10_round_trips_volume_usdt"],
        },
        "scenarios": scenarios,
        "difficulty_breakdown": {
            "read_only_bot": 3,
            "dry_run_strategy_bot": 4,
            "safe_live_bot": 7,
            "competition_winning_bot": 9,
        },
    }


def render_markdown(report: dict[str, Any]) -> str:
    safe = report["safe_first_trade"]
    volume = report["volume_reference"]
    status = report["bot_status"]
    rows = "\n".join(
        "| {market} | {leverage}x | {amount} | {round_trip_volume_usdt} | {ten} | {note} |".format(
            ten=row.get("10_round_trips_volume_usdt", ""),
            **row,
        )
        for row in report["scenarios"]
    )
    confirm_note = (
        "Tiny live guarded open+close already ran. Before larger trades, confirm leverage behavior because live position reported `10x` while order body requested `1x`."
        if status["live_trade_sent"]
        else "To run live guarded open+close:"
    )
    return f"""# Yellow.pro Mini Bot Status

Generated: `{report["generated_at"]}`

## Status

- Bot built: `{status["built"]}`
- Transfer: `{status["transfer_done"]}`
- Live trade sent: `{status["live_trade_sent"]}`
- Blocker: `{status["live_trade_blocker"]}`
- Difficulty: `{status["difficulty_1_to_10"]}/10`

## Safe First Trade

- Market: `{safe["market"]}`
- Leverage: `{safe["leverage"]}x`
- Amount: `{safe["amount"]}`
- One-way notional: `{safe["one_way_notional_usdt"]} USDT`
- Roundtrip volume estimate: `{safe["round_trip_volume_usdt"]} USDT`

## Volume Reference

With `{volume["account_usdt"]} USDT`, `{volume["margin_per_trade_usdt"]} USDT` margin/trade, `{volume["round_trips"]}` round trips:

- ETH 2x roundtrip volume: `{volume["eth_2x_roundtrip_volume_usdt"]} USDT`
- ETH 2x 10-roundtrip volume: `{volume["eth_2x_10_roundtrips_volume_usdt"]} USDT`

## Scenarios

| Market | Lev | Amount | Roundtrip vol | 10 roundtrips vol | Note |
|---|---:|---:|---:|---:|---|
{rows}

## Live Test

{confirm_note}

```text
I confirm live test: ETHUSDT-PERP buy long, leverage 1, max notional 2 USDT, max loss 1 USDT.
```
"""


if __name__ == "__main__":
    raise SystemExit(main())
