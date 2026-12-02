"""
PATCH pilot, phase 2: abstracts + open-access full texts in one index.

Builds ./corpora/vector_index_tda_ft_minilm_tuned from
  - the TDA abstracts (same noise filter as the abstract-only index), except the
    articles for which a full text is available, and
  - the full texts in ./corpora/tda_fulltext/*.txt (made by `run_pilot fulltext`).
Then the same fixed questions can be asked against this mixed index.

Usage (from the repository root):
    python -m pilot.ft_index build
    python -m pilot.ft_index questions --top-k 10 --tag _ft

Full texts stay in ./corpora (not committed, not redistributed).
"""
import argparse
import glob
import json
import os

EMBED_CONFIG = "minilm_tuned"
FT_DIR = "./corpora/tda_fulltext"
FT_CORPUS = "tda_ft"          # only used to name the index folder


def build(args):
    import faiss
    from llama_index.core import Document, Settings, StorageContext, VectorStoreIndex
    from llama_index.core.node_parser import SentenceSplitter
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding
    from llama_index.vector_stores.faiss import FaissVectorStore
    from lacunai.corpus_registry import get_corpus_config
    from lacunai.gap_finder import get_noise_pmids
    from lacunai.index_manager import _load_documents, _persist_dir, get_embed_config
    from pilot import pilot_corpora  # noqa: F401  (registers the pilot corpora)

    cfg = get_corpus_config("tda")
    emb = get_embed_config(EMBED_CONFIG)
    persist_dir = _persist_dir(FT_CORPUS, EMBED_CONFIG)
    if os.path.exists(persist_dir):
        print(f"{persist_dir} already exists: delete it to rebuild.")
        return

    ft_files = sorted(glob.glob(f"{FT_DIR}/*.txt"))
    ft_pmids = {os.path.splitext(os.path.basename(p))[0] for p in ft_files}
    print(f"Full texts found: {len(ft_pmids)}")

    noise = get_noise_pmids("tda")
    docs = _load_documents(cfg["jsonl_path"], emb["embed_mesh_terms"],
                           exclude_pmids=set(noise) | ft_pmids)
    n_abs = len(docs)

    meta = {}
    with open(cfg["jsonl_path"], "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                m = json.loads(line)["metadata"]
                meta[str(m.get("pmid"))] = m
    for path in ft_files:
        pmid = os.path.splitext(os.path.basename(path))[0]
        text = open(path, "r", encoding="utf-8").read()
        m = meta.get(pmid, {})
        docs.append(Document(
            text=text,
            metadata={"pmid": pmid, "journal": m.get("journal", ""), "year": m.get("year", ""),
                      "source": "full text"},
            excluded_embed_metadata_keys=["pmid", "journal", "year", "source"],
        ))
    print(f"{n_abs} abstracts + {len(ft_files)} full texts = {len(docs)} documents")

    Settings.embed_model = HuggingFaceEmbedding(model_name=emb["model_name"],
                                                cache_folder=emb["cache_folder"])
    Settings.text_splitter = SentenceSplitter(chunk_size=emb["chunk_size"],
                                              chunk_overlap=emb["chunk_overlap"])
    store = FaissVectorStore(faiss_index=faiss.IndexFlatL2(emb["dimensions"]))
    ctx = StorageContext.from_defaults(vector_store=store)
    index = VectorStoreIndex.from_documents(docs, storage_context=ctx, show_progress=True)
    os.makedirs(persist_dir, exist_ok=True)
    index.storage_context.persist(persist_dir=persist_dir)
    print(f"Index saved to {persist_dir}")


def questions(args):
    """Run the fixed questions (pilot.run_pilot.cmd_questions) on the mixed index."""
    import lacunai.index_manager as im
    from pilot import run_pilot
    original = im.load_index
    im.load_index = lambda corpus, embed: original(FT_CORPUS, embed)
    run_pilot.cmd_questions(args)


def main():
    p = argparse.ArgumentParser(description="PATCH pilot: abstracts + full texts")
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("build"); sp.set_defaults(fn=build)
    sp = sub.add_parser("questions")
    sp.add_argument("--top-k", type=int, default=10)
    sp.add_argument("--tag", default="_ft")
    sp.set_defaults(fn=questions)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
