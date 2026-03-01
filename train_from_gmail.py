from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.gmail_client import GmailClient
from src.spam_detector import SpamDetector


TRAIN_SPAM_QUERY = "in:spam newer_than:365d"
TRAIN_HAM_QUERY = "in:inbox -category:promotions -category:social newer_than:365d"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train spam model from Gmail mailbox labels")
    parser.add_argument("--credentials", default="credentials.json", help="Google OAuth client credentials JSON")
    parser.add_argument("--token", default="token.json", help="OAuth token cache file")
    parser.add_argument("--spam-max", type=int, default=800, help="Max spam emails for training")
    parser.add_argument("--ham-max", type=int, default=800, help="Max ham emails for training")
    parser.add_argument("--model-out", default="models/spam_model.joblib", help="Path to save trained model")
    parser.add_argument("--dataset-out", default="data/gmail_training_data.csv", help="Path to save extracted dataset")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    client = GmailClient(credentials_path=args.credentials, token_path=args.token)

    print("Fetching spam examples...")
    spam_messages = client.fetch_messages(TRAIN_SPAM_QUERY, max_results=args.spam_max)

    print("Fetching ham examples...")
    ham_messages = client.fetch_messages(TRAIN_HAM_QUERY, max_results=args.ham_max)

    rows = []
    for m in ham_messages:
        rows.append({"message_id": m.message_id, "text": m.full_text, "label": 0})
    for m in spam_messages:
        rows.append({"message_id": m.message_id, "text": m.full_text, "label": 1})

    if len(rows) < 40:
        raise RuntimeError(
            f"Not enough training emails collected ({len(rows)}). "
            "Increase --spam-max/--ham-max or broaden queries."
        )

    df = pd.DataFrame(rows).drop_duplicates(subset=["message_id"]).dropna(subset=["text"])
    if df["label"].nunique() < 2:
        raise RuntimeError("Training set must contain both ham and spam samples.")

    dataset_out = Path(args.dataset_out)
    dataset_out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(dataset_out, index=False)

    detector = SpamDetector()
    result = detector.train(df["text"], df["label"], test_size=0.2)

    model_out = Path(args.model_out)
    detector.save(model_out)

    print(f"Saved extracted dataset: {dataset_out.resolve()} ({len(df)} rows)")
    print(f"Saved model: {model_out.resolve()}")
    print(f"Validation samples: {result.test_size}")
    print(f"Accuracy: {result.accuracy:.4f}")
    print("\nClassification report:\n")
    print(result.report)


if __name__ == "__main__":
    main()
