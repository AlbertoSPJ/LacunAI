"""
index_manager.py — Generic Vector Index Builder
==================================================
Generalizes GutFeeling's load_or_create_index() to work with ANY corpus in
corpus_registry.py, and — unlike GutFeeling — ANY embedding configuration
too, not just a hardcoded MiniLM setup.

Why separate embedding configs from the corpus registry entirely?
The raw fetch (corpus_builder.py) is the expensive, slow step — hours of
PubMed API calls. Once ev_omv_rag.jsonl exists, re-indexing it with a
different embedding model or chunk_size is cheap (minutes, all local
computation) and requires zero new PubMed calls. Keeping EMBED_CONFIGS
separate from CORPUS_REGISTRY means you can build several indices from the
SAME corpus JSONL to compare retrieval quality before picking one for the
final app — exactly the "microparticles noise" or "truncated abstracts"
questions that are best answered empirically, not by guessing.

Known issue this addresses (found reviewing GutFeeling's setup): MiniLM-L6-v2
has a 256-token sequence limit, but GutFeeling used chunk_size=1024 — most
abstracts were silently truncated at embedding time with no error raised.
The "minilm_default" config below reproduces GutFeeling's exact setup for
baseline comparison; "minilm_tuned" fixes the truncation issue.

Usage:
    from lacunai.index_manager import build_index, load_index

    build_index("ev_omv", "minilm_tuned")          # build once
    index = load_index("ev_omv", "minilm_tuned")   # load on subsequent runs

Author: Alberto Sánchez-Pascuala
"""

import os
import json
import faiss
from llama_index.core import (
    VectorStoreIndex,
    StorageContext,
    load_index_from_storage,
    Settings,
    Document
)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.core.node_parser import SentenceSplitter
from llama_index.vector_stores.faiss import FaissVectorStore

from lacunai.corpus_registry import get_corpus_config
from lacunai.gap_finder import get_noise_pmids


# ---------------------------------------------------------------------------
# EMBEDDING CONFIGURATIONS
# ---------------------------------------------------------------------------
# Each entry is a complete recipe for turning a corpus JSONL into a vector
# index: which embedding model, what chunk size (must respect the model's
# real sequence limit), and whether to embed MeSH terms alongside the
# abstract or keep them as metadata-only (not embedded, still shown in
# results, but not competing for the model's limited token budget).

EMBED_CONFIGS = {
    "minilm_default": {
        "label": "MiniLM-L6-v2, GutFeeling defaults (baseline for comparison)",
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
        "cache_folder": "./corpora/embed_cache/minilm",
        "dimensions": 384,        # needed to create the FAISS index — must match the model's output size
        "chunk_size": 1024,       # NOTE: exceeds MiniLM's 256-token limit —
        "chunk_overlap": 50,      # reproduced deliberately as a baseline,
        "embed_mesh_terms": True, # matching GutFeeling's original behavior.
    },
    "minilm_tuned": {
        "label": "MiniLM-L6-v2, tuned to respect its 256-token limit",
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
        "cache_folder": "./corpora/embed_cache/minilm",  # same weights, reused
        "dimensions": 384,
        "chunk_size": 220,         # leaves margin under the 256-token limit
        "chunk_overlap": 20,
        "embed_mesh_terms": False, # MeSH kept as metadata only, not embedded —
                                    # frees the token budget for the abstract text
    },
    "minilm_tuned_v2": {
        "label": "MiniLM-L6-v2, tuned (v2 — noise-filtered rebuild)",
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
        "cache_folder": "./corpora/embed_cache/minilm",
        "dimensions": 384,
        "chunk_size": 220,
        "chunk_overlap": 20,
        "embed_mesh_terms": False,
        # Identical params to minilm_tuned — exists only so build_index()
        # writes to a fresh persist_dir (vector_index_ev_omv_minilm_tuned_v2)
        # instead of the old one, which Windows/OneDrive/antivirus refused
        # to let shutil.rmtree() delete. Sidesteps the file-lock fight
        # entirely rather than continuing to chase which process holds it.
    },
    # Add a biomedical-specific model here later for comparison, e.g.:
    # "pubmedbert": {
    #     "label": "PubMedBERT-based embeddings",
    #     "model_name": "<hf-repo-id>",
    #     "cache_folder": "./corpora/embed_cache/pubmedbert",
    #     "dimensions": ...,       # check the model card for its output size
    #     "chunk_size": ...,       # set to that model's real sequence limit
    #     "chunk_overlap": ...,
    #     "embed_mesh_terms": False,
    # },
}


def get_embed_config(embed_config_name: str) -> dict:
    if embed_config_name not in EMBED_CONFIGS:
        available = ", ".join(EMBED_CONFIGS.keys())
        raise ValueError(f"Unknown embed config '{embed_config_name}'. Available: {available}")
    return EMBED_CONFIGS[embed_config_name]


def _persist_dir(corpus_name: str, embed_config_name: str) -> str:
    """
    Each (corpus, embedding config) pair gets its own persist directory, so
    building "ev_omv" with "minilm_default" and "minilm_tuned" never
    overwrites the other — both stay on disk for side-by-side comparison.
    """
    return f"./corpora/vector_index_{corpus_name}_{embed_config_name}"


# ---------------------------------------------------------------------------
# DOCUMENT LOADING
# ---------------------------------------------------------------------------

