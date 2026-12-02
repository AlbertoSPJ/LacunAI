"""
gaps.py -- Two-corpus gap analysis for the PATCH pilot
=========================================================
LacunAI's gap_finder.py compares an OMV subset against the whole EV corpus
(hard-wired term sets). Here the same idea is applied to two separate corpora:

    subset    = literature on the compound (TDA)
    reference = wider literature on bacterial catabolism of aromatics

A term that is frequent in the reference but rare or absent in the subset is a
candidate gap. Two kinds of terms are scored:

    1. MeSH descriptors (only for records that already have MeSH indexing;
       the most recent records often do not, and the share is reported).
    2. Enzyme names ("...ase" words) and EC numbers extracted from the
       title + abstract text.

Only the standard library and pandas are needed (no LlamaIndex, no network).
"""

import re
from collections import Counter

import pandas as pd

# MeSH "check tags" describe study populations, not mechanisms.
CHECK_TAGS = {
    "Humans", "Animals", "Male", "Female", "Mice", "Rats", "Adult", "Aged",
    "Middle Aged", "Child", "Infant", "Adolescent", "Young Adult", "Pregnancy",
    "Rabbits", "Dogs", "Cattle", "Swine", "Guinea Pigs", "Hamsters",
    "Time Factors", "Kinetics", "Temperature", "Hydrogen-Ion Concentration",
}

# Words ending in "ase" that are not enzymes.
NOT_ENZYMES = {
    "disease", "diseases", "phase", "phases", "base", "bases", "case", "cases",
    "release", "released", "releases", "increase", "increases", "decrease",
    "decreases", "database", "databases", "purchase", "ease", "lease", "cease",
    "grease", "decease", "whereas", "chase", "erase", "appease", "showcase",
    "baseline", "rephase", "biphase", "multiphase", "wase", "usease", "ase",
    "microbase", "oversase", "pase", "iase",
}

ENZYME_RE = re.compile(r"\b([a-z][a-z0-9\-]{2,}ase)s?\b")
EC_RE = re.compile(r"\bEC\s?(\d{1,2}\.\d{1,2}\.\d{1,3}\.\d{1,3})\b", re.IGNORECASE)


def _pmid(a: dict) -> str:
    return str(a.get("pmid", ""))


def _text(a: dict) -> str:
    return f"{a.get('title', '') or ''} {a.get('abstract', '') or ''}"


def enzyme_terms(text: str) -> set:
    low = text.lower()
    found = {m for m in ENZYME_RE.findall(low) if m not in NOT_ENZYMES}
    found |= {f"EC {m}" for m in EC_RE.findall(text)}
    return found


def _freq_table(subset_sets: list, reference_sets: list, min_ref_freq: float,
                exclude: set = None) -> pd.DataFrame:
    n_sub, n_ref = len(subset_sets), len(reference_sets)
    if n_sub == 0 or n_ref == 0:
        raise ValueError("Empty subset or reference after filtering.")
    sub_c, ref_c = Counter(), Counter()
    for s in subset_sets:
        sub_c.update(s)
    for s in reference_sets:
        ref_c.update(s)
    exclude = exclude or set()
    rows = []
    for term, rn in ref_c.items():
        rf = rn / n_ref
        if rf < min_ref_freq or term in exclude:
            continue
        sn = sub_c.get(term, 0)
        sf = sn / n_sub
        rows.append({
            "term": term,
            "reference_n": rn, "reference_freq": round(rf, 4),
            "subset_n": sn, "subset_freq": round(sf, 4),
            "gap_ratio": round(sf / rf, 4),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values(["gap_ratio", "reference_freq"], ascending=[True, False]).reset_index(drop=True)


def split_reference(subset: list, reference: list) -> list:
    """Remove from the reference every record that is also in the subset."""
    sub_ids = {_pmid(a) for a in subset}
    return [a for a in reference if _pmid(a) not in sub_ids]


def mesh_gaps(subset: list, reference: list, min_ref_freq: float = 0.02):
    reference = split_reference(subset, reference)
    sub = [a for a in subset if a.get("mesh_terms")]
    ref = [a for a in reference if a.get("mesh_terms")]
    table = _freq_table([set(a["mesh_terms"]) for a in sub],
                        [set(a["mesh_terms"]) for a in ref],
                        min_ref_freq, exclude=CHECK_TAGS)
    info = {
        "subset_total": len(subset), "subset_with_mesh": len(sub),
        "reference_total": len(reference), "reference_with_mesh": len(ref),
    }
    return table, info


def enzyme_gaps(subset: list, reference: list, min_ref_freq: float = 0.01):
    reference = split_reference(subset, reference)
    sub = [a for a in subset if (a.get("abstract") or "").strip()]
    ref = [a for a in reference if (a.get("abstract") or "").strip()]
    table = _freq_table([enzyme_terms(_text(a)) for a in sub],
                        [enzyme_terms(_text(a)) for a in ref], min_ref_freq)
    info = {
        "subset_total": len(subset), "subset_with_abstract": len(sub),
        "reference_total": len(reference), "reference_with_abstract": len(ref),
    }
    return table, info
