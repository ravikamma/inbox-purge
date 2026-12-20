# InboxPurge (Python)

A private, 100% free, local-first Python package and CLI to declutter your Gmail inbox: group emails by sender, mass-unsubscribe via RFC 2369 / RFC 8058 (`List-Unsubscribe`), and bulk-trash, archive, or mark emails as read using your own Google Cloud OAuth Desktop client.

Zero third-party servers. Zero subscriptions. Your email metadata never leaves your machine except for direct calls to Google's Gmail API and the unsubscribe endpoints you choose.

## Features

- **Sender Grouping & Analytics:** Scans any Gmail query (`in:inbox`, `category:promotions`, `older_than:6m`, etc.) and aggregates count, unread count, and estimated size by sender.
- **One-Click & Bulk Unsubscribe:** Parses `List-Unsubscribe` and `List-Unsubscribe-Post` headers; sends RFC 8058 `List-Unsubscribe=One-Click` POST requests automatically or falls back to opening the unsubscribe link in your browser.
- **Safe Bulk Purge:** Moves emails to Trash (recoverable for 30 days), archives, or marks read in batches of up to 1,000 IDs via `messages.batchModify`, with `--dry-run` and interactive confirmation.
- **Rate-Limit Aware:** Uses bounded concurrency and exponential backoff on HTTP `429` / `503`.

## Installation

```bash
pip install -e .
```

## Quick Start

1. **Create a free Google Cloud Desktop OAuth client** (see [docs/setup.md](docs/setup.md)) and save the downloaded JSON to `~/.config/inbox-purge/credentials.json`.
2. **Authenticate once:**
   ```bash
   inbox-purge auth
   ```
3. **Scan your inbox or promotions:**
   ```bash
   inbox-purge scan -q "category:promotions" -n 1000
   ```
4. **Preview a bulk purge (dry run):**
   ```bash
   inbox-purge purge -q "category:promotions" -s promo@example.com --dry-run
   ```
5. **Unsubscribe from newsletters:**
   ```bash
   inbox-purge unsubscribe -q "category:promotions" --dry-run
   ```

## Documentation Pages

- [Project Home & Overview](docs/index.md)
- [Google Cloud OAuth Setup Guide](docs/setup.md)
- [Architecture & API Design](docs/architecture.md)
- [Contributing Guidelines](CONTRIBUTING.md)
- [Security & Privacy Policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
