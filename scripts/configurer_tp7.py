"""Compléter .env sans écraser la configuration existante ni afficher ses secrets."""
import secrets
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
path = ROOT / ".env"
existing = dotenv_values(path) if path.exists() else {}
base = dotenv_values(ROOT / ".env.example")
rag = dotenv_values(ROOT / ".env.rag.example")
client, admin = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
base["API_KEYS"] = f"{client}:client,{admin}:admin"
base["API_KEY"] = client
missing = {k:v for k,v in (base | rag).items() if k not in existing}
with path.open("a", encoding="utf-8", newline="\n") as handle:
    handle.write("\n" + "\n".join(f"{k}={v}" for k,v in missing.items()) + "\n")
print(f"Configuration complétée : {len(missing)} variables ajoutées, secrets masqués.")
