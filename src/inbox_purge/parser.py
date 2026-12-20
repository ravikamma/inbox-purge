"""Pure-Python parsers for RFC 5322 From headers, RFC 2369/8058 unsubscribe headers, and sender grouping."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterable, Optional

_ANGLE_FROM_RE = re.compile(r'^(?:"?([^"]*?)"?\s*)?<([^>\s]+@[^>\s]+)>$')
_EMAIL_ONLY_RE = re.compile(r"([^\s<>]+@[^\s<>]+)")
_UNSUB_URI_RE = re.compile(r"<([^>]+)>")
_ONE_CLICK_RE = re.compile(r"list-unsubscribe\s*=\s*one-click", re.IGNORECASE)


@dataclass
class UnsubscribeTarget:
    """Parsed unsubscribe endpoints from email headers."""

    http_url: Optional[str] = None
    mailto: Optional[str] = None
    one_click_post: bool = False

    @property
    def is_available(self) -> bool:
        return bool(self.http_url or self.mailto)


@dataclass
class SenderSummary:
    """Aggregated statistics and message IDs for a single normalized sender."""

    email: str
    name: str
    domain: str
    count: int = 0
    unread_count: int = 0
    total_bytes: int = 0
    newest_date: int = 0
    oldest_date: int = 0
    sample_subject: str = "(No subject)"
    message_ids: list[str] = field(default_factory=list)
    unsubscribe: UnsubscribeTarget = field(default_factory=UnsubscribeTarget)


def parse_from_header(raw_from: str) -> tuple[str, str, str]:
    """Return (display_name, normalized_email, domain) from a raw From header."""
    if not raw_from or not isinstance(raw_from, str):
        return ("Unknown Sender", "unknown@unknown", "unknown")

    trimmed = raw_from.strip()
    match = _ANGLE_FROM_RE.match(trimmed)

    name = ""
    email = ""
    if match:
        name = (match.group(1) or "").strip().strip('"')
        email = match.group(2).strip().lower()
    else:
        email_match = _EMAIL_ONLY_RE.search(trimmed)
        email = email_match.group(1).strip().lower() if email_match else trimmed.lower()

    if not name:
        name = email.split("@", 1)[0] or email

    domain = email.split("@", 1)[1] if "@" in email else "unknown"
    return (name, email, domain)


def parse_unsubscribe_headers(
    list_unsubscribe: str, list_unsubscribe_post: str = ""
) -> UnsubscribeTarget:
    """Parse RFC 2369 List-Unsubscribe and RFC 8058 List-Unsubscribe-Post headers."""
    if not list_unsubscribe or not isinstance(list_unsubscribe, str):
        return UnsubscribeTarget()

    http_url: Optional[str] = None
    mailto: Optional[str] = None

    for raw_uri in _UNSUB_URI_RE.findall(list_unsubscribe):
        uri = raw_uri.strip()
        lower = uri.lower()
        if http_url is None and (lower.startswith("https://") or lower.startswith("http://")):
            http_url = uri
        elif mailto is None and lower.startswith("mailto:"):
            mailto = uri

    one_click = bool(
        http_url
        and isinstance(list_unsubscribe_post, str)
        and _ONE_CLICK_RE.search(list_unsubscribe_post)
    )

    return UnsubscribeTarget(http_url=http_url, mailto=mailto, one_click_post=one_click)


def group_messages_by_sender(messages: Iterable[dict[str, Any]]) -> list[SenderSummary]:
    """Group message metadata records by normalized sender email, sorted descending by count."""
    by_email: dict[str, SenderSummary] = {}

    for msg in messages:
        name, email, domain = parse_from_header(msg.get("from", ""))
        entry = by_email.get(email)
        if entry is None:
            entry = SenderSummary(
                email=email,
                name=name,
                domain=domain,
                oldest_date=2**63 - 1,
                sample_subject=msg.get("subject") or "(No subject)",
            )
            by_email[email] = entry

        if entry.name == entry.email.split("@", 1)[0] and name != entry.name:
            entry.name = name

        entry.count += 1
        if msg.get("is_unread"):
            entry.unread_count += 1
        entry.total_bytes += int(msg.get("size_estimate") or 0)
        entry.message_ids.append(msg["id"])

        internal_date = int(msg.get("internal_date") or 0)
        if internal_date:
            if internal_date > entry.newest_date:
                entry.newest_date = internal_date
                if msg.get("subject"):
                    entry.sample_subject = msg["subject"]
            if internal_date < entry.oldest_date:
                entry.oldest_date = internal_date

        raw_unsub = msg.get("list_unsubscribe", "")
        if raw_unsub and not entry.unsubscribe.is_available:
            parsed_unsub = parse_unsubscribe_headers(
                raw_unsub, msg.get("list_unsubscribe_post", "")
            )
            if parsed_unsub.is_available:
                entry.unsubscribe = parsed_unsub

    results = []
    for entry in by_email.values():
        if entry.oldest_date == 2**63 - 1:
            entry.oldest_date = 0
        results.append(entry)

    results.sort(key=lambda s: s.count, reverse=True)
    return results


def format_bytes(num_bytes: int) -> str:
    """Format byte counts into human-readable KB/MB/GB strings."""
    if not num_bytes or num_bytes <= 0:
        return "0 MB"
    mb = num_bytes / (1024 * 1024)
    if mb < 1:
        return f"{max(1, round(num_bytes / 1024))} KB"
    if mb >= 1024:
        return f"{mb / 1024:.2f} GB"
    return f"{mb:.1f} MB"
