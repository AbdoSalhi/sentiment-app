"""TP6 acceptance checks. Run with the project's virtual environment."""
import argparse
import os
from pathlib import Path
import subprocess

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def compose(*args):
    return subprocess.check_output(
        ["docker", "compose", *args], cwd=ROOT, text=True, encoding="utf-8"
    ).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    passed = 0

    def check(condition, message):
        nonlocal passed
        if not condition:
            raise RuntimeError(message)
        passed += 1
        print(f"OK {passed}: {message}")

    try:
        compose("up", "-d", "--wait", "--wait-timeout", "180",
                *([] if args.no_build else ["--build"]))
        check(True, "Compose services ready")
        url = f"http://localhost:{os.getenv('API_PORT', '8000')}"
        with httpx.Client(base_url=url, timeout=10,
                          headers={"X-API-Key": os.environ["API_KEY"]}) as client:
            response = client.get("/health")
            check(response.status_code == 200, "API health")
            check(bool(response.json().get("model")), "Model loaded")
            for text in ("Livraison rapide, produit conforme, très satisfait",
                         "Produit cassé et service injoignable, à fuir"):
                response = client.post("/v1/predict", json={"text": text})
                check(response.status_code == 200 and response.json()["label"] in
                      {"POSITIVE", "NEGATIVE", "INDETERMINE"}, "Prediction")
            check(client.post("/v1/predict", json={"text": ""}).status_code == 422,
                  "Empty text rejected")
        response = httpx.get(
            f"http://localhost:{os.getenv('UI_PORT', '8501')}/_stcore/health", timeout=10)
        check(response.status_code == 200, "Streamlit health")
        check(compose("exec", "-T", "api", "id", "-u") != "0", "Non-root API")
        check(compose("exec", "-T", "api", "python", "-c",
                      "from pathlib import Path; print(Path('/app/.env').exists())") == "False",
              "No .env in image")
        print(f"Result: {passed}/9 checks passed")
    finally:
        if not args.keep:
            compose("down")


if __name__ == "__main__":
    main()
