from __future__ import annotations

import os
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path


def load_dotenv(path: str = ".env") -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    for raw_line in env_path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def env_decimal(name: str, default: str) -> Decimal:
    return Decimal(os.getenv(name, default))


@dataclass(frozen=True)
class Settings:
    api_key: str
    api_secret: str
    perps_account_id: str
    live_trading: bool
    confirm_live_trading: str
    confirm_transfer: str
    market: str
    side: str
    direction: str
    order_type: str
    leverage: Decimal
    account_usdt: Decimal
    margin_per_trade_usdt: Decimal
    max_position_usdt: Decimal
    max_daily_loss_usdt: Decimal
    max_trades_per_day: int
    loop_seconds: int
    require_flat: bool
    reduce_only: bool
    auth_base_url: str = "https://auth.api.yellow.pro"
    trade_base_url: str = "https://trade.api.yellow.pro"

    @property
    def live_unlocked(self) -> bool:
        return self.live_trading and self.confirm_live_trading == "I_ACCEPT_FULL_LOSS"


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        api_key=os.getenv("YELLOW_API_KEY", ""),
        api_secret=os.getenv("YELLOW_API_SECRET", ""),
        perps_account_id=os.getenv("MINIBOT_PERPS_ACCOUNT_ID", ""),
        live_trading=env_bool("LIVE_TRADING", False),
        confirm_live_trading=os.getenv("CONFIRM_LIVE_TRADING", ""),
        confirm_transfer=os.getenv("CONFIRM_TRANSFER", ""),
        market=os.getenv("MARKET", "ETHUSDT-PERP"),
        side=os.getenv("SIDE", "buy"),
        direction=os.getenv("DIRECTION", "long"),
        order_type=os.getenv("ORDER_TYPE", "market"),
        leverage=env_decimal("LEVERAGE", "2"),
        account_usdt=env_decimal("ACCOUNT_USDT", "10"),
        margin_per_trade_usdt=env_decimal("MARGIN_PER_TRADE_USDT", "5"),
        max_position_usdt=env_decimal("MAX_POSITION_USDT", "10"),
        max_daily_loss_usdt=env_decimal("MAX_DAILY_LOSS_USDT", "2"),
        max_trades_per_day=int(os.getenv("MAX_TRADES_PER_DAY", "3")),
        loop_seconds=int(os.getenv("LOOP_SECONDS", "10")),
        require_flat=env_bool("REQUIRE_FLAT", True),
        reduce_only=env_bool("REDUCE_ONLY", False),
    )
