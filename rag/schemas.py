from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    source: str = Field(min_length=1)
    section: str = Field(min_length=1)
    extrait: str = Field(min_length=1)

class RagAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    reponse: str = Field(min_length=1)
    citations: list[Citation]
    confiance: float = Field(ge=0, le=1)
    hors_corpus: bool

    @model_validator(mode="after")
    def coherence(self) -> Self:
        if self.hors_corpus and self.citations:
            raise ValueError("Une abstention ne cite rien")
        if not self.hors_corpus and not self.citations:
            raise ValueError("Une réponse fondée doit citer")
        return self

class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    k: int = Field(default=4, ge=1, le=10)
    tp: str | None = Field(default=None, pattern=r"^(TP[0-9]+|AUTRE)$")

    @model_validator(mode="after")
    def non_vide(self) -> Self:
        if len(self.question.strip()) < 3:
            raise ValueError("Question trop courte")
        return self
