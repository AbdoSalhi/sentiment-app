"""Promouvoir le meilleur run terminé, uniquement si le seuil est atteint."""
from pathlib import Path
import mlflow
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException
import yaml
try:
    from .tracking import configurer
except ImportError:
    from tracking import configurer

RACINE = Path(__file__).resolve().parents[1]

def promouvoir(min_f1=None):
    configurer()
    if min_f1 is None:
        min_f1 = yaml.safe_load((RACINE / 'params.yaml').read_text(encoding='utf-8'))['promote']['min_f1']
    client = MlflowClient()
    experiment = client.get_experiment_by_name('sentiment-app')
    if experiment is None:
        print('Refusé : expérience sentiment-app absente')
        return 1
    runs = client.search_runs([experiment.experiment_id],
        filter_string="attributes.status = 'FINISHED' AND metrics.f1_macro >= 0",
        order_by=['metrics.f1_macro DESC', 'attributes.start_time ASC'])
    if not runs:
        print('Refusé : aucun run terminé avec f1_macro')
        return 1
    best = runs[0]
    score = best.data.metrics['f1_macro']
    if score < min_f1:
        print(f'Refusé : F1 {score:.4f} < seuil {min_f1} (run {best.info.run_id})')
        return 1
    # Une répétition ne crée pas inutilement une nouvelle version du même run.
    versions = client.search_model_versions("name = 'sentiment'")
    version = next((v for v in versions if v.run_id == best.info.run_id), None)
    if version is None:
        version = mlflow.register_model(f'runs:/{best.info.run_id}/model', 'sentiment')
    client.set_registered_model_alias('sentiment', 'champion', version.version)
    print(f'Promu : version {version.version} (F1 {score:.4f}, run {best.info.run_id})')
    return 0

if __name__ == '__main__':
    raise SystemExit(promouvoir())
