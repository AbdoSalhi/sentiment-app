"""TP6 checks adapted to the existing TP3/TP4 API; not the teacher's kit."""
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("entry", [".env", ".venv", ".git", "models/", "data/"])
def test_dockerignore(entry):
    assert entry in (ROOT / ".dockerignore").read_text().splitlines()


def test_runtime_configuration():
    config = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
    api, ui, tracking = (config["services"][name] for name in ("api", "ui", "mlflow"))
    assert api["volumes"][0]["read_only"] is True
    assert ui["depends_on"]["api"]["condition"] == "service_healthy"
    assert ui["environment"]["API_URL"] == "http://api:8000"
    assert "API_KEY" in ui["environment"]
    assert tracking["profiles"] == ["tracking"]
    assert "mlflow-data:/mlflow" in tracking["volumes"]


def test_multistage_nonroot():
    dockerfile = (ROOT / "Dockerfile").read_text()
    assert dockerfile.count("FROM python:") == 2
    assert "COPY --from=builder" in dockerfile
    assert "USER appuser" in dockerfile
    assert "HEALTHCHECK" in dockerfile
    assert dockerfile.index("COPY requirements-api.txt") < dockerfile.index("COPY api")


def test_missing_configured_model_fails(tmp_path):
    import os
    environment = dict(os.environ, MODEL_PATH=str(tmp_path / "absent.joblib"))
    result = subprocess.run(
        [sys.executable, "-c", "from src.predict import charger_modele; charger_modele()"],
        cwd=ROOT, env=environment, capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "absent.joblib" in result.stderr
    assert "FileNotFoundError" in result.stderr
