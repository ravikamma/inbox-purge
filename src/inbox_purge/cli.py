"""Command-line interface for InboxPurge."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .parser import SenderSummary, format_bytes

DEFAULT_CREDENTIALS_PATH = Path.home() / ".config" / "inbox-purge" / "credentials.json"


def _print_table(senders: list[SenderSummary], limit: int = 30) -> None:
    if not senders:
        print("No senders found.")
        return

    shown = senders[:limit]
    print(f"\n{'#':<4} {'Count':>6} {'Unread':>7} {'Size':>9} {'Unsub':>6}  {'Sender'}")
    print("-" * 78)
    for idx, s in enumerate(shown, start=1):
        unsub = "1-Clk" if s.unsubscribe.one_click_post else ("Yes" if s.unsubscribe.is_available else "-")
        label = f"{s.name} <{s.email}>"
        if len(label) > 42:
            label = label[:39] + "..."
        print(f"{idx:<4} {s.count:>6} {s.unread_count:>7} {format_bytes(s.total_bytes):>9} {unsub:>6}  {label}")
    if len(senders) > limit:
        print(f"... and {len(senders) - limit} more senders (use --limit to show more).")


def cmd_auth(args: argparse.Namespace) -> int:
    from .auth import get_credentials, revoke_credentials
    from .gmail_client import GmailClient

    if args.logout:
        removed = revoke_credentials()
        print("Signed out (cached token removed)." if removed else "No cached token found.")
        return 0

    creds = get_credentials(credentials_path=args.credentials, interactive=True)
    client = GmailClient(creds)
    profile = client.get_profile()
    print(f"Authenticated as {profile.get('emailAddress')} (total messages: {profile.get('messagesTotal')}).")
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    from .auth import get_credentials
    from .gmail_client import GmailClient

    creds = get_credentials(credentials_path=args.credentials, interactive=True)
    client = GmailClient(creds)

    senders = client.scan_senders(
        query=args.query,
        max_messages=args.max_messages,
        on_list_progress=lambda n, t: print(f"\rListing messages: {n}/{t}", end="", flush=True),
        on_meta_progress=lambda n, t: print(f"\rFetching metadata: {n}/{t}", end="", flush=True),
    )
    print()

    if args.json:
        payload = [
            {
                "email": s.email,
                "name": s.name,
                "domain": s.domain,
                "count": s.count,
                "unread_count": s.unread_count,
                "total_bytes": s.total_bytes,
                "one_click_unsubscribe": s.unsubscribe.one_click_post,
                "unsubscribe_url": s.unsubscribe.http_url,
                "unsubscribe_mailto": s.unsubscribe.mailto,
            }
            for s in senders
        ]
        print(json.dumps(payload, indent=2))
        return 0

    _print_table(senders, limit=args.limit)
    return 0


def cmd_purge(args: argparse.Namespace) -> int:
    from .auth import get_credentials
    from .gmail_client import GmailClient

    creds = get_credentials(credentials_path=args.credentials, interactive=True)
    client = GmailClient(creds)

    query = args.query
    if args.sender:
        sender_filter = " OR ".join(f"from:{s}" for s in args.sender)
        query = f"({query}) ({sender_filter})" if query else sender_filter

    senders = client.scan_senders(query=query, max_messages=args.max_messages)
    if args.min_count > 1:
        senders = [s for s in senders if s.count >= args.min_count]

    if not senders:
        print("No matching senders found.")
        return 0

    _print_table(senders, limit=30)
    all_ids = [mid for s in senders for mid in s.message_ids]
    total_bytes = sum(s.total_bytes for s in senders)
    print(f"\nMatched {len(all_ids)} emails across {len(senders)} sender(s) ({format_bytes(total_bytes)}).")

    if args.dry_run:
        print("[Dry run] No changes made.")
        return 0

    if not args.yes:
        reply = input(f"Proceed with '{args.action}' on {len(all_ids)} emails? [y/N]: ").strip().lower()
        if reply not in ("y", "yes"):
            print("Aborted.")
            return 0

    if args.action == "trash":
        count = client.batch_modify(all_ids, add_label_ids=["TRASH"], remove_label_ids=["INBOX"])
    elif args.action == "archive":
        count = client.batch_modify(all_ids, remove_label_ids=["INBOX"])
    elif args.action == "mark-read":
        count = client.batch_modify(all_ids, remove_label_ids=["UNREAD"])
    else:
        raise ValueError(f"Unsupported action: {args.action}")

    print(f"Done: {args.action} applied to {count} emails.")
    return 0


def cmd_unsubscribe(args: argparse.Namespace) -> int:
    from .auth import get_credentials
    from .gmail_client import GmailClient
    from .unsubscribe import execute_unsubscribe

    creds = get_credentials(credentials_path=args.credentials, interactive=True)
    client = GmailClient(creds)

    query = args.query
    if args.sender:
        sender_filter = " OR ".join(f"from:{s}" for s in args.sender)
        query = f"({query}) ({sender_filter})" if query else sender_filter

    senders = [
        s for s in client.scan_senders(query=query, max_messages=args.max_messages)
        if s.unsubscribe.is_available
    ]

    if not senders:
        print("No unsubscribable senders found.")
        return 0

    _print_table(senders, limit=30)
    if args.dry_run:
        print("[Dry run] No unsubscribe requests sent.")
        return 0

    if not args.yes:
        reply = input(f"Unsubscribe from {len(senders)} sender(s)? [y/N]: ").strip().lower()
        if reply not in ("y", "yes"):
            print("Aborted.")
            return 0

    for s in senders:
        res = execute_unsubscribe(s.unsubscribe, open_browser_fallback=not args.no_browser)
        status = "OK" if res.ok else "FAILED"
        print(f"[{status}] {s.email} via {res.method}: {res.detail}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="inbox-purge",
        description="Private, local-first Gmail cleaner: group senders, mass unsubscribe, and bulk purge.",
    )
    parser.add_argument(
        "--credentials",
        type=Path,
        default=DEFAULT_CREDENTIALS_PATH,
        help=f"Path to Google OAuth Desktop credentials.json (default: {DEFAULT_CREDENTIALS_PATH})",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p_auth = sub.add_parser("auth", help="Authenticate with Gmail OAuth or sign out")
    p_auth.add_argument("--logout", action="store_true", help="Remove cached OAuth token")
    p_auth.set_defaults(func=cmd_auth)

    p_scan = sub.add_parser("scan", help="Scan emails and group by sender")
    p_scan.add_argument("-q", "--query", default="in:inbox", help="Gmail search query (default: in:inbox)")
    p_scan.add_argument("-n", "--max-messages", type=int, default=1000, help="Max messages to scan")
    p_scan.add_argument("--limit", type=int, default=30, help="Max senders to print")
    p_scan.add_argument("--json", action="store_true", help="Output JSON instead of table")
    p_scan.set_defaults(func=cmd_scan)

    p_purge = sub.add_parser("purge", help="Bulk trash, archive, or mark-read matching senders")
    p_purge.add_argument("-q", "--query", default="in:inbox", help="Gmail search query")
    p_purge.add_argument("-s", "--sender", action="append", help="Target sender email/domain (repeatable)")
    p_purge.add_argument("-n", "--max-messages", type=int, default=1000, help="Max messages to scan")
    p_purge.add_argument("--min-count", type=int, default=1, help="Only act on senders with at least N emails")
    p_purge.add_argument("--action", choices=["trash", "archive", "mark-read"], default="trash")
    p_purge.add_argument("--dry-run", action="store_true", help="Preview without modifying Gmail")
    p_purge.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt")
    p_purge.set_defaults(func=cmd_purge)

    p_unsub = sub.add_parser("unsubscribe", help="Unsubscribe from matching senders via List-Unsubscribe")
    p_unsub.add_argument("-q", "--query", default="category:promotions", help="Gmail search query")
    p_unsub.add_argument("-s", "--sender", action="append", help="Target sender email/domain (repeatable)")
    p_unsub.add_argument("-n", "--max-messages", type=int, default=500, help="Max messages to scan")
    p_unsub.add_argument("--no-browser", action="store_true", help="Only execute RFC 8058 one-click POSTs")
    p_unsub.add_argument("--dry-run", action="store_true", help="Preview without unsubscribing")
    p_unsub.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt")
    p_unsub.set_defaults(func=cmd_unsubscribe)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
