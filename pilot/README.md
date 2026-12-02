# PATCH pilot: LacunAI applied to toluenediamine (TDA)

A small, reproducible test of LacunAI on the literature of one compound of the
PATCH project (Ramon y Cajal 2026): toluenediamine (TDA), the aromatic amine
released when polyurethane is chemically recycled.

## Summary

* The pipeline (corpus -> RAG -> gap analysis) runs end to end on a new compound,
  from a PubMed query to answers with PMIDs, using only public sources and a personal
  computer.
* Abstracts alone do not answer questions about genes, enzymes and intermediates.
  With five open-access full texts added, the proposed upper pathway of
  *P. capeferrum* TDA1 is retrieved, which supports the use of full texts in PATCH.
* Every answer is checked against the source papers: proposed steps are sometimes
  reported as identified, so human review stays part of the workflow.

**What it is.** A demonstration that the pipeline runs on a new compound, and a test of
what abstracts alone can and cannot answer.
**What it is not.** A benchmark. It does not test the ML ranking of candidate enzymes
(that is Decision 1 of the project), and it is not a blind test.

Everything lives in this folder; no file of the main LacunAI code is modified.

## Run (from the root of the repository)

```bash
python -m pilot.run_pilot count tda               # sizes the PubMed query, no download
python -m pilot.run_pilot by-term tda             # per-term counts (to spot noisy terms)
python -m pilot.run_pilot count arom_catabolism
python -m pilot.run_pilot build tda               # a few minutes
python -m pilot.run_pilot build arom_catabolism   # longer; depends on its size
python -m pilot.run_pilot index tda               # local embedding, minutes
python -m pilot.run_pilot questions               # needs GROQ_API_KEY
python -m pilot.run_pilot questions --top-k 30 --tag _top30
python -m pilot.run_pilot gaps
python -m pilot.run_pilot gaps --microbial        # TDA records with a microbial context
python -m pilot.run_pilot export
python -m pilot.run_pilot fulltext                # open-access full text (Europe PMC)
python -m pilot.ft_index build                    # index: abstracts + full texts
python -m pilot.ft_index questions --top-k 10 --tag _ft
```

Same `.env` as the main app: `NCBI_EMAIL`, `NCBI_API_KEY`, `GROQ_API_KEY`.
Europe PMC needs no key.

## Design choices (fixed before running)

* The seven questions are in `questions.json` and were not edited after the first run.
* Gap analysis compares the TDA corpus (subset) with a wider corpus on bacterial
  catabolism of aromatics (reference). Records of the subset are removed from the
  reference. Terms: MeSH descriptors (only records with MeSH indexing; the share
  is reported) and enzyme names / EC numbers extracted from title + abstract.
* The main corpus is PubMed abstracts. Full text is added only for the articles
  that are open access in Europe PMC (Europe PMC REST API, no redistribution).

## Results (2 December 2026)

| Corpus | Records | Notes |
|---|---|---|
| TDA (PubMed, 1990-2026) | 336 records (329 with abstract) | 3 duplicate PMIDs found in the corpus |
| Reference: bacterial catabolism of aromatics | 2,382 | used only for gap analysis |
| TDA, microbial context | 42 records (39 unique PMIDs) | |
| Open-access full text (Europe PMC) | 5 of 39 | stored locally, not redistributed |

**Fixed questions (7), three set-ups** (`results/tda_rag_answers*.md`):

1. Abstracts only, top-10: the pathway of *P. capeferrum* TDA1 was not retrieved
   (questions on first steps, ring cleavage and growth were answered "not reported").
2. Abstracts only, top-30: no improvement; one answer invented pathway steps.
3. Abstracts plus the 5 full texts: the proposed gene candidates and intermediates of
   the upper pathway were retrieved, and growth of TDA1 on TDA as sole carbon and
   nitrogen source was reported correctly. Errors remain: proposed steps were
   sometimes reported as identified, ring cleavage was attributed to Rieske
   dioxygenases instead of the proposed extradiol dioxygenase, and one acronym was
   expanded wrongly. Every answer needs checking against the source.

The five full texts include the two papers that describe the TDA1 pathway, so this is
not a blind test.

**Gap analysis** (MeSH and enzyme-name frequencies, TDA vs reference). Descriptive only:
the reference is selected for catabolic vocabulary, and with 42 records only the absence
of "dioxygenase" (0 of 42 vs 11.8%) differs from chance.

## Limitations and next steps

- **Abstracts only.** PubMed provides titles and abstracts, not full text. The
  information needed to answer the pilot questions (genes, enzymes, intermediates,
  growth conditions of the TDA-degrading strains) is mostly in the results and
  methods sections, which abstracts do not contain. "Not reported in the supplied
  context" means "not stated in the abstracts retrieved", not "not known".
- **Full text covers a small fraction.** Without institutional access, only
  open-access articles with a PMCID can be retrieved legally and automatically from
  Europe PMC: 5 of the 39 unique TDA articles with a microbial context. The full
  text is stored locally and is not redistributed. In PATCH, full texts will be
  obtained through the host institution where licences allow.
- **Retrieval is the main limitation and the focus of the next step.** With a small
  embedding model (MiniLM-L6-v2, 256-token limit), long generic questions and a
  corpus dominated by toxicology and biomonitoring papers, relevant articles known to
  be in the corpus were not retrieved; increasing top-k from 10 to 30 did not solve
  it. Candidate improvements: larger or biomedical embedding models, re-ranking, and
  shorter, entity-based queries.
- **The gap analysis is descriptive.** See above.
- **Scope.** A proof of concept of the pipeline, run on a personal computer. It is not
  a benchmark of the ML ranking planned for Decision 1 of the project.

## What to commit

`pilot/results/` (answers, tables, PMID lists, summary) and the code.
Do **not** commit `corpora/`: PubMed abstracts and full texts can carry publisher
copyright, so, as in the main repository, the exact queries (`pilot_corpora.py`) are
shared and each user rebuilds the corpus under their own credentials.