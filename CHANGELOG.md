# Changelog

All notable changes to this project are documented in this file.

## [1.0.0] - 2026-12-20

### Added
- Initial release of `inbox-purge` Python package and CLI (`auth`, `scan`, `purge`, `unsubscribe`).
- Pure-Python RFC 5322 `From` parser, RFC 2369/8058 `List-Unsubscribe` parser, and sender aggregator.
- Rate-limit-aware Gmail REST API client with bounded concurrency and chunked `batchModify` (up to 1,000 IDs/call).
- Unit test suite (`tests/test_parser.py`) and GitHub Actions CI workflow.
- Documentation pages (`docs/index.md`, `docs/setup.md`, `docs/architecture.md`), `CONTRIBUTING.md`, `SECURITY.md`, and `LICENSE`.
