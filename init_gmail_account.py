from __future__ import annotations

import argparse

from src.gmail_client import GmailClient


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Initialize OAuth token for one Gmail account")
    parser.add_argument("--credentials", required=True, help="OAuth client JSON for this account")
    parser.add_argument("--token", required=True, help="Output token JSON path")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    GmailClient(credentials_path=args.credentials, token_path=args.token)
    print(f"Token initialized: {args.token}")


if __name__ == "__main__":
    main()
