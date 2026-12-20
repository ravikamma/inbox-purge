# Architecture & Design

## Package Layout

- `inbox_purge.parser`: Pure-Python RFC 5322 `From` header normalization, RFC 2369/8058 `List-Unsubscribe` parsing, and sender aggregation.
- `inbox_purge.auth`: Local Desktop OAuth 2.0 flow (`InstalledAppFlow`) with token caching in `~/.config/inbox-purge/token.json`.
- `inbox_purge.gmail_client`: Two-phase Gmail API scanner (`messages.list` + bounded-concurrency `messages.get?format=metadata`), exponential backoff on HTTP `429`/`503`, and chunked `messages.batchModify` (1,000 IDs per request).
- `inbox_purge.unsubscribe`: Executes RFC 8058 `List-Unsubscribe=One-Click` POST requests when supported, falling back to opening HTTP links or `mailto:` URIs in the system browser.
- `inbox_purge.cli`: `argparse`-based CLI (`auth`, `scan`, `purge`, `unsubscribe`) with `--dry-run` and interactive confirmation.
