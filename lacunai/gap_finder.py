"""
gap_finder.py — Term Tagging + Proactive Gap Discovery
=========================================================
Two problems solved together, because the second depends on the first:

1. TERM AMBIGUITY (e.g. "microparticles" pulling in materials-science /
   drug-delivery / air-pollution noise unrelated to biological EVs).
   Solved by tagging each article with exactly which registry terms appear
   in its title+abstract, using the full text we already have locally — no
   new PubMed calls needed. Articles matched ONLY by an ambiguous term and
   nothing else are flagged as low-confidence.

2. PROACTIVE GAP DISCOVERY (the chatbot should SURFACE gaps, not just
   answer "this isn't well covered" when asked about something specific).
   Solved by computing a gap score per MeSH term: how often a term appears
   in the OMV/bacterial subset vs. how often it appears in the EV field
   broadly. A term that's common in EVs generally but rare specifically in
   the OMV subset is a quantifiable, citable gap — not an LLM guess.

This produces a ranked table that a UI panel (or the chatbot) can present
unprompted, e.g. "Top 10 under-studied mechanisms in bacterial EVs" —
exactly what the D-A-CH abstract already claims as a finding, now backed
by a number instead of an impression.

Author: Alberto Sánchez-Pascuala
"""

import json
import re
import pandas as pd

from lacunai.corpus_registry import get_corpus_config


# ---------------------------------------------------------------------------
# 1. TERM TAGGING — resolve ambiguity by checking what's ACTUALLY in the text
# ---------------------------------------------------------------------------

# Terms considered unambiguous EV-specific signals on their own: if an
# article matches ONLY ambiguous terms (currently just "microparticles",
# the one flagged during query design) and none of these, it's low-confidence.
AMBIGUOUS_TERMS = {"microparticles"}

UNAMBIGUOUS_TERMS = {
    "extracellular vesicles", "extracellular particles", "exosomes",
    "ectosomes", "microvesicles", "apoptotic bodies", "migrasomes",
    "oncosomes", "apoptosomes", "amphisomes", "iccosomes",
    "secretory autophagosome", "exopher", "outer membrane vesicles",
    "omv", "bacterial extracellular vesicles",
}

# OMV/bacterial-specific terms — define the "OMV subset" used for gap scoring
OMV_TERMS = {"outer membrane vesicles", "omv", "bacterial extracellular vesicles"}

# Biological/hematological context terms that, if present alongside a
# microparticles-ONLY match, indicate genuine historical EV terminology
# (pre-ISEV blood/vascular literature routinely called EVs "platelet
# microparticles", "endothelial microparticles", "circulating
# microparticles") rather than materials-science/drug-delivery noise.
# Confirmed necessary by manually inspecting a random sample of 20
# low_confidence titles: ~20% were genuine EV papers using this older
# terminology (e.g. "platelet microparticles in carotid atherosclerosis"),
# not noise — a blind exclusion would have discarded them.
CONTEXT_RESCUE_TERMS = {
    "platelet", "endothelial", "circulating", "plasma", "leukocyte",
    "erythrocyte", "monocyte", "thrombogenicity", "thrombus", "thrombosis",
    "atherosclerosis", "coagulation", "hemostasis", "cardiovascular",
    "myocardial", "atrial fibrillation", "blood cells", "whole blood",
}


def _has_rescue_context(title: str, abstract: str) -> bool:
    """Check for hematology/cardiovascular context that rescues a
    microparticles-only match from being flagged as noise."""
    text = f"{title} {abstract}".lower()
    return any(term in text for term in CONTEXT_RESCUE_TERMS)


def tag_article_terms(title: str, abstract: str) -> set:
    """
    Return the set of registry terms that literally appear in this
    article's title+abstract (case-insensitive substring match). This is
    deliberately simple — it doesn't need to replicate PubMed's exact
    Title/Abstract field matching, just to tell us which terms are
    textually present for confidence-flagging and subset assignment.
    """
    text = f"{title} {abstract}".lower()
    matched = set()
    for term in UNAMBIGUOUS_TERMS | AMBIGUOUS_TERMS:
        # Allow an optional trailing "s" (plural/possessive) after the term —
        # a plain \bterm\b would fail to match "OMVs" against "omv", or
        # "exosome's" against "exosomes", since the trailing letter breaks
        # the word boundary. Caught by testing against real plural usage.
        pattern = r"\b" + re.escape(term) + r"'?s?\b"
        if re.search(pattern, text):
            matched.add(term)
    return matched


def load_and_tag_corpus(corpus_name: str) -> pd.DataFrame:
    """
    Load the raw corpus JSON and tag every article with:
    - matched_terms: which registry terms are textually present
    - low_confidence: True if the ONLY matched term(s) are ambiguous ones
      (e.g. matched "microparticles" but nothing else EV-specific) AND no
      hematology/cardiovascular rescue context is present
    - rescued_ev_synonym: True if flagged ambiguous-only but rescued by
      context (kept as genuine, not counted as low_confidence) — logged
      separately so the rescue logic's impact stays visible/auditable
    - in_omv_subset: True if any OMV/bacterial-specific term matched
    """
    config = get_corpus_config(corpus_name)
    with open(config["raw_json_path"], "r", encoding="utf-8") as f:
        articles = json.load(f)

    rows = []
    for art in articles:
        title = art.get("title", "") or ""
        abstract = art.get("abstract", "") or ""
        matched = tag_article_terms(title, abstract)

        is_ambiguous_only = bool(matched) and matched.issubset(AMBIGUOUS_TERMS)
        rescued = is_ambiguous_only and _has_rescue_context(title, abstract)
        low_confidence = is_ambiguous_only and not rescued
        in_omv_subset = bool(matched & OMV_TERMS)

        rows.append({
            "pmid": art.get("pmid", ""),
            "year": art.get("year", ""),
            "mesh_terms": art.get("mesh_terms", []),
            "matched_terms": matched,
            "low_confidence": low_confidence,
            "rescued_ev_synonym": rescued,
            "in_omv_subset": in_omv_subset,
        })

    return pd.DataFrame(rows)


