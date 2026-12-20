# Contributing to InboxPurge

Thank you for your interest in improving **InboxPurge**!

## Development Setup

1. Clone the repository and create a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```
2. Run the unit test suite:
   ```bash
   PYTHONPATH=src python3 -m unittest discover -s tests -v
   ```

## Guidelines

- Keep `inbox_purge.parser` free of third-party dependencies so core parsing logic remains fast and portable.
- Never commit `credentials.json`, `token.json`, or any personal OAuth secrets.
- Add unit tests in `tests/` for any new header parsing, grouping, or CLI behavior.
