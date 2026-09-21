"""
corpus_registry.py — Swappable Corpus Registry
================================================
Central registry of all literature corpora available to LacunAI. Each entry
describes ONE corpus: its PubMed query, where its vector index lives, and
basic metadata for the UI.

Why a registry instead of hardcoding a single corpus (as GutFeeling does)?
LacunAI's core premise is that the same RAG + gap-finding pipeline should work
across scientific fields. Making the corpus a *selectable config* rather than
a hardcoded constant is what allows the UI to offer a corpus picker, and
lets Phase 2 (on-demand corpus creation) simply add entries to this dict at
runtime instead of requiring any change to app.py, index_manager.py, or
corpus_builder.py.

Adding a new corpus today (manual step):
    1. Run corpus_builder.py with a new --corpus-name and --query
    2. Add an entry here pointing at the resulting persist_dir / HF dataset

Author: Alberto Sánchez-Pascuala
"""

CORPUS_REGISTRY = {
    "ev_omv": {
        "label": "Extracellular Vesicles (incl. bacterial OMVs)",
        "description": (
            "Broad EV corpus spanning exosomes, ectosomes, microvesicles, "
            "microparticles, apoptotic bodies, migrasomes and oncosomes, "
            "plus bacterial outer membrane vesicles (OMVs) as a subset."
        ),
        "persist_dir": "./corpora/vector_index_ev_omv",
        "pmids_checkpoint_path": "./corpora/ev_omv_pmids_checkpoint.json",
        "raw_jsonl_path": "./corpora/ev_omv_metadata_incremental.jsonl",
        "raw_json_path": "./corpora/ev_omv_metadata_only.json",
        "jsonl_path": "./corpora/ev_omv_rag.jsonl",
        "hf_dataset_repo": "AlbertoSPJ/lacunai-ev-omv-corpus",
        "terms": [
            '"extracellular vesicles"[Title/Abstract]',
            '"extracellular particles"[Title/Abstract]',
            'exosomes[Title/Abstract]',
            'exosome[Title/Abstract]',
            'ectosomes[Title/Abstract]',
            'microvesicles[Title/Abstract]',
            'microparticles[Title/Abstract]',
            '"apoptotic bodies"[Title/Abstract]',
            '"apoptotic body"[Title/Abstract]',
            'migrasomes[Title/Abstract]',
            'oncosomes[Title/Abstract]',
            'apoptosomes[Title/Abstract]',
            'amphisomes[Title/Abstract]',
            'amphisome[Title/Abstract]',
            'iccosomes[Title/Abstract]',
            '"secretory autophagosome"[Title/Abstract]',
            '"secretory autophagosomes"[Title/Abstract]',
            'exopher[Title/Abstract]',
            'exophers[Title/Abstract]',
            '"outer membrane vesicles"[Title/Abstract]',
            'OMV[Title/Abstract]',
            'OMVs[Title/Abstract]',
            '"bacterial extracellular vesicles"[Title/Abstract]',
        ],
        "start_year": 1981,  # year the term "exosome" was coined (Trams et al.)
        "end_year": 2026,
        "end_date": "2026/08/31",  # 2026 is the current year; cut off at this exact date
        "doc_count": None,  # filled in after a successful fetch
    },
    # Future corpora (e.g. "co2_fixation", "microbiota") get added here,
    # either by hand or, in Phase 2, by an automated query-generation step.
}


def build_query(terms: list) -> str:
    """Build a PubMed boolean query string from a list of Title/Abstract terms."""
    return "(" + " OR ".join(terms) + ") AND english[lang]"


def get_corpus_config(corpus_name: str) -> dict:
    """
    Look up a corpus config by name. Raises a clear error if the name is
    unknown, since a silent KeyError deep in index_manager.py is much
    harder to debug than a failure right at the point of selection.

    pubmed_query is computed on the fly from "terms", so the two can never
    drift out of sync — editing the terms list is the only thing you need
    to do to change the query.
    """
    if corpus_name not in CORPUS_REGISTRY:
        available = ", ".join(CORPUS_REGISTRY.keys())
        raise ValueError(
            f"Unknown corpus '{corpus_name}'. Available corpora: {available}"
        )
    config = dict(CORPUS_REGISTRY[corpus_name])  # shallow copy, don't mutate the registry
    config["pubmed_query"] = build_query(config["terms"])
    return config


def list_corpora() -> list[str]:
    """Return the list of registered corpus names, for populating UI selectors."""
    return list(CORPUS_REGISTRY.keys())


def ensure_corpus_downloaded(corpus_name: str) -> None:
    """
    Internal mechanism for the DEPLOYED SPACE ONLY -- not the general
    installation path (see README.md's Installation section). On a fresh
    Space cold start, the large corpus files (raw metadata JSON, prebuilt
    FAISS index) won't exist in the git repo -- committing hundreds of MB
    of binary data to git is impractical, and redistributing fetched
    PubMed abstracts to arbitrary third parties raises its own copyright
    questions (publisher copyright can attach to abstract text). Instead,
    this mirrors GutFeeling's approach for the SPACE specifically: it
    downloads a prebuilt copy from a *private* HuggingFace Hub dataset
    repo, gated behind the author's own HF_TOKEN_READ secret -- only the
    author's own deployment can use this path. Anyone else extending this
    repo should build their own corpus via corpus_builder.py + their own
    free NCBI credentials instead (see README.md).

    No-ops instantly if the raw JSON is already present locally (normal
    case for local development, or an already-warm Space instance).
    """
    import os

    config = get_corpus_config(corpus_name)
    if os.path.exists(config["raw_json_path"]):
        return

    hf_repo = config.get("hf_dataset_repo")
    if not hf_repo:
        raise FileNotFoundError(
            f"{config['raw_json_path']} not found locally, and no "
            f"hf_dataset_repo is configured for corpus '{corpus_name}' in "
            f"corpus_registry.py -- set it to the HF Hub dataset repo id "
            f"you uploaded the corpus/index to."
        )

    from huggingface_hub import snapshot_download
    snapshot_download(
        repo_id=hf_repo,
        repo_type="dataset",
        local_dir="./corpora",
        token=os.getenv("HF_TOKEN_READ")
    )
