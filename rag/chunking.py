import re
from dataclasses import dataclass

MOTS_MAX = 150
CHEVAUCHEMENT = 20

@dataclass
class Chunk:
    section: str
    text: str

def chunk_document(text, mots_max=None, overlap=CHEVAUCHEMENT, nettoyer=True):
    size = MOTS_MAX if mots_max is None else mots_max
    if not 0 <= overlap < size:
        raise ValueError("Le recouvrement doit être inférieur à la fenêtre")
    if nettoyer:
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    result, section, lines, fence = [], "Introduction", [], None
    def flush():
        words = "\n".join(lines).split()
        for start in range(0, len(words), size-overlap):
            result.append(Chunk(section, " ".join(words[start:start+size])))
            if start+size >= len(words):
                break
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
        heading = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line) if fence is None and not marker else None
        if heading:
            flush()
            lines = []
            section = heading.group(1)
        else:
            lines.append(line)
    flush()
    return result
