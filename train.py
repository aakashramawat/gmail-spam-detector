from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.spam_detector import SpamDetector


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train spam detector model")
    parser.add_argument("--data", type=str, required=True, help="Path to CSV with text + label columns")
    parser.add_argument("--text-col", type=str, default="text", help="Text column name")
    parser.add_argument("--label-col", type=str, default="label", help="Label column name (0=ham, 1=spam)")
    parser.add_argument("--out", type=str, default="models/spam_model.joblib", help="Output model path")
    parser.add_argument("--test-size", type=float, default=0.2, help="Validation split ratio")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    df = pd.read_csv(args.data)
    if args.text_col not in df.columns or args.label_col not in df.columns:
        raise ValueError(
            f"Missing expected columns. Found: {list(df.columns)}. "
            f"Expected text='{args.text_col}', label='{args.label_col}'"
        )

    detector = SpamDetector()
    result = detector.train(
        texts=df[args.text_col],
        labels=df[args.label_col],
        test_size=args.test_size,
    )

    out = Path(args.out)
    detector.save(out)

    print(f"Model saved to: {out.resolve()}")
    print(f"Validation samples: {result.test_size}")
    print(f"Accuracy: {result.accuracy:.4f}")
    print("\nClassification report:\n")
    print(result.report)


if __name__ == "__main__":
    main()
