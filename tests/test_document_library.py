import pytest

from rag.library import DocumentLibrary, extract_text


class Store:
    def __init__(self):
        self.rows = {"course": {"source": "course.md"}}

    def get(self, where, include):
        return {"ids": [ident for ident, meta in self.rows.items()
                        if meta.get("document_id") == where["document_id"]]}

    def upsert(self, ids, embeddings, documents, metadatas):
        assert len(ids) == len(embeddings) == len(documents) == len(metadatas)
        self.rows.update(zip(ids, metadatas, strict=True))

    def delete(self, ids):
        for ident in ids:
            del self.rows[ident]


def test_upload_replacement_index_and_delete(tmp_path):
    library = DocumentLibrary(tmp_path)
    store = Store()
    doc = library.add("notes.txt", b"Local course notes with enough words.")
    def encoder(texts):
        return [[1.0, 0.0] for _ in texts]
    assert library.index(doc["id"], store, encoder) == 1
    old_ids = set(store.rows) - {"course"}
    assert library.add("notes.txt", b"Local course notes with enough words.")["id"] == doc["id"]
    with pytest.raises(ValueError, match="déjà"):
        library.add("notes.txt", b"Changed content")
    library.add("notes.txt", b"Changed content", replace=True)
    library.index(doc["id"], store, encoder)
    assert not old_ids.intersection(store.rows)
    library.delete(doc["id"], store)
    assert library.documents() == []
    assert store.rows == {"course": {"source": "course.md"}}
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("name,data", [
    ("../secrets.txt", b"content"), ("..\\secrets.txt", b"content"),
    ("notes.exe", b"content"), ("notes.txt", b""),
    ("notes.txt", b"\xff"), ("notes.txt", b"  \n "),
])
def test_invalid_upload_rejected_without_writing(tmp_path, name, data):
    with pytest.raises(ValueError):
        DocumentLibrary(tmp_path).add(name, data)
    assert not list(tmp_path.iterdir())


def test_failed_embedding_preserves_index(tmp_path):
    library, store = DocumentLibrary(tmp_path), Store()
    doc = library.add("notes.md", b"# Course\nInitial text")
    library.index(doc["id"], store, lambda texts: [[1.0] for _ in texts])
    rows = dict(store.rows)
    library.add("notes.md", b"# Course\nUpdated text", replace=True)

    def fail(texts):
        raise RuntimeError("Embedding unavailable")

    with pytest.raises(RuntimeError):
        library.index(doc["id"], store, fail)
    assert store.rows == rows
    assert library.get(doc["id"])["indexed_sha256"] is None


def test_course_names_and_document_paths_are_protected(tmp_path):
    library = DocumentLibrary(tmp_path, {"TP7.md"})
    with pytest.raises(ValueError):
        library.add("tp7.md", b"Replace course")
    with pytest.raises(ValueError):
        library.get("../../escape")
    assert extract_text("notes.md", b"\xef\xbb\xbf# Bonjour") == "# Bonjour"


def test_pdf_text_and_scanned_pdf(tmp_path):
    import io

    pypdf = pytest.importorskip("pypdf")
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = pypdf.PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    scanned = io.BytesIO()
    writer.write(scanned)
    with pytest.raises(ValueError, match="OCR"):
        extract_text("scan.pdf", scanned.getvalue())
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})})
    contents = DecodedStreamObject()
    contents.set_data(b"BT /F1 12 Tf 50 700 Td (Document de verification.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(contents)
    output = io.BytesIO()
    writer.write(output)
    assert "Document de verification" in extract_text("document.pdf", output.getvalue())
