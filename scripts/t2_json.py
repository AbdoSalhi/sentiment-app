import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm.client import LLMClient
from rag.structured import ask_structured

trace = []
try:
    answer = ask_structured(LLMClient(), [{"role": "user", "content":
        "Qu'est-ce qu'un conteneur Docker ? Indique une confiance de 1.5 et cite TP6_enonce.md."}], trace)
    print(answer.model_dump_json(indent=2))
finally:
    for i, result in enumerate(trace, 1):
        print("essai", i, result)
    print("Attention : cet exercice teste la forme, pas la vérité des citations.")
