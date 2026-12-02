# 🔬 LacunAI — EV/OMV Knowledge Gap Explorer

A RAG chatbot and quantitative gap-analysis tool for extracellular vesicle
(EV) research, grounded in 112,985 PubMed abstracts (1981–Aug 2026), with
bacterial outer membrane vesicles (OMVs) as a subset of the corpus. Built
as a follow-on project from [GutFeeling](https://github.com/AlbertoSPJ/GutFeeling),
generalizing the same RAG architecture to a new domain and adding a
quantitative knowledge-gap detection layer.

Presented at the D-A-CH EV Meeting 2026 (Uniklinikum Erlangen).

The same pipeline has also been applied to a second topic, the microbial degradation
of a polyurethane-derived aromatic amine: see the [PATCH pilot](pilot/README.md).

---

## 🌿 Live Demo

👉 **[Launch LacunAI](https://huggingface.co/spaces/AlbertoSPJ/LacunAI)**

---

## 📌 Features

- **RAG Chatbot** — Scientist and Gap-Finding modes, grounded in ~96,100
  EV abstracts (112,985 fetched, ~14.9% excluded as off-topic noise)
- **Quantitative Gap Analysis** — compares MeSH term frequency between the
  OMV/bacterial subset and the broader EV corpus, surfacing mechanisms
  that are well-studied in EVs generally but under-studied specifically
  for OMVs — a citable, data-backed finding, not a guess
- **Literature Landscape** — publications-per-year trends (with EV field
  milestones), top journals, top MeSH terms, and a co-authorship network
  with adjustable community-detection thresholds
- **Source citations** — every chat answer links to the original PubMed
  articles
- **Author insight** — ask "What has \<author\> published?" for a
  deterministic, guaranteed-correct bibliography table (no LLM synthesis
  involved), or "What kind of work has \<author\> done?" for an
  LLM-generated thematic characterization of their research focus

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| LLM | `openai/gpt-oss-120b` via Groq API |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2 |
| Vector index | FAISS (`llama-index-vector-stores-faiss`) |
| RAG Framework | LlamaIndex |
| Frontend | Streamlit |
| Data | PubMed / NCBI Entrez API |
| Visualization | Matplotlib, Seaborn, NetworkX |

---

## 🗂️ Project Structure
```
lacunai/
├── app.py                        # Main Streamlit app
├── requirements.txt               # Production dependencies (Space deploy)
├── Dockerfile                     # Space container definition
├── .streamlit/config.toml         # Forces a consistent light theme
├── lacunai/
│   ├── corpus_registry.py         # Swappable corpus registry + HF Hub download
│   ├── corpus_builder.py          # PubMed fetch (resumable, date-range split)
│   ├── index_manager.py           # FAISS vector index build/load
│   ├── gap_finder.py              # Term tagging + quantitative gap scoring
│   ├── author_lookup.py            # Author-aware hybrid retrieval + contribution synthesis
│   ├── chat_modes.py               # System prompts + chat engine builder
│   └── analysis.py                 # Literature Landscape visualizations
└── corpora/                        # gitignored — downloaded from HF Hub
```

---

## ⚙️ Installation

**1. Clone the repository**
```bash
git clone https://github.com/AlbertoSPJ/LacunAI.git
cd LacunAI
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Set up your API keys**

Create a `.env` file in the project root:
```
GROQ_API_KEY=your_groq_api_key_here
NCBI_EMAIL=your_email@example.com
NCBI_API_KEY=your_ncbi_api_key_here
MODEL_NAME=openai/gpt-oss-120b
REASONING_EFFORT=low
```
`NCBI_EMAIL`/`NCBI_API_KEY` are free — get one at
[ncbi.nlm.nih.gov/account](https://www.ncbi.nlm.nih.gov/account/).

**4. Build your own corpus and index**

This repo does **not** ship the corpus or the prebuilt FAISS index — PubMed
abstracts may carry publisher copyright, so rather than redistributing a
pre-fetched copy, the intended path is that each user fetches their own
copy directly from NCBI under their own credentials, using the exact
documented query (see `lacunai/corpus_registry.py`'s `CORPUS_REGISTRY`).
This is also the standard reproducibility pattern for this kind of
bioinformatics tool: the query is public and exact, so anyone can rebuild
an identical corpus independently.

```bash
# Fetch the corpus from PubMed (resumable, several hours due to NCBI
# rate limits, not a manual-effort issue, just an API-speed one)
python -m lacunai.corpus_builder --corpus-name ev_omv

# Build the FAISS index (local compute, much faster)
python -c "from lacunai.index_manager import build_index; build_index('ev_omv', 'minilm_tuned')"
```

**5. Run the app**
```bash
streamlit run app.py
```

**Note on the live demo Space:** the deployed
[Space](https://huggingface.co/spaces/AlbertoSPJ/LacunAI) uses a
different, internal-only mechanism — it downloads a prebuilt copy from a
*private* HuggingFace Hub dataset on cold start
(`corpus_registry.ensure_corpus_downloaded()`), gated behind the author's
own `HF_TOKEN_READ` secret. That path exists so the Space can start in
seconds instead of running an hours-long fetch on every cold start — it
is not meant as the general installation path, and won't work for a
third party without access to that private dataset. If you're extending
this repo for your own use, build your own corpus via step 4 above
instead.

---

## 📊 Data

- **Source:** PubMed / NCBI Entrez API
- **Coverage:** 112,985 articles fetched · 1981–Aug 2026 · 23 search terms
  spanning EV nomenclature (exosomes, ectosomes, microvesicles, OMVs, etc.)
- **Noise filtering:** ~14.9% excluded (materials-science/drug-delivery
  papers matched only via the ambiguous term "microparticles"), with a
  context-based rescue for genuine historical EV synonyms ("platelet
  microparticles", "circulating microparticles" — pre-ISEV hematology
  terminology)
- **Reproducibility, not redistribution:** the exact PubMed query is
  documented in `lacunai/corpus_registry.py` rather than shipping a copy
  of the fetched abstracts in this repo — PubMed abstracts can carry
  publisher copyright, so each user is expected to fetch their own copy
  under their own NCBI credentials (free), not receive a redistributed
  one from this project.

---

## 🧠 Architecture
```
User query
    │
    ▼
HuggingFace Embeddings (MiniLM-L6-v2)
    │
    ▼
FAISS Vector Index (LlamaIndex) ──► Top 8 relevant abstracts
    │
    ▼
openai/gpt-oss-120b (Groq) + Mode Prompt (Scientist / Gap-Finding / Public)
    │
    ▼
Answer + PubMed source links
```

The Gap-Finding mode's system prompt is grounded in `gap_finder.py`'s
actual computed `gap_ratio` findings (see `chat_modes.EV_OMV_CONFIRMED_GAPS`)
— the model cites specific, quantitatively confirmed under-studied
mechanisms rather than guessing.

`author_lookup.py` adds a hybrid retrieval layer on top of the FAISS
search: author names were never embedded into the vector index (they'd
compete with the abstract for the embedding model's tight token budget),
so a separate, cheap text match against the raw corpus's own author
names runs alongside every query, appending that author's articles to
the retrieved context when one is mentioned. Author-name matching went
through several rounds of hardening against real false positives —
ordinary English words that happened to coincide with a real surname in
the corpus (see the module's own comments for specifics) — settling on a
general rule: an unaccompanied surname match must be capitalized in the
original query to be accepted, since English proper nouns conventionally
are and ordinary words used as such aren't.

---

## 👤 Author

**Alberto Sánchez-Pascuala**
PhD in Microbiology · Data Scientist

[LinkedIn](https://linkedin.com/in/alberto-sanchez-pascuala-jerez) · [GitHub](https://github.com/AlbertoSPJ)

---

## 📄 License

© 2026 Alberto Sánchez-Pascuala. All rights reserved.
Contact the author for permissions.
