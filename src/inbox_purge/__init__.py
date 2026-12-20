"""InboxPurge: Private, local-first Gmail cleaner."""

__version__ = "1.0.0"

from .parser import (
    SenderSummary,
    UnsubscribeTarget,
    format_bytes,
    group_messages_by_sender,
    parse_from_header,
    parse_unsubscribe_headers,
)

__all__ = [
    "__version__",
    "SenderSummary",
    "UnsubscribeTarget",
    "format_bytes",
    "group_messages_by_sender",
    "parse_from_header",
    "parse_unsubscribe_headers",
]
