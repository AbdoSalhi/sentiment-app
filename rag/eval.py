import argparse
import json

from rag.generate import RagPipeline
from rag.retrieve import ROOT, Retriever


def evaluate(recherche=False, path=None):
    rows = [json.loads(line) for line in (path or ROOT / "data/eval/questions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    retriever = Retriever()
    pipeline = None if recherche else RagPipeline(retriever=retriever)
    details = []
    for row in rows:
        hits = retriever.search(row["question"])
        expected = row["sources"]
        sections = row.get("sections")
        def good(c, expected=expected, sections=sections):
            return c["source"] in expected and (not sections or any(s in c["section"] for s in sections))
        item = {"question": row["question"], "attendu_hors": row["hors_corpus"],
                "score": hits[0].score if hits else 0,
                "rappel": any(good(h.to_dict()) for h in hits)}
        if pipeline:
            result = pipeline.ask(row["question"])
            answer = result["answer"]
            item.update(obtenu_hors=answer["hors_corpus"], citation_correcte=any(good(c) for c in answer["citations"]),
                        mots_cles=all(w.casefold() in answer["reponse"].casefold() for w in row["mots_cles"]),
                        result=result)
        details.append(item)
    inside = [d for d in details if not d["attendu_hors"]]
    outside = [d for d in details if d["attendu_hors"]]
    def avg(data, key):
        return sum(bool(d[key]) for d in data)/len(data) if data else None
    metrics = {"rappel@k": avg(inside, "rappel"), "score_top_min_in": min((d["score"] for d in inside), default=None),
               "score_top_max_out": max((d["score"] for d in outside), default=None)}
    if pipeline:
        metrics.update(exactitude_citations=avg(inside, "citation_correcte"), fidelite_mots_cles=avg(inside, "mots_cles"),
                       abstention_hors_corpus=avg(outside, "obtenu_hors"),
                       appels_llm=sum(d["result"]["llm_appele"] for d in details),
                       citations_rejetees=sum(d["result"]["citations_rejetees"] for d in details))
    output = {"jeu": "Adaptation locale au guide fourni ; pas le jeu officiel", "metriques": metrics, "details": details}
    target = ROOT / "docs" / ("tp7-recherche.json" if recherche else "tp7-evaluation.json")
    target.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--recherche", action="store_true")
    parser.add_argument("--questions", type=__import__("pathlib").Path)
    args = parser.parse_args()
    evaluate(args.recherche, args.questions)
