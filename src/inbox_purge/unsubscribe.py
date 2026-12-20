"""Execute RFC 8058 one-click POST or browser/mailto fallback unsubscribes."""

from __future__ import annotations

import webbrowser
from dataclasses import dataclass

import requests

from .parser import UnsubscribeTarget


@dataclass
class UnsubscribeResult:
    method: str
    ok: bool
    detail: str = ""


def execute_unsubscribe(
    target: UnsubscribeTarget,
    open_browser_fallback: bool = True,
) -> UnsubscribeResult:
    """Attempt one-click POST unsubscribe, falling back to browser tab or mailto."""
    if not target.is_available:
        return UnsubscribeResult(method="none", ok=False, detail="No unsubscribe header found")

    if target.one_click_post and target.http_url:
        try:
            resp = requests.post(
                target.http_url,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data="List-Unsubscribe=One-Click",
                timeout=15,
            )
            if 200 <= resp.status_code < 400:
                return UnsubscribeResult(
                    method="one-click-post", ok=True, detail=f"HTTP {resp.status_code}"
                )
        except requests.RequestException as exc:
            if not open_browser_fallback:
                return UnsubscribeResult(method="one-click-post", ok=False, detail=str(exc))

    if target.http_url:
        if open_browser_fallback:
            webbrowser.open(target.http_url)
            return UnsubscribeResult(
                method="browser", ok=True, detail=f"Opened {target.http_url}"
            )
        return UnsubscribeResult(method="http-url", ok=True, detail=target.http_url)

    if target.mailto:
        if open_browser_fallback:
            webbrowser.open(target.mailto)
        return UnsubscribeResult(method="mailto", ok=True, detail=target.mailto)

    return UnsubscribeResult(method="none", ok=False, detail="No valid unsubscribe URI")
