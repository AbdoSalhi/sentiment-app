from pathlib import Path
from types import SimpleNamespace

import streamlit as st
from streamlit.testing.v1 import AppTest

import rag.library as library_module

ROOT = Path(__file__).resolve().parents[1]


def test_document_upload_works_when_backend_is_offline(monkeypatch, tmp_path):
    import httpx

    st.cache_resource.clear()
    st.cache_data.clear()
    actual_library = library_module.DocumentLibrary
    monkeypatch.setattr(library_module, "DocumentLibrary",
                        lambda *args, **kwargs: actual_library(tmp_path))
    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs:
                        SimpleNamespace(raise_for_status=lambda: None,
                                        json=lambda: {"models": []}))
    upload = SimpleNamespace(name="notes.txt", getvalue=lambda: b"Document de test local")
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: [upload])
    page = AppTest.from_file(str(ROOT / "ui/rag_dashboard.py"), default_timeout=20).run()
    assert not page.exception
    assert page.title[0].value == "Bibliothèque documentaire"
    next(button for button in page.button if button.label == "Enregistrer les documents").click().run()
    assert not page.exception
    assert any("indexation en attente" in item.value for item in page.warning)
    assert actual_library(tmp_path).documents()[0]["name"] == "notes.txt"
    st.cache_resource.clear()
    st.cache_data.clear()
