from __future__ import annotations

import hashlib
import hmac
import json
import time
from decimal import Decimal
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class YellowApiError(RuntimeError):
    pass


class YellowClient:
    def __init__(
        self,
        *,
        api_key: str = "",
        api_secret: str = "",
        trade_base_url: str = "https://trade.api.yellow.pro",
    ) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.trade_base_url = trade_base_url.rstrip("/")

    def exchange_info(self) -> dict[str, Any]:
        return self.public_get("/perpetual/exchangeInfo")

    def funding_rates(self, *, page_size: int = 20) -> dict[str, Any]:
        return self.public_get("/perpetual/funding-rates", {"page_size": page_size})

    def accounts(self) -> Any:
        return self.signed_get("/perpetual/accounts")

    def spot_accounts(self) -> Any:
        return self.signed_get("/spot/accounts")

    def account(self, app_session_id: str) -> Any:
        return self.signed_get("/perpetual/account", {"app_session_id": app_session_id})

    def positions(self, app_session_id: str) -> Any:
        return self.signed_get("/perpetual/positions", {"app_session_id": app_session_id})

    def orders(self, app_session_id: str, market: str | None = None) -> Any:
        query: dict[str, Any] = {"app_session_id": app_session_id}
        if market:
            query["market"] = market
        return self.signed_get("/perpetual/orders", query)

    def place_order(self, body: dict[str, Any]) -> Any:
        return self.signed_request("POST", "/perpetual/order", body=body)

    def transfer(self, body: dict[str, Any]) -> Any:
        return self.signed_request("POST", "/accounts/transfer", body=body)

    def public_get(self, path: str, query: dict[str, Any] | None = None) -> Any:
        return self._request("GET", path, query=query, signed=False)

    def signed_get(self, path: str, query: dict[str, Any] | None = None) -> Any:
        return self.signed_request("GET", path, query=query)

    def signed_request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
    ) -> Any:
        if not self.api_key or not self.api_secret:
            raise YellowApiError("Missing auth: set both YELLOW_API_KEY and YELLOW_API_SECRET")
        return self._request(method, path, query=query, body=body, signed=True)

    def _request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
        signed: bool,
    ) -> Any:
        query = query or {}
        method = method.upper()
        url = self.trade_base_url + path
        if query:
            url += "?" + urlencode(query)

        payload = None
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "yellow-pro-mini-bot/0.1",
            "Accept": "application/json",
        }
        if body is not None:
            payload = json.dumps(body, separators=(",", ":")).encode()

        if signed:
            headers.update(self._auth_headers(method, path, query=query, body=body))

        req = Request(url, data=payload, headers=headers, method=method)
        try:
            with urlopen(req, timeout=20) as response:
                raw = response.read()
                if not raw:
                    return None
                return json.loads(raw)
        except HTTPError as exc:
            details = exc.read().decode(errors="replace")
            raise YellowApiError(f"HTTP {exc.code}: {details}") from exc

    def _auth_headers(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any],
        body: dict[str, Any] | None,
    ) -> dict[str, str]:
        timestamp = str(int(time.time()))
        canonical = (
            canonical_from_query(query)
            if method in {"GET", "DELETE"}
            else canonical_from_body(body or {})
        )
        prehash = method + path + timestamp + canonical
        signature = hmac.new(
            self.api_secret.encode(), prehash.encode(), hashlib.sha256
        ).hexdigest()
        return {
            "X-API-KEY": self.api_key,
            "X-TIMESTAMP": timestamp,
            "X-SIGNATURE": signature,
        }


def canonical_from_body(body: dict[str, Any]) -> str:
    return "|".join(f"{key}={stringify(body[key])}" for key in sorted(body))


def canonical_from_query(query: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in sorted(query):
        value = query[key]
        if isinstance(value, (list, tuple)):
            value = ",".join(sorted(str(item) for item in value))
        parts.append(f"{key}={stringify(value)}")
    return "|".join(parts)


def stringify(value: Any) -> str:
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
