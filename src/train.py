"""Entraînement TP5 : paramètres YAML, données préparées, suivi MLflow."""
import argparse
import json
import os
from datetime import date
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
import yaml
from mlflow.models import infer_signature
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.pipeline import Pipeline

try:
    from .tracking import configurer
    from .train_tp2 import charger as charger
except ImportError:
    from tracking import configurer
    from train_tp2 import charger as charger

RACINE = Path(__file__).resolve().parents[1]
MODELE = RACINE / 'models/sentiment.joblib'
METRIQUES = RACINE / 'models/metrics.json'
GRAINE = 42

def construire_pipeline(ngram_max=2, min_df=2, random_state=42):
    if not isinstance(ngram_max, int) or isinstance(ngram_max, bool) or ngram_max < 1:
        raise ValueError('ngram_max doit être un entier supérieur ou égal à 1')
    if not isinstance(min_df, int) or isinstance(min_df, bool) or min_df < 1:
        raise ValueError('min_df doit être un entier supérieur ou égal à 1')
    return Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, ngram_max), min_df=min_df, sublinear_tf=True)),
        ('clf', LogisticRegression(max_iter=1000, class_weight='balanced', random_state=random_state)),
    ])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ngram-max', type=int)
    parser.add_argument('--min-df', type=int)
    parser.add_argument('--allocine', action='store_true')
    args = parser.parse_args()
    if args.allocine:
        try:
            from .train_tp2 import main as legacy_main
        except ImportError:
            from train_tp2 import main as legacy_main
        return legacy_main()
    params = yaml.safe_load((RACINE / 'params.yaml').read_text(encoding='utf-8'))['train']
    if args.ngram_max is not None:
        params['ngram_max'] = args.ngram_max
    if args.min_df is not None:
        params['min_df'] = args.min_df
    pipeline = construire_pipeline(**params)
    train_path = RACINE / 'data/prepared/train.parquet'
    if not train_path.exists():
        try:
            from .prepare import preparer
        except ImportError:
            from prepare import preparer
        preparer()
    train = pd.read_parquet(train_path)
    test = pd.read_parquet(RACINE / 'data/prepared/test.parquet')
    configurer()
    mlflow.set_experiment('sentiment-app')
    run_name = os.environ.get('DVC_EXP_NAME', f"train-ngram-{params['ngram_max']}")
    with mlflow.start_run(run_name=run_name) as run:
        pipeline.fit(train['review'], train['label'])
        predictions = pipeline.predict(test['review'])
        report = classification_report(test['label'], predictions, output_dict=True, zero_division=0)
        metrics = {'f1_macro': round(report['macro avg']['f1-score'], 4),
                   'accuracy': round(report['accuracy'], 4),
                   'recall_negative': round(report['negative']['recall'], 4),
                   'n_train': len(train), 'n_test': len(test)}
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.set_tags({'source': 'dvc-exp' if os.environ.get('DVC_EXP_NAME') else 'python',
                         'dataset': 'demo_reviews', 'n_classes': len(pipeline.classes_)})
        signature = infer_signature(np.asarray(train['review'].tolist()), pipeline.predict(train['review']))
        mlflow.sklearn.log_model(pipeline, 'model', signature=signature,
                                input_example=np.asarray(train['review'].head(2).tolist()))
        MODELE.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipeline, MODELE)
        METRIQUES.write_text(json.dumps({**metrics, 'source': 'demo',
            'date': date.today().isoformat(), 'run_id': run.info.run_id}, indent=2) + '\n', encoding='utf-8')
        print(f"F1 macro (test) : {metrics['f1_macro']:.4f} | run MLflow : {run.info.run_id}")
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
