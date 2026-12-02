"""
run_pilot.py -- PATCH pilot: LacunAI applied to toluenediamine (TDA)
=======================================================================
Run from the ROOT of the LacunAI repository:

    python -m pilot.run_pilot count tda            # sizes the query, downloads nothing
    python -m pilot.run_pilot by-term tda          # per-term counts (look for noise)
    python -m pilot.run_pilot count arom_catabolism
    python -m pilot.run_pilot build tda            # fetch abstracts from PubMed (minutes)
    python -m pilot.run_pilot build arom_catabolism  # reference corpus (longer)
    python -m pilot.run_pilot index tda            # vector index for the RAG (minutes)
    python -m pilot.run_pilot questions            # fixed questions -> results/
    python -m pilot.run_pilot gaps                 # MeSH + enzyme gaps -> results/
    python -m pilot.run_pilot export               # PMID list + summary -> results/

Needs the same .env as the main app (NCBI_EMAIL, NCBI_API_KEY, GROQ_API_KEY).
The corpus files stay in ./corpora/ (gitignored). Only results/ is meant to be
committed: PMIDs, tables and answers, never the abstract texts.
"""

import argparse
import json
import os
import sys
from datetime import date

from dotenv import load_dotenv

load_dotenv()

from pilot import pilot_corpora  # noqa: F401  (registers 'tda' and 'arom_catabolism')

EMBED_CONFIG = "minilm_tuned"
TOP_K = 10
RESULTS = "./pilot/results"

PILOT_PROMPT_TEXT = (
    "You are a strict research assistant specialised in the microbial "
    "degradation of aromatic amines and other xenobiotic compounds. "
    "Your audience is professional scientists. Use precise terminology. "
    "Answer ONLY from the provided scientific context. "
    "For every organism, enzyme, gene or finding you mention, give the PMID of "
    "the source it comes from, copied exactly from that source's own tag. "
    "Never combine a finding with the PMID of a different source. "
    "If the context only partly answers the question, say what is found and "
    "state clearly what is not reported. Do not use outside knowledge. "
    "If the context is unrelated to the question, say so."
)


def _load_articles(corpus: str) -> list:
    from lacunai.corpus_registry import get_corpus_config
    path = get_corpus_config(corpus)["raw_json_path"]
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def cmd_count(args):
    """Print the PubMed query of a corpus and how many articles it returns, per year. Downloads nothing."""
    from lacunai.corpus_registry import get_corpus_config
    from lacunai.corpus_builder import count_articles
    cfg = get_corpus_config(args.corpus)
    print(f"Query:\n{cfg['pubmed_query']}\n")
    count_articles(cfg["pubmed_query"], cfg["start_year"], cfg["end_year"],
                   end_date=cfg.get("end_date"))


def cmd_by_term(args):
    """Print the number of PubMed hits of each search term separately, to spot noisy terms."""
    from lacunai.corpus_registry import get_corpus_config
    from lacunai.corpus_builder import count_by_term
    cfg = get_corpus_config(args.corpus)
    counts = count_by_term(cfg["terms"], cfg["start_year"], cfg["end_year"],
                           end_date=cfg.get("end_date"))
    for term, n in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"{n:>7}  {term}")