def _load_documents(jsonl_path: str, embed_mesh_terms: bool, exclude_pmids: set = None) -> list:
    """
    Load a corpus JSONL into LlamaIndex Document objects.

    If embed_mesh_terms is False, MeSH terms are stripped from the embedded
    text (the "content" field already has them appended by corpus_builder's
    build_jsonl) and kept only in metadata — still visible in results, but no
    longer competing with the abstract for the embedding model's token
    budget.

    exclude_pmids: optional set of PMIDs to skip entirely — used to keep
    genuine noise (e.g. materials-science "microparticles" papers that
    aren't really about EVs) out of the vector index, per gap_finder.py's
    get_noise_pmids(). Articles rescued by hematology/cardiovascular
    context are NOT in this set and are kept normally.
    """
    exclude_pmids = exclude_pmids or set()
    documents = []
    skipped = 0
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            article = json.loads(line)

            pmid = article["metadata"].get("pmid", "N/A")
            if str(pmid) in exclude_pmids:
                skipped += 1
                continue

            content = article["content"]

            if not embed_mesh_terms and " MeSH: " in content:
                content = content.split(" MeSH: ")[0]

            doc_metadata = {
                "pmid": pmid,
                "journal": article["metadata"].get("journal", "Unknown"),
                "year": article["metadata"].get("year", "N/A"),
            }
            documents.append(Document(
                text=content,
                metadata=doc_metadata,
                # pmid/journal/year are excluded from the EMBEDDING text
                # (identical vectors to before -- zero impact on search
                # quality) but remain visible to the LLM by default, since
                # only embedding is restricted here. Without this, the
                # model never sees which PMID/journal goes with which
                # title, and can confabulate a plausible-looking pairing
                # when asked to produce a structured per-article answer
                # (confirmed happening with an author-listing query).
                excluded_embed_metadata_keys=["pmid", "journal", "year"],
            ))

    if skipped:
        print(f"Skipped {skipped} articles flagged as noise (see gap_finder.get_noise_pmids).")

    return documents


# ---------------------------------------------------------------------------
# BUILD / LOAD
# ---------------------------------------------------------------------------

def build_index(corpus_name: str, embed_config_name: str, show_progress: bool = True):
    """
    Build a vector index for (corpus_name, embed_config_name) from the
    corpus's JSONL, and persist it to its own directory. Safe to call for
    multiple embed_config_name values against the same corpus — each gets
    an independent index, none overwrite each other.

    Uses FaissVectorStore instead of LlamaIndex's default SimpleVectorStore.
    SimpleVectorStore serializes every vector as JSON text, which becomes a
    real bottleneck to LOAD back at this corpus's scale (~100k+ chunks):
    dataclasses_json decodes it element-by-element with recursive type
    checks, taking minutes on a single core. FAISS stores vectors in a
    compact binary format that loads in seconds regardless of count — the
    docstore (text + metadata only, no vectors) stays JSON, which is fine
    since it's much smaller.
    """
    corpus_config = get_corpus_config(corpus_name)
    embed_config = get_embed_config(embed_config_name)
    persist_dir = _persist_dir(corpus_name, embed_config_name)

    if os.path.exists(persist_dir):
        print(f"Index already exists at {persist_dir} — skipping build. "
              f"Delete that folder first if you want to rebuild.")
        return

    print(f"Loading documents from {corpus_config['jsonl_path']}...")
    print("Checking for noise articles to exclude (this re-runs the tagging pass)...")
    noise_pmids = get_noise_pmids(corpus_name)
    documents = _load_documents(
        corpus_config["jsonl_path"], embed_config["embed_mesh_terms"], exclude_pmids=noise_pmids
    )
    print(f"{len(documents)} documents loaded.")

    embed_model = HuggingFaceEmbedding(
        model_name=embed_config["model_name"],
        cache_folder=embed_config["cache_folder"]
    )
    Settings.embed_model = embed_model
    Settings.text_splitter = SentenceSplitter(
        chunk_size=embed_config["chunk_size"],
        chunk_overlap=embed_config["chunk_overlap"]
    )

    faiss_index = faiss.IndexFlatL2(embed_config["dimensions"])
    vector_store = FaissVectorStore(faiss_index=faiss_index)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    print(f"Building index with '{embed_config['label']}'... this may take a while.")
    vector_index = VectorStoreIndex.from_documents(
        documents, storage_context=storage_context, show_progress=show_progress
    )

    os.makedirs(persist_dir, exist_ok=True)
    vector_index.storage_context.persist(persist_dir=persist_dir)
    print(f"Index saved to {persist_dir}")

    return vector_index


def load_index(corpus_name: str, embed_config_name: str):
    """
    Load a previously-built index from disk. Raises a clear error if it
    doesn't exist yet, rather than silently building one — building is slow
    enough that it should always be an explicit, deliberate step.

    Loads the FAISS binary vector store directly (fast, seconds regardless
    of vector count) instead of SimpleVectorStore's default JSON path.
    """
    persist_dir = _persist_dir(corpus_name, embed_config_name)
    if not os.path.exists(persist_dir):
        raise FileNotFoundError(
            f"No index found at {persist_dir}. "
            f"Run build_index('{corpus_name}', '{embed_config_name}') first."
        )

    embed_config = get_embed_config(embed_config_name)
    embed_model = HuggingFaceEmbedding(
        model_name=embed_config["model_name"],
        cache_folder=embed_config["cache_folder"]
    )
    Settings.embed_model = embed_model

    vector_store = FaissVectorStore.from_persist_dir(persist_dir)
    storage_context = StorageContext.from_defaults(
        vector_store=vector_store, persist_dir=persist_dir
    )
    return load_index_from_storage(storage_context=storage_context)
