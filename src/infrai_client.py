import json
import os
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request failed: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url="https://api.infrai.cc/v1"):
        self.key = key or os.environ.get("INFRAI_API_KEY", "")
        self.base_url = base_url.rstrip("/")
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required")

    def request(self, method: str, path: str, body: dict[str, Any] | None = None,
                query: dict[str, str] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urlencode(query)
        payload = json.dumps(body).encode() if body is not None else None
        request = Request(url, data=payload, method=method, headers={
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
        })
        for attempt in range(3):
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read().decode()
                envelope = json.loads(raw)
                if not envelope.get("ok"):
                    error = envelope.get("error", {})
                    raise InfraiError(error.get("code", "REQUEST_FAILED"), error, status)
                return envelope
            except HTTPError as exc:
                raw = exc.read().decode()
                try:
                    envelope = json.loads(raw)
                except json.JSONDecodeError:
                    envelope = {"ok": False, "error": {"code": "HTTP_ERROR"}}
                if not envelope.get("ok"):
                    error = envelope.get("error", {})
                    if exc.code < 500 and exc.code != 429:
                        raise InfraiError(error.get("code", "REQUEST_FAILED"), error, exc.code)
                if exc.code != 429 and exc.code < 500:
                    raise InfraiError(error.get("code", "REQUEST_FAILED"), error, exc.code)
                if attempt == 2:
                    raise InfraiError(error.get("code", "REQUEST_FAILED"), error, exc.code)
                delay = float(exc.headers.get("Retry-After", 2 ** attempt))
                time.sleep(delay)
            except URLError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("request retry loop ended unexpectedly")

    def account_balance(self) -> dict[str, Any]:
        return self.request("GET", "/v1/account/balance")

    def account_autorecharge_configure(self, trigger_balance: float, recharge_amount: float) -> dict[str, Any]:
        return self.request("PUT", "/v1/account/autorecharge/configure", {
            "trigger_balance": trigger_balance,
            "recharge_amount": recharge_amount,
        })

    def email_send(self, to: str, subject: str, body: str) -> dict[str, Any]:
        return self.request("POST", "/v1/email/send", {
            "to": to,
            "subject": subject,
            "body": body,
        })