def cmd_build(args):
    from lacunai.corpus_registry import get_corpus_config
    from lacunai import corpus_builder as cb
    cfg = get_corpus_config(args.corpus)
    pmids = cb.fetch_pmids(cfg["pubmed_query"], cfg["start_year"], cfg["end_year"],
                           checkpoint_path=cfg["pmids_checkpoint_path"],
                           end_date=cfg.get("end_date"))
    cb.fetch_metadata(pmids, raw_jsonl_path=cfg["raw_jsonl_path"])
    articles = cb.load_articles_from_jsonl(cfg["raw_jsonl_path"])
    os.makedirs(os.path.dirname(cfg["raw_json_path"]), exist_ok=True)
    with open(cfg["raw_json_path"], "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)
    cb.build_jsonl(articles, cfg["jsonl_path"])
    print(f"\n{len(articles)} articles in corpus '{args.corpus}'.")


def cmd_index(args):
    from lacunai.index_manager import build_index
    build_index(args.corpus, EMBED_CONFIG)


def cmd_questions(args):
    """Ask the fixed questions in pilot/questions.json to the TDA RAG (retrieve top-k chunks, answer with the LLM). Saves answers and the PMIDs retrieved."""
    from llama_index.core.base.llms.types import ChatMessage, MessageRole
    from llama_index.llms.groq import Groq
    from lacunai.index_manager import load_index
    from lacunai.chat_modes import build_chat_engine

    with open("./pilot/questions.json", "r", encoding="utf-8") as f:
        questions = json.load(f)["questions"]

    model = os.getenv("MODEL_NAME", "openai/gpt-oss-120b")
    effort = os.getenv("REASONING_EFFORT", "low")
    llm = Groq(model=model, api_key=os.getenv("GROQ_API_KEY"), reasoning_effort=effort)
    prompt = [ChatMessage(role=MessageRole.SYSTEM, content=PILOT_PROMPT_TEXT)]
    top_k = args.top_k
    retriever = load_index("tda", EMBED_CONFIG).as_retriever(similarity_top_k=top_k)

    os.makedirs(RESULTS, exist_ok=True)
    out = {"date": date.today().isoformat(), "model": model, "reasoning_effort": effort,
           "embed_config": EMBED_CONFIG, "top_k": top_k, "answers": []}
    md = [f"# TDA pilot: RAG answers ({out['date']})", "",
          f"Model: `{model}` (reasoning effort `{effort}`), embeddings `{EMBED_CONFIG}`, top-{top_k} chunks.", ""]

    for q in questions:
        print(f"{q['id']}: {q['text']}")
        engine = build_chat_engine(llm, retriever, prompt)   # fresh memory per question
        resp = engine.chat(q["text"])
        sources, seen = [], set()
        for n in resp.source_nodes:
            m = n.node.metadata
            pmid = str(m.get("pmid", ""))
            if pmid and pmid not in seen:
                seen.add(pmid)
                sources.append({"pmid": pmid, "journal": m.get("journal", ""),
                                "year": m.get("year", "")})
        out["answers"].append({"id": q["id"], "question": q["text"],
                               "answer": str(resp), "sources": sources})
        md += [f"## {q['id']}. {q['text']}", "", str(resp), "",
               "Sources retrieved: " + ", ".join(s["pmid"] for s in sources), ""]

    with open(f"{RESULTS}/tda_rag_answers{args.tag}.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    with open(f"{RESULTS}/tda_rag_answers{args.tag}.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"\nSaved to {RESULTS}/tda_rag_answers.(json|md)")


def cmd_gaps(args):
    """Compare MeSH and enzyme-name frequencies of the TDA articles against the reference corpus (gap_ratio). --microbial restricts TDA to articles with a microbial context."""
    from pilot import gaps
    sub = _load_articles("tda")
    ref = _load_articles("arom_catabolism")
    tag = ""
    if args.microbial:
        import re
        rx = re.compile(MICROBIAL_RX, re.I)
        sub = [a for a in sub if rx.search((a.get("title") or "") + " " + (a.get("abstract") or ""))]
        tag = "_microbial"
        print(f"Microbial subset of TDA: {len(sub)} articles")
        os.makedirs(RESULTS, exist_ok=True)
        with open(f"{RESULTS}/tda_microbial_pmids.txt", "w") as f:
            f.write("\n".join(str(a["pmid"]) for a in sub))
    os.makedirs(RESULTS, exist_ok=True)

    mesh, mi = gaps.mesh_gaps(sub, ref, min_ref_freq=args.min_ref_freq_mesh)
    enz, ei = gaps.enzyme_gaps(sub, ref, min_ref_freq=args.min_ref_freq_enzyme)
    mesh.to_csv(f"{RESULTS}/tda_gaps_mesh{tag}.csv", index=False)
    enz.to_csv(f"{RESULTS}/tda_gaps_enzymes{tag}.csv", index=False)

    print("MeSH:", mi)
    print(mesh.head(25).to_string(index=False))
    print("\nEnzyme terms:", ei)
    print(enz.head(25).to_string(index=False))
    with open(f"{RESULTS}/tda_gaps_info{tag}.json", "w") as f:
        json.dump({"mesh": mi, "enzymes": ei,
                   "min_ref_freq_mesh": args.min_ref_freq_mesh,
                   "min_ref_freq_enzyme": args.min_ref_freq_enzyme}, f, indent=2)


def cmd_export(args):
    """Write the PMID lists and a summary of both corpora (no abstract text is saved)."""
    os.makedirs(RESULTS, exist_ok=True)
    summary = {"date": date.today().isoformat()}
    for name in ("tda", "arom_catabolism"):
        arts = _load_articles(name)
        with open(f"{RESULTS}/{name}_pmids.txt", "w") as f:
            f.write("\n".join(str(a["pmid"]) for a in arts))
        years = [int(a["year"]) for a in arts if str(a.get("year", "")).isdigit()]
        summary[name] = {
            "articles": len(arts),
            "with_abstract": sum(1 for a in arts if (a.get("abstract") or "").strip()),
            "with_mesh": sum(1 for a in arts if a.get("mesh_terms")),
            "first_year": min(years) if years else None,
            "last_year": max(years) if years else None,
        }
    with open(f"{RESULTS}/summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


MICROBIAL_RX = r"bacteri|pseudomonas|biodegrad|bioremediat|microb|fung|rhodococcus|sludge"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"


def _epmc_pmcids(pmids):
    """Map PMIDs to (pmcid, is_open_access) with Europe PMC, in batches."""
    import requests, time
    out = {}
    for i in range(0, len(pmids), 40):
        batch = pmids[i:i + 40]
        q = "(" + " OR ".join(f"EXT_ID:{p}" for p in batch) + ") AND SRC:MED"
        r = requests.get(f"{EPMC}/search", params={"query": q, "format": "json",
                         "resultType": "lite", "pageSize": 100}, timeout=60)
        r.raise_for_status()
        for rec in r.json().get("resultList", {}).get("result", []):
            out[str(rec.get("pmid") or rec.get("id"))] = (rec.get("pmcid", ""),
                                                          rec.get("isOpenAccess", "N") == "Y")
        time.sleep(0.4)
    return out


def _xml_to_text(xml_bytes):
    """Plain text of title, abstract and body of a JATS article (no references)."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_bytes)
    parts = []
    for tag in ("article-title",):
        for el in root.iter(tag):
            parts.append("".join(el.itertext()).strip())
            break
    for path in (".//abstract", ".//body"):
        for el in root.findall(path):
            for sec in el.iter():
                if sec.tag in ("title", "p"):
                    t = " ".join("".join(sec.itertext()).split())
                    if t:
                        parts.append(t)
    return "\n".join(parts)


def cmd_fulltext(args):
    """Download open-access full text (Europe PMC) of the microbial-context TDA articles.
    Text goes to ./corpora/tda_fulltext/ (not committed); only a status table is saved to results."""
    import re, time, csv, requests
    rx = re.compile(MICROBIAL_RX, re.I)
    arts = [a for a in _load_articles("tda")
            if rx.search((a.get("title") or "") + " " + (a.get("abstract") or ""))]
    pmids = [str(a["pmid"]) for a in arts]
    print(f"Microbial-context TDA articles: {len(pmids)}")
    mapping = _epmc_pmcids(pmids)
    outdir = "./corpora/tda_fulltext"
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(RESULTS, exist_ok=True)
    rows = []
    for p in pmids:
        pmcid, oa = mapping.get(p, ("", False))
        status, n = "no_pmcid", 0
        if pmcid and oa:
            path = f"{outdir}/{p}.txt"
            if os.path.exists(path):
                status, n = "cached", len(open(path, encoding="utf-8").read())
            else:
                try:
                    r = requests.get(f"{EPMC}/{pmcid}/fullTextXML", timeout=90)
                    if r.status_code == 200:
                        text = _xml_to_text(r.content)
                        open(path, "w", encoding="utf-8").write(text)
                        status, n = "downloaded", len(text)
                    else:
                        status = f"http_{r.status_code}"
                except Exception as e:
                    status = f"error_{type(e).__name__}"
                time.sleep(0.5)
        elif pmcid:
            status = "not_open_access"
        rows.append((p, pmcid, oa, status, n))
        print(p, pmcid or "-", status, n)
    with open(f"{RESULTS}/tda_fulltext_status.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pmid", "pmcid", "open_access", "status", "n_chars"])
        w.writerows(rows)
    ok = sum(1 for r in rows if r[3] in ("downloaded", "cached"))
    print(f"\nFull text available for {ok} of {len(pmids)} articles.")


def main():
    p = argparse.ArgumentParser(description="PATCH pilot: LacunAI on TDA")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("count", cmd_count), ("by-term", cmd_by_term),
                     ("build", cmd_build), ("index", cmd_index)):
        sp = sub.add_parser(name)
        sp.add_argument("corpus", choices=["tda", "arom_catabolism"])
        sp.set_defaults(fn=fn)
    sp = sub.add_parser("questions")
    sp.add_argument("--top-k", type=int, default=TOP_K)
    sp.add_argument("--tag", default="")
    sp.set_defaults(fn=cmd_questions)
    sp = sub.add_parser("gaps")
    sp.add_argument("--microbial", action="store_true")
    sp.add_argument("--min-ref-freq-mesh", type=float, default=0.02)
    sp.add_argument("--min-ref-freq-enzyme", type=float, default=0.01)
    sp.set_defaults(fn=cmd_gaps)
    sp = sub.add_parser("export"); sp.set_defaults(fn=cmd_export)
    sp = sub.add_parser("fulltext"); sp.set_defaults(fn=cmd_fulltext)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
