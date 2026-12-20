"""Gmail REST API client with bounded concurrency, exponential backoff, and batch modify."""

from __future__ import annotations

import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Optional

import requests
from google.oauth2.credentials import Credentials

from .parser import SenderSummary, group_messages_by_sender

GMAIL_API_BASE = "https://gmail.googleapis.com/gmail/v1/users/me"
BATCH_MODIFY_LIMIT = 1000
METADATA_WORKERS = 12


class GmailClient:
    """Thin, rate-limit-aware wrapper around Gmail REST API v1."""

    def __init__(self, credentials: Credentials) -> None:
        self._credentials = credentials
        self._session = requests.Session()

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._credentials.token}"}

    def _request_with_backoff(
        self,
        method: str,
        url: str,
        retries: int = 4,
        **kwargs: Any,
    ) -> dict[str, Any]:
        delay = 0.5
        for attempt in range(retries + 1):
            resp = self._session.request(
                method, url, headers=self._headers(), timeout=30, **kwargs
            )
            if resp.ok:
                return resp.json() if resp.content else {}

            if resp.status_code in (429, 503) and attempt < retries:
                time.sleep(delay + random.uniform(0, 0.25))
                delay *= 2
                continue

            raise RuntimeError(f"Gmail API {resp.status_code}: {resp.text}")

        raise RuntimeError("Gmail API request failed after retries")

    def get_profile(self) -> dict[str, Any]:
        return self._request_with_backoff("GET", f"{GMAIL_API_BASE}/profile")

    def list_message_ids(
        self,
        query: str = "in:inbox",
        max_messages: int = 1000,
        on_progress: Optional[Callable[[int, int], None]] = None,
    ) -> list[str]:
        ids: list[str] = []
        page_token: Optional[str] = None

        while len(ids) < max_messages:
            params: dict[str, Any] = {
                "maxResults": min(500, max_messages - len(ids)),
            }
            if query:
                params["q"] = query
            if page_token:
                params["pageToken"] = page_token

            data = self._request_with_backoff(
                "GET", f"{GMAIL_API_BASE}/messages", params=params
            )
            for m in data.get("messages", []):
                ids.append(m["id"])
                if len(ids) >= max_messages:
                    break

            if on_progress:
                on_progress(len(ids), max_messages)

            page_token = data.get("nextPageToken")
            if not page_token:
                break

        return ids

    @staticmethod
    def _header_value(headers: list[dict[str, str]], target: str) -> str:
        target_lower = target.lower()
        for h in headers:
            if h.get("name", "").lower() == target_lower:
                return h.get("value", "")
        return ""

    def _fetch_single_metadata(self, msg_id: str) -> Optional[dict[str, Any]]:
        url = f"{GMAIL_API_BASE}/messages/{msg_id}"
        params = [
            ("format", "metadata"),
            ("metadataHeaders", "From"),
            ("metadataHeaders", "Subject"),
            ("metadataHeaders", "List-Unsubscribe"),
            ("metadataHeaders", "List-Unsubscribe-Post"),
            ("fields", "id,labelIds,sizeEstimate,internalDate,payload/headers"),
        ]
        msg = self._request_with_backoff("GET", url, params=params)
        headers = msg.get("payload", {}).get("headers", [])
        return {
            "id": msg["id"],
            "from": self._header_value(headers, "From"),
            "subject": self._header_value(headers, "Subject"),
            "list_unsubscribe": self._header_value(headers, "List-Unsubscribe"),
            "list_unsubscribe_post": self._header_value(headers, "List-Unsubscribe-Post"),
            "internal_date": int(msg.get("internalDate") or 0),
            "is_unread": "UNREAD" in msg.get("labelIds", []),
            "size_estimate": int(msg.get("sizeEstimate") or 0),
        }

    def scan_senders(
        self,
        query: str = "in:inbox",
        max_messages: int = 1000,
        on_list_progress: Optional[Callable[[int, int], None]] = None,
        on_meta_progress: Optional[Callable[[int, int], None]] = None,
    ) -> list[SenderSummary]:
        ids = self.list_message_ids(
            query=query, max_messages=max_messages, on_progress=on_list_progress
        )
        if not ids:
            return []

        records: list[dict[str, Any]] = []
        total = len(ids)
        completed = 0

        with ThreadPoolExecutor(max_workers=METADATA_WORKERS) as pool:
            futures = {pool.submit(self._fetch_single_metadata, mid): mid for mid in ids}
            for fut in as_completed(futures):
                try:
                    rec = fut.result()
                    if rec is not None:
                        records.append(rec)
                except Exception:
                    pass
                completed += 1
                if on_meta_progress and (completed % 25 == 0 or completed == total):
                    on_meta_progress(completed, total)

        return group_messages_by_sender(records)

    def batch_modify(
        self,
        message_ids: list[str],
        add_label_ids: Optional[list[str]] = None,
        remove_label_ids: Optional[list[str]] = None,
    ) -> int:
        processed = 0
        for i in range(0, len(message_ids), BATCH_MODIFY_LIMIT):
            chunk = message_ids[i : i + BATCH_MODIFY_LIMIT]
            self._request_with_backoff(
                "POST",
                f"{GMAIL_API_BASE}/messages/batchModify",
                json={
                    "ids": chunk,
                    "addLabelIds": add_label_ids or [],
                    "removeLabelIds": remove_label_ids or [],
                },
            )
            processed += len(chunk)
        return processed
