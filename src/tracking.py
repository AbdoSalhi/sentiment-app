"""Une même base pour entraînement, promotion et prédiction."""
import os
from pathlib import Path

import mlflow

RACINE = Path(__file__).resolve().parents[1]

def configurer() -> str:
    uri = os.environ.get('MLFLOW_TRACKING_URI', f"sqlite:///{(RACINE / 'mlflow.db').as_posix()}")
    mlflow.set_tracking_uri(uri)
    mlflow.set_registry_uri(uri)
    return uri
