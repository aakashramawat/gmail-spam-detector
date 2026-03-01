from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


@dataclass
class TrainResult:
    report: str
    accuracy: float
    test_size: int


class SpamDetector:
    def __init__(self) -> None:
        self.pipeline = Pipeline(
            steps=[
                (
                    "tfidf",
                    TfidfVectorizer(
                        lowercase=True,
                        stop_words="english",
                        ngram_range=(1, 2),
                        max_features=30000,
                    ),
                ),
                ("clf", LogisticRegression(max_iter=200, class_weight="balanced")),
            ]
        )

    def train(self, texts: Iterable[str], labels: Iterable[int], test_size: float = 0.2) -> TrainResult:
        x = pd.Series(list(texts)).fillna("").astype(str)
        y = pd.Series(list(labels)).astype(int)

        x_train, x_test, y_train, y_test = train_test_split(
            x,
            y,
            test_size=test_size,
            random_state=42,
            stratify=y,
        )

        self.pipeline.fit(x_train, y_train)
        preds = self.pipeline.predict(x_test)

        report = classification_report(y_test, preds, target_names=["ham", "spam"], digits=4)
        accuracy = float((preds == y_test).mean())

        return TrainResult(report=report, accuracy=accuracy, test_size=len(y_test))

    def predict(self, texts: Iterable[str]) -> List[int]:
        clean = [str(t) if t is not None else "" for t in texts]
        return self.pipeline.predict(clean).tolist()

    def predict_proba_spam(self, texts: Iterable[str]) -> List[float]:
        clean = [str(t) if t is not None else "" for t in texts]
        probs = self.pipeline.predict_proba(clean)
        return probs[:, 1].tolist()

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.pipeline, path)

    @classmethod
    def load(cls, path: str | Path) -> "SpamDetector":
        obj = cls()
        obj.pipeline = joblib.load(path)
        return obj
