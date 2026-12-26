import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm.client import LLMClient

client = LLMClient()
print("cible :", client.config.base_url, "modèle :", client.config.model, "local :", client.config.local)
for question in (sys.argv[1:] or ["Qu'est-ce qu'une API ?", "Qu'est-ce qu'un conteneur Docker ?"]):
    print(client.chat([{"role": "system", "content": "Réponds en français, en une phrase."},
                       {"role": "user", "content": question}]))
