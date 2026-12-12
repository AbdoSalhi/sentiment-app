"""Create a local demo model for TP6, without MLflow or changing TP5 metrics."""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = pd.read_csv(ROOT / "data/demo_reviews.csv")
    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
    ])
    model.fit(data["review"], data["label"])
    destination = ROOT / "models/sentiment.joblib"
    if destination.exists():
        raise FileExistsError(f"Refusing to replace {destination}")
    joblib.dump(model, destination)
    print("Demo model saved (not a production or evaluation model).")


if __name__ == "__main__":
    main()
