from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import List

from src.gmail_client import GmailClient
from src.spam_detector import SpamDetector

DEFAULT_QUERY = "in:inbox newer_than:7d"
DEFAULT_ACCOUNTS_CONFIG = "accounts.json"


@dataclass
class AccountConfig:
    name: str
    credentials: str
    token: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Classify Gmail inbox messages and optionally move spam")
    parser.add_argument("--credentials", default="credentials.json", help="Google OAuth client credentials JSON")
    parser.add_argument("--token", default="token.json", help="OAuth token cache file")
    parser.add_argument(
        "--accounts-config",
        default="",
        help="Optional JSON file with multiple accounts; if set, --credentials/--token are ignored",
    )
    parser.add_argument("--model", default="models/spam_model.joblib", help="Trained model path")
    parser.add_argument("--query", default=DEFAULT_QUERY, help="Gmail query to select messages")
    parser.add_argument("--max-results", type=int, default=100, help="Max messages to classify per account")
    parser.add_argument("--threshold", type=float, default=0.85, help="Spam probability threshold")
    parser.add_argument("--apply", action="store_true", help="Apply Gmail actions to predicted spam")
    parser.add_argument("--label-name", default="AI_SPAM", help="Optional custom label for predicted spam")
    return parser.parse_args()


def load_accounts(args: argparse.Namespace) -> List[AccountConfig]:
    config_path = Path(args.accounts_config) if args.accounts_config else Path(DEFAULT_ACCOUNTS_CONFIG)
    if not config_path.exists():
        return [AccountConfig(name="default", credentials=args.credentials, token=args.token)]

    data = json.loads(config_path.read_text(encoding="utf-8"))
    raw_accounts = data.get("accounts", [])
    if not raw_accounts:
        raise ValueError("accounts config is empty; expected key 'accounts' with at least one account")

    accounts: List[AccountConfig] = []
    for i, account in enumerate(raw_accounts):
        credentials = account.get("credentials")
        token = account.get("token")
        if not credentials or not token:
            raise ValueError(f"account index {i} is missing 'credentials' or 'token'")

        name = account.get("name") or f"account_{i + 1}"
        accounts.append(AccountConfig(name=name, credentials=credentials, token=token))

    return accounts


def classify_account(
    detector: SpamDetector,
    account: AccountConfig,
    query: str,
    max_results: int,
    threshold: float,
    apply: bool,
    label_name: str,
) -> tuple[int, int]:
    client = GmailClient(credentials_path=account.credentials, token_path=account.token)
    profile = client.service.users().getProfile(userId="me").execute()
    email = profile.get("emailAddress", "unknown")
    print(f"[{account.name}] Authenticated Gmail account: {email}")
    messages = client.fetch_messages(query=query, max_results=max_results)

    if not messages:
        print(f"[{account.name}] No messages found for the query.")
        return 0, 0

    probs = detector.predict_proba_spam([m.full_text for m in messages])

    custom_label_id = None
    if apply and label_name:
        custom_label_id = client.ensure_label(label_name)

    predicted_spam = 0
    for msg, prob in zip(messages, probs):
        is_spam = prob >= threshold
        if is_spam:
            predicted_spam += 1

        status = "SPAM" if is_spam else "HAM"
        print(f"[{account.name}] [{status}] p={prob:.3f} | {msg.subject[:90]}")

        if apply and is_spam:
            add_labels = ["SPAM"]
            if custom_label_id is not None:
                add_labels.append(custom_label_id)

            client.apply_labels(
                message_id=msg.message_id,
                add_label_ids=add_labels,
                remove_label_ids=["INBOX"],
            )

    print(f"[{account.name}] Classified: {len(messages)}")
    print(f"[{account.name}] Predicted spam (threshold={threshold:.2f}): {predicted_spam}")

    if apply:
        print(f"[{account.name}] Applied Gmail SPAM move for predicted spam messages.")
    else:
        print(f"[{account.name}] Dry run mode: no Gmail labels were changed.")

    return len(messages), predicted_spam


def main() -> None:
    args = parse_args()
    detector = SpamDetector.load(args.model)
    accounts = load_accounts(args)

    total_classified = 0
    total_spam = 0

    for account in accounts:
        classified, spam = classify_account(
            detector=detector,
            account=account,
            query=args.query,
            max_results=args.max_results,
            threshold=args.threshold,
            apply=args.apply,
            label_name=args.label_name,
        )
        total_classified += classified
        total_spam += spam

    if len(accounts) > 1:
        print("\n=== Multi-account summary ===")
        print(f"Accounts: {len(accounts)}")
        print(f"Total classified: {total_classified}")
        print(f"Total predicted spam: {total_spam}")


if __name__ == "__main__":
    main()
