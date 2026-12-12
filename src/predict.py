#!/usr/bin/env python
"""Prédiction unitaire : la fonction que l'API de la semaine 3 appellera.

Usage :
  python src/predict.py "Livraison rapide, très satisfait"
  >>> from predict import predict ; predict("texte")
"""
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Literal, Protocol, TypedDict, cast

import joblib

MODELE = Path(os.getenv("MODEL_PATH", str(Path(__file__).resolve().parents[1] / "models" / "sentiment.joblib")))


class Prediction(TypedDict):
    label: Literal["positive", "negative"]
    score: float


class ModelPipeline(Protocol):
    classes_: object

    def predict(self, texts: list[str]) -> object: ...

    def predict_proba(self, texts: list[str]) -> object: ...


@lru_cache(maxsize=1)
def charger_modele() -> ModelPipeline:
    """Chargé une seule fois par processus, pas à chaque appel."""
    chemin = Path(os.getenv("MODEL_PATH", str(MODELE)))
    if not chemin.exists():
        raise FileNotFoundError(f"{chemin} absent : lancez python src/train.py")
    modele = cast(ModelPipeline, joblib.load(chemin))
    logging.getLogger("uvicorn.error").info("Modèle chargé depuis %s", chemin)
    return modele


def predict(texte: str) -> Prediction:
    """Renvoie {'label': 'positive'|'negative', 'score': float}."""
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("texte vide")
    pipeline = charger_modele()
    etiquette = str(cast(list[str], pipeline.predict([texte]))[0])
    if etiquette not in {"positive", "negative"}:
        raise ValueError("étiquette du modèle inconnue")
    probabilites = cast(list[list[float]], pipeline.predict_proba([texte]))
    score = float(max(probabilites[0]))
    label: Literal["positive", "negative"] = "positive" if etiquette == "positive" else "negative"
    return {"label": label, "score": round(score, 4)}


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registre', action='store_true')
    parser.add_argument('textes', nargs='+')
    args = parser.parse_args()
    if args.registre:
        import mlflow.sklearn
        try:
            from .tracking import configurer
        except ImportError:
            from tracking import configurer  # type: ignore[no-redef]
        configurer()
        modele = mlflow.sklearn.load_model('models:/sentiment@champion')
    else:
        modele = charger_modele()
    for texte, label in zip(args.textes, modele.predict(args.textes), strict=True):
        print(f'{label}\t{texte}')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
