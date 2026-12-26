"""Local upload storage and per-document indexing with the TP7 student kit."""
import hashlib
import io
import json
import re
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_TEXT_CHARS = 2_000_000
SUPPORTED = {".md", ".txt", ".pdf"}


def extract_text(filename: str, data: bytes) -> str:
    if not filename or len(filename) > 180 or any(c in filename for c in ("/", "\\", "\x00")):
        raise ValueError("Nom de fichier invalide.")
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError("Formats acceptés : PDF, Markdown et texte UTF-8.")
    if not data or len(data) > MAX_FILE_BYTES:
        raise ValueError("Le fichier doit contenir entre 1 octet et 10 Mo.")
    if suffix == ".pdf":
        from pypdf import PdfReader

        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted and not reader.decrypt(""):
                raise ValueError("Le PDF est protégé par un mot de passe.")
            if len(reader.pages) > 200:
                raise ValueError("Le PDF dépasse la limite de 200 pages.")
            parts, total = [], 0
            for page in reader.pages:
                part = page.extract_text() or ""
                total += len(part)
                if total > MAX_TEXT_CHARS:
                    raise ValueError("Le document contient trop de texte.")
                parts.append(part)
            text = "\n\n".join(parts)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError("PDF illisible. Exportez une version contenant du texte.") from exc
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("Enregistrez le fichier texte en UTF-8.") from exc
    text = text.replace("\x00", "").strip()
    if not text:
        raise ValueError("Aucun texte à indexer. Les PDF scannés nécessitent une reconnaissance OCR.")
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError("Le document contient trop de texte.")
    return text


class DocumentLibrary:
    def __init__(self, directory: Path, reserved_names: set[str] | None = None) -> None:
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self.reserved = {name.casefold() for name in reserved_names or set()}
        self.lock = RLock()

    def _path(self, document_id: str) -> Path:
        if not re.fullmatch(r"[a-f0-9]{24}", document_id):
            raise ValueError("Document inconnu.")
        return self.directory / f"{document_id}.json"

    def get(self, document_id: str) -> dict[str, Any]:
        return dict(json.loads(self._path(document_id).read_text(encoding="utf-8")))

    def _save(self, document: dict[str, Any]) -> None:
        target = self._path(document["id"])
        temporary = target.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(target)

    def documents(self) -> list[dict[str, Any]]:
        with self.lock:
            return sorted((json.loads(p.read_text(encoding="utf-8"))
                           for p in self.directory.glob("*.json")), key=lambda d: d["name"].casefold())

    def add(self, filename: str, data: bytes, replace: bool = False) -> dict[str, Any]:
        text = extract_text(filename, data)
        if filename.casefold() in self.reserved:
            raise ValueError("Ce nom appartient au corpus du cours. Renommez votre document.")
        ident = hashlib.sha256(filename.casefold().encode()).hexdigest()[:24]
        digest = hashlib.sha256(data).hexdigest()
        with self.lock:
            target = self._path(ident)
            if target.exists():
                previous = self.get(ident)
                if previous["sha256"] == digest:
                    return previous
                if not replace:
                    raise ValueError("Un document porte déjà ce nom. Cochez le remplacement pour le mettre à jour.")
            document = {"id": ident, "name": filename, "bytes": len(data), "text": text,
                        "sha256": digest, "added_at": datetime.now(timezone.utc).isoformat(),
                        "indexed_sha256": None, "chunks": 0}
            binary = self.directory / f"{ident}.bin"
            temporary = binary.with_suffix(".bin.tmp")
            temporary.write_bytes(data)
            temporary.replace(binary)
            self._save(document)
            return document

    def index(self, document_id: str, store: Any,
              encoder: Callable[[list[str]], Any]) -> int:
        from kit_tp7.rag.chunking import decouper
        from kit_tp7.rag.ingest import nettoyer, tp_de

        with self.lock:
            document = self.get(document_id)
            chunks = decouper(nettoyer(document["text"]))
            if not chunks:
                raise ValueError("Le document ne contient aucun passage exploitable.")
            vectors = encoder([chunk.texte for chunk in chunks])
            embeddings = vectors.tolist() if hasattr(vectors, "tolist") else vectors
            ids = [f"upload:{document_id}:{document['sha256']}:{i}" for i in range(len(chunks))]
            old_ids = store.get(where={"document_id": document_id}, include=[])["ids"]
            store.upsert(ids=ids, embeddings=embeddings, documents=[c.texte for c in chunks],
                         metadatas=[{"source": document["name"], "section": c.section,
                                     "tp": tp_de(document["name"]), "document_id": document_id}
                                    for c in chunks])
            obsolete = sorted(set(old_ids) - set(ids))
            if obsolete:
                store.delete(ids=obsolete)
            document.update(indexed_sha256=document["sha256"], chunks=len(chunks))
            self._save(document)
            return len(chunks)

    def delete(self, document_id: str, store: Any | None = None) -> None:
        with self.lock:
            self.get(document_id)
            if store is not None:
                ids = store.get(where={"document_id": document_id}, include=[])["ids"]
                if ids:
                    store.delete(ids=ids)
            elif self.get(document_id)["indexed_sha256"]:
                raise ValueError("L'index doit être disponible pour supprimer ce document.")
            (self.directory / f"{document_id}.bin").unlink(missing_ok=True)
            self._path(document_id).unlink()

    def original(self, document_id: str) -> bytes:
        self.get(document_id)
        return (self.directory / f"{document_id}.bin").read_bytes()
