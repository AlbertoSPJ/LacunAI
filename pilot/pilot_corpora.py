"""
pilot_corpora.py -- Corpus definitions for the PATCH pilot (TDA)
==================================================================
Registers two extra corpora in LacunAI's CORPUS_REGISTRY WITHOUT editing
corpus_registry.py: importing this module adds the entries in-process.

    tda               Literature on toluenediamine (TDA), the aromatic amine
                      released when polyurethane (PU) is chemically recycled.
    arom_catabolism   Wider literature on bacterial catabolism of aromatic
                      compounds. Used only as the REFERENCE for the gap
                      analysis (what is common in aromatic catabolism but
                      rare or absent for TDA).

As in the main LacunAI repo, the exact PubMed queries are documented here and
the corpus itself (abstracts) is NOT redistributed: anyone can rebuild it from
these queries with their own free NCBI credentials.
"""

from lacunai.corpus_registry import CORPUS_REGISTRY

END_DATE = "2026/12/01"   # cut-off of the pilot; edit if you re-run later
END_YEAR = 2026


def _paths(name: str) -> dict:
    return {
        "persist_dir": f"./corpora/vector_index_{name}",
        "pmids_checkpoint_path": f"./corpora/{name}_pmids_checkpoint.json",
        "raw_jsonl_path": f"./corpora/{name}_metadata_incremental.jsonl",
        "raw_json_path": f"./corpora/{name}_metadata_only.json",
        "jsonl_path": f"./corpora/{name}_rag.jsonl",
    }


TDA_TERMS = [
    '"toluenediamine"[Title/Abstract]',
    '"toluenediamines"[Title/Abstract]',
    '"toluene diamine"[Title/Abstract]',
    '"toluene diamines"[Title/Abstract]',
    '"tolylenediamine"[Title/Abstract]',
    '"diaminotoluene"[Title/Abstract]',
    '"diaminotoluenes"[Title/Abstract]',
    '"2,4-diaminotoluene"[Title/Abstract]',
    '"2,6-diaminotoluene"[Title/Abstract]',
    '"2,4-toluenediamine"[Title/Abstract]',
    '"2,6-toluenediamine"[Title/Abstract]',
    '"2,4-TDA"[Title/Abstract]',
    '"2,6-TDA"[Title/Abstract]',
    '"toluene-2,4-diamine"[Title/Abstract]',
    '"toluene-2,6-diamine"[Title/Abstract]',
    '"toluylenediamine"[Title/Abstract]',
    '"m-toluenediamine"[Title/Abstract]',
    '"methyl-m-phenylenediamine"[Title/Abstract]',
    '"4-methyl-1,3-phenylenediamine"[Title/Abstract]',
]

# One self-contained clause: build_query() wraps the term list in
# "(... OR ...) AND english[lang]", so a single term is fine.
AROM_CATABOLISM_TERMS = [
    '(("aromatic compounds"[Title/Abstract] OR "aromatic compound"[Title/Abstract] '
    'OR "aromatic hydrocarbons"[Title/Abstract] OR "aromatic amines"[Title/Abstract] '
    'OR "aromatic amine"[Title/Abstract] OR xenobiotic[Title/Abstract] '
    'OR xenobiotics[Title/Abstract]) '
    'AND (biodegradation[Title/Abstract] OR catabolism[Title/Abstract] '
    'OR "degradation pathway"[Title/Abstract] OR "catabolic pathway"[Title/Abstract]) '
    'AND (bacteria[Title/Abstract] OR bacterial[Title/Abstract] '
    'OR Pseudomonas[Title/Abstract]))'
]


def register() -> None:
    CORPUS_REGISTRY["tda"] = {
        "label": "Toluenediamine (TDA) -- PATCH pilot",
        "description": "Literature on toluenediamine isomers (PU-derived aromatic amine).",
        "terms": TDA_TERMS,
        "start_year": 1990,
        "end_year": END_YEAR,
        "end_date": END_DATE,
        "doc_count": None,
        "hf_dataset_repo": None,
        **_paths("tda"),
    }
    CORPUS_REGISTRY["arom_catabolism"] = {
        "label": "Bacterial catabolism of aromatics -- reference for gap analysis",
        "description": "Wider literature used only as the reference corpus.",
        "terms": AROM_CATABOLISM_TERMS,
        "start_year": 1990,
        "end_year": END_YEAR,
        "end_date": END_DATE,
        "doc_count": None,
        "hf_dataset_repo": None,
        **_paths("arom_catabolism"),
    }


register()