def get_noise_pmids(corpus_name: str) -> set:
    """
    Return the set of PMIDs flagged as genuine noise (low_confidence=True,
    after context rescue) — meant to be reused by index_manager.py (to
    exclude them from the vector index) and analysis.py (to exclude them
    from Literature Landscape plots), so the same filtering logic applies
    consistently across the chatbot, gap analysis, and landscape views.
    """
    df = load_and_tag_corpus(corpus_name)
    return set(df[df["low_confidence"]]["pmid"].astype(str))


def noise_report(df: pd.DataFrame) -> dict:
    """Quick summary of how much of the corpus is flagged low-confidence,
    and how many were rescued by hematology/cardiovascular context."""
    total = len(df)
    low_conf = df["low_confidence"].sum()
    rescued = df["rescued_ev_synonym"].sum()
    return {
        "total_articles": total,
        "low_confidence_articles": int(low_conf),
        "low_confidence_pct": round(100 * low_conf / total, 2) if total else 0,
        "rescued_ev_synonym_articles": int(rescued),
    }


# ---------------------------------------------------------------------------
# 2. GAP SCORING — MeSH term frequency, OMV subset vs. full EV field
# ---------------------------------------------------------------------------

def compute_gap_scores(df: pd.DataFrame, min_corpus_freq: float = 0.01,
                        min_subset_freq: float = 0.0,
                        exclude_low_confidence: bool = True) -> pd.DataFrame:
    """
    For each MeSH term, compute:
        gap_ratio = (frequency within the OMV subset) / (frequency across the full corpus)

    A LOW gap_ratio means the term is common in EV literature broadly but
    rare specifically within the OMV/bacterial subset — a quantifiable gap.

    min_corpus_freq filters out rare MeSH terms (appearing in <1% of the
    full corpus by default) so the ranking isn't dominated by noise from
    terms that are just rare everywhere, not specifically absent from OMVs.

    min_subset_freq filters out terms that are near-ABSENT from the OMV
    subset itself (default 0.0 = no filter). Without this, the lowest-ratio
    terms are dominated by categories that are simply inapplicable to
    bacteria by definition (e.g. "Mesenchymal Stem Cell Transplantation",
    "Liquid Biopsy") rather than genuinely under-studied mechanisms that DO
    apply to OMVs but are rarer than expected. Set this to a small positive
    value (e.g. 0.005) to require the term actually appear in the OMV
    subset at a real, non-trivial rate before counting it as a "gap" —
    surfacing relative under-study rather than categorical inapplicability.

    exclude_low_confidence drops articles flagged by tag_article_terms()
    as likely noise (e.g. "microparticles"-only matches) before counting,
    so the gap scores aren't skewed by off-topic articles.
    """
    work_df = df[~df["low_confidence"]] if exclude_low_confidence else df

    full_n = len(work_df)
    omv_df = work_df[work_df["in_omv_subset"]]
    omv_n = len(omv_df)

    if omv_n == 0:
        raise ValueError("No articles in the OMV subset after filtering — check term tagging.")

    full_mesh_counts = work_df.explode("mesh_terms")["mesh_terms"].value_counts()
    omv_mesh_counts = omv_df.explode("mesh_terms")["mesh_terms"].value_counts()

    full_freq = full_mesh_counts / full_n
    omv_freq = (omv_mesh_counts / omv_n).reindex(full_freq.index, fill_value=0)

    gap_table = pd.DataFrame({
        "full_corpus_freq": full_freq,
        "omv_subset_freq": omv_freq,
        "full_corpus_count": full_mesh_counts,
    })
    gap_table = gap_table[gap_table["full_corpus_freq"] >= min_corpus_freq]
    gap_table = gap_table[gap_table["omv_subset_freq"] >= min_subset_freq]
    gap_table["gap_ratio"] = gap_table["omv_subset_freq"] / gap_table["full_corpus_freq"]

    # Force the index name explicitly rather than assuming reset_index()
    # produces a column literally named "index" — value_counts() on the
    # "mesh_terms" column actually names the resulting index "mesh_terms"
    # (plural), not "index", so relying on that assumption silently
    # produced the wrong column name.
    gap_table.index.name = "mesh_term"
    return gap_table.sort_values("gap_ratio").reset_index()


def top_gaps(corpus_name: str, n: int = 10, min_corpus_freq: float = 0.01) -> pd.DataFrame:
    """
    Convenience entry point: tag the corpus, compute gap scores, return the
    top N most under-studied MeSH terms specifically within the OMV subset.
    This is what a UI panel calls to proactively surface gaps — no question
    needed from the user.
    """
    df = load_and_tag_corpus(corpus_name)
    gap_table = compute_gap_scores(df, min_corpus_freq=min_corpus_freq)
    return gap_table.head(n)
