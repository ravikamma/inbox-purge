# Security & Privacy Policy

## Local-First Privacy Guarantee

- **No External Servers:** InboxPurge runs entirely on your local machine.
- **Minimal OAuth Scope:** Uses `https://www.googleapis.com/auth/gmail.modify`, allowing reversible Trash/Archive/Mark-Read actions without requesting permanent deletion (`mail.google.com`) or email sending (`gmail.send`) scopes.
- **Local Token Storage:** OAuth tokens are stored locally at `~/.config/inbox-purge/token.json` and can be removed anytime with `inbox-purge auth --logout`.

## Reporting a Vulnerability

If you discover a security issue, please open a private security advisory on GitHub or contact the repository maintainer directly rather than posting sensitive details in a public issue.
