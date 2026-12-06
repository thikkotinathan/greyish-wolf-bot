"""One-time helper to generate credentials/token.json from credentials/client_secret.json for GitHub Secrets."""

from __future__ import annotations

from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

BASE_DIR = Path(__file__).resolve().parent
CREDS_DIR = BASE_DIR / "credentials"
CLIENT_SECRET = CREDS_DIR / "client_secret.json"
TOKEN_OUT = CREDS_DIR / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def main():
    if not CLIENT_SECRET.exists():
        raise FileNotFoundError(
            f"Place your Google Cloud OAuth Desktop client file at: {CLIENT_SECRET}\n"
            "Then re-run: python get_youtube_token.py"
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    TOKEN_OUT.write_text(creds.to_json(), encoding="utf-8")
    print(f"\nSaved refreshable OAuth token -> {TOKEN_OUT}")
    print("Now copy the contents of BOTH files into GitHub Repository Secrets:")
    print(f"  1) YT_CLIENT_SECRET_JSON <- {CLIENT_SECRET}")
    print(f"  2) YT_TOKEN_JSON         <- {TOKEN_OUT}")


if __name__ == "__main__":
    main()
