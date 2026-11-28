"""Régressions TP5 : paramètres, séparation, suivi et garde de promotion."""
import json
import sys
from pathlib import Path
import joblib
import mlflow
import pandas as pd
import pytest
import yaml
from mlflow import MlflowClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from train import construire_pipeline
import promote

@pytest.mark.parametrize('value', [0, -1, -10, 1.5, True])
def test_refuse_ngram_invalide(value):
    with pytest.raises(ValueError, match='ngram_max'):
        construire_pipeline(value, 2, 42)

def test_pipeline_reference():
    pipeline = construire_pipeline(2, 2, 42)
    assert pipeline['tfidf'].ngram_range == (1, 2)
    assert pipeline['tfidf'].min_df == 2

def test_decoupage():
    train = pd.read_parquet(ROOT / 'data/prepared/train.parquet')
    test = pd.read_parquet(ROOT / 'data/prepared/test.parquet')
    original = pd.read_csv(ROOT / 'data/demo_reviews.csv')
    assert (len(train), len(test), len(original)) == (217, 73, 290)
    # Le générateur contient des doublons : vérifier le multiensemble, pas l'unicité des textes.
    from collections import Counter
    assert Counter(map(tuple, pd.concat([train, test]).values)) == Counter(map(tuple, original.values))
    assert set(train.label) == set(test.label) == {'positive', 'negative'}

def test_modele_et_metriques():
    test = pd.read_parquet(ROOT / 'data/prepared/test.parquet')
    pipeline = joblib.load(ROOT / 'models/sentiment.joblib')
    from sklearn.metrics import f1_score
    actual = round(f1_score(test.label, pipeline.predict(test.review), average='macro'), 4)
    assert actual == json.loads((ROOT / 'models/metrics.json').read_text())['f1_macro']

def test_refus_ne_modifie_pas_registre(tmp_path, monkeypatch):
    uri = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    monkeypatch.setenv('MLFLOW_TRACKING_URI', uri)
    mlflow.set_tracking_uri(uri)
    mlflow.set_registry_uri(uri)
    mlflow.set_experiment('sentiment-app')
    with mlflow.start_run():
        mlflow.log_metric('f1_macro', 0.79)
    client = MlflowClient()
    before = client.search_registered_models()
    assert promote.promouvoir(0.80) == 1
    assert client.search_registered_models() == before

def test_config_pipeline():
    stages = yaml.safe_load((ROOT / 'dvc.yaml').read_text())['stages']
    assert 'train.min_df' in stages['train']['params']
    assert 'train.min_df' not in stages['prepare']['params']
    assert stages['train']['metrics'][0]['models/metrics.json']['cache'] is False
