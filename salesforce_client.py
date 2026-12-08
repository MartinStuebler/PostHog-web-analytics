"""Minimal Salesforce REST client for the Agent Sandbox test org only."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request


API_VERSION = "v60.0"


class SalesforceError(RuntimeError):
    pass


def _instance_url(instance_url: str) -> str:
    parsed = urllib.parse.urlparse(instance_url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise SalesforceError("Salesforce instance URL must use HTTPS")
    return f"{parsed.scheme}://{parsed.netloc}"


def _account_url(instance_url: str, account_id: str = "") -> str:
    base = f"{_instance_url(instance_url)}/services/data/{API_VERSION}/sobjects/Account"
    if not account_id:
        return base
    return f"{base}/{urllib.parse.quote(account_id, safe='')}"


def request(url: str, access_token: str, method: str = "GET", body: dict | None = None) -> bytes:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise SalesforceError(f"Salesforce rejected request ({exc.code}): {detail}") from exc
    except urllib.error.URLError as exc:
        raise SalesforceError(f"Could not reach Salesforce: {exc.reason}") from exc


def _json(raw: bytes, action: str) -> dict:
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SalesforceError(f"Salesforce returned invalid {action} response") from exc


def create_test_account(name: str, instance_url: str, access_token: str) -> dict:
    result = _json(request(_account_url(instance_url), access_token, "POST", {"Name": name}), "create")
    if not result.get("success") or not result.get("id"):
        raise SalesforceError("Salesforce did not create the test Account")
    return result


def read_account(account_id: str, instance_url: str, access_token: str) -> dict:
    return _json(request(f"{_account_url(instance_url, account_id)}?fields=Id%2CName", access_token), "read")


def delete_account(account_id: str, instance_url: str, access_token: str) -> None:
    request(_account_url(instance_url, account_id), access_token, "DELETE")
