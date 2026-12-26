"""Publier les changements TP7 sur les deux dépôts, sans écraser leur historique."""
import argparse
import difflib
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
REPOS = ["https://github.com/AbdoSalhi/sentiment-app.git", "https://github.com/BdTaha/sentiment-app.git"]
EXISTING = [".gitignore", "Dockerfile", "docker-compose.yml", "etapes/Dockerfile.v2", "api/main.py", "tests/conftest.py", "docs/RAPPORT_TP6.md"]
NEW = ["api/rag_router.py", "api/rag_main.py", "requirements-rag.txt", ".env.rag.example", "verif_tp7.py", "outils_tp7.ps1", "tests/test_rag.py", "scripts/t1_appel.py", "scripts/t2_json.py", "scripts/t3_similarites.py", "scripts/t5_recherche.py", "scripts/preparer_tp7.ps1", "scripts/configurer_tp7.py", "scripts/publier_tp7.py", "docs/DEMARRAGE_TP7.md", "docs/VERIFICATION_TP6.md", "docs/RAPPORT_TP7.md"]

def run(args, cwd, capture=False):
    return subprocess.run(args, cwd=cwd, check=True, text=True, encoding="utf-8", capture_output=capture)

def files():
    selected = set(EXISTING + NEW)
    for folder in ["llm", "rag", "data/corpus", "data/eval", "pieges"]:
        selected.update(p.relative_to(ROOT).as_posix() for p in (ROOT/folder).rglob("*") if p.is_file() and p.suffix in {".py", ".md", ".jsonl"})
    return sorted(selected)

def baseline(archive, name):
    roots = [entry[:-len('api/main.py')] for entry in archive.namelist() if entry.endswith('api/main.py')]
    if len(roots) != 1:
        raise RuntimeError("Racine de l'archive ambiguë")
    candidates = [entry for entry in archive.namelist() if entry == roots[0] + name]
    if len(candidates) > 1:
        raise RuntimeError(f"Référence ambiguë dans l'archive : {name}")
    return archive.read(candidates[0]).decode("utf-8-sig").replace("\r\n", "\n") if candidates else None

def patch_for(archive, destination):
    patch, changed = [], []
    for name in files():
        after = (ROOT/name).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
        before = baseline(archive, name)
        target = destination/name
        if target.is_file() and target.read_text(encoding="utf-8-sig").replace("\r\n", "\n") == after:
            continue
        if before == after:
            continue
        # Empty new Python package markers need an explicit Git patch.
        if before is None and after == "":
            if target.exists():
                raise RuntimeError(f"Fichier existant incompatible : {name}")
            patch.append(f"diff --git a/{name} b/{name}\nnew file mode 100644\nindex 0000000..e69de29\n")
        else:
            patch.append(f"diff --git a/{name} b/{name}\n")
            if before is None:
                patch.append("new file mode 100644\n")
            patch.extend(difflib.unified_diff((before or "").splitlines(keepends=True), after.splitlines(keepends=True),
                        fromfile=f"a/{name}" if before is not None else "/dev/null", tofile=f"b/{name}"))
        changed.append(name)
    return ''.join(patch), changed

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT.parent.parent/"sentiment-app-main (3).zip")
    args = parser.parse_args()
    if not args.archive.is_file():
        raise SystemExit("Archive d'origine introuvable : indiquer --archive chemin-vers-archive.zip")
    work = Path(tempfile.mkdtemp(prefix="sentiment-publication-"))
    print("Copies de publication conservées dans :", work, flush=True)
    prepared = []
    with ZipFile(args.archive) as archive:
        for index, url in enumerate(REPOS):
            destination = work/f"repo-{index+1}"
            run(["git", "clone", url, str(destination)], ROOT)
            patch, changed = patch_for(archive, destination)
            if not changed:
                print(url, ": changements déjà présents", flush=True)
                continue
            patch_file = work/f"repo-{index+1}.patch"
            patch_file.write_text(patch, encoding="utf-8", newline="\n")
            run(["git", "apply", "--check", str(patch_file)], destination)
            prepared.append((url, destination, patch_file, changed))
    # All repositories are checked before any publication.
    for _url, destination, patch_file, changed in prepared:
        run(["git", "apply", str(patch_file)], destination)
        run(["git", "add", "--", *changed], destination)
        staged = run(["git", "diff", "--cached", "--name-only"], destination, capture=True).stdout.splitlines()
        if set(staged) - set(changed):
            raise RuntimeError("Fichiers inattendus dans le commit")
        run(["git", "diff", "--cached", "--stat"], destination)
        run(["git", "commit", "-m", "TP7 : assistant RAG local et verification TP6"], destination)
    for url, destination, _, _ in prepared:
        run(["git", "push", "origin", "HEAD"], destination)
        head = run(["git", "rev-parse", "HEAD"], destination, capture=True).stdout.strip()
        print(f"PUBLIE : {url} — {head}", flush=True)

if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, RuntimeError) as exc:
        raise SystemExit(f"Publication arrêtée : {exc}. Aucun push forcé ; consulter les lignes PUBLIE pour les éventuels succès partiels.") from exc
