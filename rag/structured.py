import json
from typing import Any

from pydantic import ValidationError

from llm.client import LLMClient
from rag.schemas import RagAnswer


def ask_structured(client: LLMClient, messages: list[dict[str, str]], trace: list[dict[str, Any]] | None = None) -> RagAnswer:
    messages = list(messages) + [{"role": "system", "content":
        "Réponds uniquement en JSON conforme à ce schéma : " + json.dumps(RagAnswer.model_json_schema(), ensure_ascii=False)}]
    for attempt in range(2):
        result = client.chat(messages, json_mode=True)
        raw = result["text"]
        if trace is not None:
            trace.append(result)
        try:
            return RagAnswer.model_validate_json(raw)
        except ValidationError as exc:
            if attempt == 1:
                raise
            messages += [{"role": "assistant", "content": raw},
                         {"role": "user", "content": "Corrige uniquement ces erreurs : " + str(exc)}]

    raise RuntimeError("Structured generation exhausted its attempts")
