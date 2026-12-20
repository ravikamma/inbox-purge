"""Local OAuth 2.0 credential management for Gmail API access."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
DEFAULT_CONFIG_DIR = Path.home() / ".config" / "inbox-purge"
DEFAULT_TOKEN_PATH = DEFAULT_CONFIG_DIR / "token.json"
DEFAULT_CREDENTIALS_PATH = DEFAULT_CONFIG_DIR / "credentials.json"


def get_credentials(
    credentials_path: Optional[Path] = None,
    token_path: Optional[Path] = None,
    interactive: bool = True,
) -> Credentials:
    """Load cached OAuth credentials, refreshing or running local browser flow if needed."""
    creds_file = Path(credentials_path) if credentials_path else DEFAULT_CREDENTIALS_PATH
    token_file = Path(token_path) if token_path else DEFAULT_TOKEN_PATH

    creds: Optional[Credentials] = None
    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not interactive:
            raise RuntimeError("No valid cached token. Run `inbox-purge auth` first.")
        if not creds_file.exists():
            raise FileNotFoundError(
                f"OAuth client file not found at {creds_file}. "
                "Download your Desktop OAuth client JSON from Google Cloud Console "
                "and save it there (or pass --credentials)."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(creds_file), SCOPES)
        creds = flow.run_local_server(port=0)

    token_file.parent.mkdir(parents=True, exist_ok=True)
    token_file.write_text(creds.to_json(), encoding="utf-8")
    return creds


def revoke_credentials(token_path: Optional[Path] = None) -> bool:
    """Delete the locally cached OAuth token file."""
    token_file = Path(token_path) if token_path else DEFAULT_TOKEN_PATH
    if token_file.exists():
        token_file.unlink()
        return True
    return False
