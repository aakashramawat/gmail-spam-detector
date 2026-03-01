from __future__ import annotations

import argparse

from src.spam_detector import SpamDetector


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Predict spam/ham for a single email")
    parser.add_argument("--model", type=str, default="models/spam_model.joblib", help="Path to trained model")
    parser.add_argument("--text", type=str, required=True, help="Email text")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    detector = SpamDetector.load(args.model)

    pred = detector.predict([args.text])[0]
    prob = detector.predict_proba_spam([args.text])[0]

    label = "spam" if pred == 1 else "ham"
    print(f"Prediction: {label}")
    print(f"Spam probability: {prob:.4f}")


if __name__ == "__main__":
    main()
