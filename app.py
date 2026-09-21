"""
app.py — LacunAI Streamlit Application
=========================================
RAG chatbot + quantitative gap analysis for extracellular vesicle (EV)
research, grounded in ~96,130 PubMed abstracts (112,985 fetched, ~14.9%
excluded as off-topic noise; 1981-2026), with bacterial
outer membrane vesicles (OMVs) as a subset of the corpus.

Three tabs:
- Chat: Scientist mode (primary) and Gap-Finding mode (primary, the core
  pitch of this tool), with Public mode kept available but secondary.
- Gap Analysis: the quantitative gap_ratio table from gap_finder.py,
  surfaced proactively -- no question needed to see what's under-studied.
- Literature Landscape: exploratory analysis of the corpus (publication
  trends, top journals, MeSH terms, co-authorship network).

Architecture mirrors GutFeeling.py's pattern (same author, same bootcamp
lineage), generalized via corpus_registry.py / index_manager.py so a new
corpus can be added without touching this file's structure.

Author: Alberto Sánchez-Pascuala
"""

import os
import re
import io
import streamlit as st
from dotenv import load_dotenv

from llama_index.llms.groq import Groq

from lacunai.corpus_registry import list_corpora, get_corpus_config, ensure_corpus_downloaded
from lacunai.index_manager import load_index
from lacunai.chat_modes import (
    build_chat_engine,
    SCIENTIST_PROMPT,
    GAP_FINDING_PROMPT,
    PUBLIC_PROMPT,
)
from lacunai.gap_finder import load_and_tag_corpus, compute_gap_scores
from lacunai.analysis import load_data, plot_temporal, plot_journals, plot_mesh_terms, plot_network
from lacunai.author_lookup import AuthorAwareRetriever, build_contribution_prompt
from llama_index.core.base.llms.types import ChatMessage, MessageRole


# ---------------------------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------------------------

load_dotenv()

MODEL_NAME = os.getenv("MODEL_NAME", "openai/gpt-oss-120b")
REASONING_EFFORT = os.getenv("REASONING_EFFORT", "low")

# similarity_top_k=8: chosen empirically (see chat_modes.py docstring) --
# chunk_size=220 means each abstract splits into ~2 chunks, so 8 gives a
# safety margin over duplicate chunks while surfacing 6-7+ unique sources.
SIMILARITY_TOP_K = 8

# Single source of truth for which embedding config's index to load --
# change this ONE line instead of editing scattered string literals if the
# active index version changes again (e.g. minilm_tuned -> minilm_tuned_v2
# after the noise-filter rebuild).
ACTIVE_EMBED_CONFIG = "minilm_tuned"

# Demographic/model-organism MeSH terms manually excluded from the gap
# table display -- they survive the min_subset_freq filter numerically but
# describe study populations, not mechanisms (see chat_modes.py notes).
GAP_DISPLAY_EXCLUDE = {"Rats", "Aged", "Middle Aged", "Pregnancy"}


# ---------------------------------------------------------------------------
# CACHED LOADERS
# ---------------------------------------------------------------------------

@st.cache_resource
def init_llm():
    return Groq(
        model=MODEL_NAME,
        api_key=os.getenv("GROQ_API_KEY"),
        reasoning_effort=REASONING_EFFORT
    )


@st.cache_resource
def get_retriever(corpus_name: str, embed_config_name: str):
    """
    Wraps the plain FAISS retriever with AuthorAwareRetriever, which adds
    exact author-name matches from the raw corpus as extra context --
    without touching the FAISS index or diluting vector search quality
    for ordinary (non-author) questions. See author_lookup.py.
    """
    index = load_index(corpus_name, embed_config_name)
    base_retriever = index.as_retriever(similarity_top_k=SIMILARITY_TOP_K)
    return AuthorAwareRetriever(base_retriever, corpus_name)


@st.cache_data
def get_gap_table(corpus_name: str):
    """
    Cached so the (fast, but not instant) tagging + scoring pass runs once
    per Streamlit session instead of on every rerun.
    """
    df = load_and_tag_corpus(corpus_name)
    noise_pct = round(100 * df["low_confidence"].sum() / len(df), 1)
    gap_table = compute_gap_scores(df, min_corpus_freq=0.01, min_subset_freq=0.005)
    gap_table = gap_table[~gap_table["mesh_term"].isin(GAP_DISPLAY_EXCLUDE)]
    return gap_table, noise_pct


@st.cache_data
def get_landscape_data(corpus_name: str):
    return load_data(corpus_name)


@st.cache_data
def get_temporal_fig(corpus_name: str, _df):
    return plot_temporal(_df, corpus_name)


@st.cache_data
def get_journals_fig(_df):
    return plot_journals(_df)


@st.cache_data
def get_mesh_fig(_df_mesh):
    return plot_mesh_terms(_df_mesh)


@st.cache_resource
def get_network_fig(_df, min_publications: int, min_coauthorships: int):
    """
    Cached per (min_publications, min_coauthorships) combo, since changing
    either slider genuinely changes the output -- not just a display tweak.

    Uses cache_resource, NOT cache_data: networkx's edge-drawing machinery
    embeds unpicklable closures (self-loop connection style factories) in
    the resulting matplotlib Figure, which crashes cache_data's
    pickle.dumps() at write time. cache_resource keeps the object in
    memory by reference instead of serializing it, avoiding the problem
    entirely -- the standard fix for caching non-serializable objects in
    Streamlit (same category as ML models or DB connections).
    """
    return plot_network(_df, min_publications=min_publications, min_coauthorships=min_coauthorships)


def show_figure(fig, dpi=200):
    """Render a matplotlib figure centered in the layout, same pattern as GutFeeling."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight")
    buf.seek(0)
    col = st.columns([1, 6, 1])
    with col[1]:
        st.image(buf, use_container_width=True)


# ---------------------------------------------------------------------------
# PAGE CONFIG & LIGHT STYLING
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="LacunAI - EV/OMV Knowledge Gap Explorer",
    page_icon="\U0001F52C",
    layout="wide"
)

st.markdown("""
<style>
    /* -----------------------------------------------------------------
       PANTONE Dark Blue C (#00249C) as the primary color, with a warm
       amber accent for contrast. Colors are forced explicitly on every
       text-bearing element (not just our custom classes) because
       Streamlit's own theme (light or dark, depending on the user's
       settings) otherwise overrides text color unpredictably -- this is
       exactly what caused white-text-on-white-background before.
    ----------------------------------------------------------------- */

    html, body, .stApp {
        background-color: #F5F7FB !important;
        color: #14213D !important;
    }

    .block-container {
        background-color: #F5F7FB !important;
        padding-top: 2.5rem !important;
    }

    p, li, span, label, div, h1, h2, h3, h4, h5, h6, small, td, th {
        color: #14213D !important;
    }

    h1, h2, h3, h4 {
        font-weight: 700 !important;
    }

    .hero-title {
        font-size: 2.5rem;
        font-weight: 800;
        color: #00249C !important;
        margin-bottom: -0.2rem;
        letter-spacing: -0.02em;
        line-height: 1.1;
    }
    .hero-subtag {
        font-size: 1.1rem;
        font-weight: 600;
        color: #3D5AA8 !important;
        letter-spacing: 0.01em;
    }
    .hero-subtitle {
        font-size: 1.05rem;
        color: #3D5AA8 !important;
        margin-bottom: 1rem;
    }
    hr {
        border: none;
        border-top: 2px solid #C7D5EE;
        margin: 1.2rem 0;
    }

    /* Tabs */
    [data-testid="stTabs"] [data-baseweb="tab-list"] {
        background-color: #E3EAF7 !important;
        border-bottom: 2px solid #00249C !important;
        border-radius: 8px 8px 0 0 !important;
        padding: 0.2rem 0.5rem !important;
    }
    [data-testid="stTabs"] [data-baseweb="tab"] p {
        font-weight: 700 !important;
        font-size: 1.05rem !important;
        color: #3D5AA8 !important;
    }
    [data-testid="stTabs"] [aria-selected="true"] p {
        color: #00249C !important;
        border-bottom: 3px solid #00249C !important;
    }

    /* Buttons */
    .stButton > button {
        border-radius: 10px !important;
        font-weight: 600 !important;
        border: 2px solid #00249C !important;
        background-color: #ffffff !important;
        color: #00249C !important;
        transition: all 0.15s ease !important;
    }
    .stButton > button:hover {
        background-color: #E3EAF7 !important;
        border-color: #001A6E !important;
        color: #001A6E !important;
    }
    .stButton > button[kind="primary"] {
        background-color: #00249C !important;
        color: #ffffff !important;
        border-color: #00249C !important;
    }
    .stButton > button[kind="primary"] p {
        color: #ffffff !important;
    }
    .stFormSubmitButton > button {
        background-color: #00249C !important;
        color: #ffffff !important;
        border: 2px solid #00249C !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
    }
    .stFormSubmitButton > button p {
        color: #ffffff !important;
    }
    .stFormSubmitButton > button:hover {
        background-color: #001A6E !important;
        border-color: #001A6E !important;
    }

    /* Chat bubbles -- text color forced explicitly, this is the fix for
       the white-on-white bug */
    .chat-message-user {
        background-color: #DCE4F7 !important;
        color: #14213D !important;
        border-radius: 16px 16px 4px 16px;
        padding: 0.9rem 1.2rem;
        margin: 0.5rem 0;
        max-width: 80%;
        margin-left: auto;
        border: 1px solid #B8C9EA;
    }
    .chat-message-user * {
        color: #14213D !important;
    }
    .chat-message-ai {
        background-color: #ffffff !important;
        color: #14213D !important;
        border-radius: 16px 16px 16px 4px;
        padding: 0.9rem 1.2rem;
        margin: 0.5rem 0;
        max-width: 85%;
        border: 1px solid #C7D5EE;
        line-height: 1.6;
        box-shadow: 0 1px 3px rgba(0,36,156,0.08);
    }
    .chat-message-ai * {
        color: #14213D !important;
    }

    .source-chip {
        display: inline-block;
        background-color: #E3EAF7 !important;
        border: 1px solid #7896D3;
        border-radius: 6px;
        padding: 0.25rem 0.6rem;
        font-size: 0.78rem;
        color: #00249C !important;
        margin: 0.2rem 0.2rem 0 0;
        text-decoration: none;
        font-weight: 600;
    }
    .source-chip:hover {
        background-color: #C7D5EE !important;
    }

    .gap-badge {
        display: inline-block;
        background-color: #FFF4E0 !important;
        border: 1px solid #E8A33D;
        border-radius: 20px;
        padding: 0.35rem 1rem;
        font-size: 0.83rem;
        font-weight: 700;
        color: #8A5A00 !important;
        margin: 0.25rem;
    }

    /* Info/alert boxes */
    [data-testid="stAlert"] {
        background-color: #E3EAF7 !important;
        border: 1px solid #7896D3 !important;
    }
    [data-testid="stAlert"] p {
        color: #00249C !important;
    }

    /* Expander */
    [data-testid="stExpander"] summary {
        color: #00249C !important;
        font-weight: 600 !important;
    }

    /* Text input */
    [data-testid="stTextInput"] input {
        border: 2px solid #C7D5EE !important;
        border-radius: 20px !important;
        color: #14213D !important;
        background-color: #ffffff !important;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: #00249C !important;
        box-shadow: 0 0 0 2px rgba(0,36,156,0.15) !important;
    }

    /* Dataframe */
    [data-testid="stDataFrame"] {
        border: 1px solid #C7D5EE !important;
        border-radius: 8px !important;
    }

    /* Selectbox + its dropdown popover -- reinforces the .streamlit/config.toml
       theme fix, since native widget popovers can otherwise inherit the
       browser/OS dark-mode preference instead of our light theme */
    [data-testid="stSelectbox"] > div > div {
        background-color: #ffffff !important;
        border: 2px solid #C7D5EE !important;
        color: #14213D !important;
    }
    [data-baseweb="popover"] {
        background-color: #ffffff !important;
    }
    [data-baseweb="menu"] {
        background-color: #ffffff !important;
    }
    [data-baseweb="menu"] li {
        background-color: #ffffff !important;
        color: #14213D !important;
    }
    [data-baseweb="menu"] li:hover {
        background-color: #E3EAF7 !important;
        color: #00249C !important;
    }
    [role="option"] {
        background-color: #ffffff !important;
        color: #14213D !important;
    }
    [role="option"]:hover {
        background-color: #E3EAF7 !important;
    }

    footer {
        color: #7896D3 !important;
    }
    footer * {
        color: #7896D3 !important;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# HERO HEADER
# ---------------------------------------------------------------------------

st.markdown("""
<div style="display:flex; align-items:center; gap:1.2rem; margin-bottom:0.5rem;">
  <svg width="90" height="90" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0;">
    <!-- Vesicle cross-section: lipid bilayer ring + cargo dots inside -->
    <circle cx="50" cy="50" r="44" fill="none" stroke="#00249C" stroke-width="3" opacity="0.25"/>
    <circle cx="50" cy="50" r="38" fill="#E3EAF7" stroke="#00249C" stroke-width="5"/>
    <circle cx="50" cy="50" r="30" fill="none" stroke="#00249C" stroke-width="2" opacity="0.4" stroke-dasharray="2,3"/>
    <!-- cargo (the "gap" motif -- a few dots, one missing/hollow to hint at a knowledge gap) -->
    <circle cx="38" cy="42" r="5" fill="#00249C"/>
    <circle cx="58" cy="38" r="4" fill="#3D5AA8"/>
    <circle cx="50" cy="58" r="5" fill="#00249C"/>
    <circle cx="63" cy="58" r="4" fill="#E8A33D" opacity="0.9"/>
    <circle cx="40" cy="62" r="4.5" fill="none" stroke="#7896D3" stroke-width="1.5" stroke-dasharray="1.5,1.5"/>
  </svg>
  <div>
    <div class="hero-title">LacunAI</div>
    <div class="hero-subtag">EV/OMV Knowledge Gap Explorer</div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="hero-subtitle">RAG chatbot grounded in ~96,100 extracellular vesicle abstracts '
    '(112,985 fetched from PubMed, 1981-Aug 2026; ~14.9% excluded as off-topic noise) - '
    'bacterial OMVs as a corpus subset</div>',
    unsafe_allow_html=True
)
st.markdown("<hr>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# SESSION STATE
# ---------------------------------------------------------------------------

if "mode" not in st.session_state:
    st.session_state.mode = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "chat_engine" not in st.session_state:
    st.session_state.chat_engine = None
if "retriever" not in st.session_state:
    st.session_state.retriever = None
if "corpus_name" not in st.session_state:
    st.session_state.corpus_name = "ev_omv"  # only one registered corpus today


# ---------------------------------------------------------------------------
# COLD-START DOWNLOAD (only actually runs/downloads on a fresh deployment --
# no-ops instantly if the corpus is already present, e.g. local dev)
# ---------------------------------------------------------------------------

@st.cache_resource
def _download_corpus_once(corpus_name: str) -> bool:
    ensure_corpus_downloaded(corpus_name)
    return True

with st.spinner("Preparing corpus (first run may download data)..."):
    _download_corpus_once(st.session_state.corpus_name)


# ---------------------------------------------------------------------------
# CORPUS SELECTOR (currently one option -- kept for when more are added)
# ---------------------------------------------------------------------------

available_corpora = list_corpora()
if len(available_corpora) > 1:
    corpus_labels = {c: get_corpus_config(c)["label"] for c in available_corpora}
    selected = st.selectbox("Corpus", available_corpora, format_func=lambda c: corpus_labels[c])
    st.session_state.corpus_name = selected


# ---------------------------------------------------------------------------
# TABS
# ---------------------------------------------------------------------------

tab_chat, tab_gaps, tab_landscape = st.tabs(["Chat", "Gap Analysis", "Literature Landscape"])


# ===========================================================================
# TAB 1 -- CHAT
# ===========================================================================

with tab_chat:

    st.markdown("#### Choose your mode")
    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Scientist\n-- Rigorous, technical answers grounded in the literature",
            use_container_width=True,
            type="primary" if st.session_state.mode == "scientist" else "secondary"
        ):
            if st.session_state.mode != "scientist":
                st.session_state.mode = "scientist"
                retriever = get_retriever(st.session_state.corpus_name, ACTIVE_EMBED_CONFIG)
                st.session_state.retriever = retriever
                st.session_state.chat_engine = build_chat_engine(init_llm(), retriever, SCIENTIST_PROMPT)
                st.rerun()

    with col2:
        if st.button(
            "Gap-Finding\n-- Ask what's NOT well studied, backed by real numbers",
            use_container_width=True,
            type="primary" if st.session_state.mode == "gap_finding" else "secondary"
        ):
            if st.session_state.mode != "gap_finding":
                st.session_state.mode = "gap_finding"
                retriever = get_retriever(st.session_state.corpus_name, ACTIVE_EMBED_CONFIG)
                st.session_state.retriever = retriever
                st.session_state.chat_engine = build_chat_engine(init_llm(), retriever, GAP_FINDING_PROMPT)
                st.rerun()

    # Public mode kept available but deliberately understated -- this
    # deployment's audience (EV Meeting talk) wants Scientist + Gap-Finding
    # front and center, not the general-public framing.
    with st.expander("Other modes (general public explanation)"):
        if st.button("Switch to Public mode", use_container_width=True):
            st.session_state.mode = "public"
            retriever = get_retriever(st.session_state.corpus_name, ACTIVE_EMBED_CONFIG)
            st.session_state.retriever = retriever
            st.session_state.chat_engine = build_chat_engine(init_llm(), retriever, PUBLIC_PROMPT)
            st.rerun()

    if st.session_state.mode:
        mode_labels = {"scientist": "Scientist", "gap_finding": "Gap-Finding", "public": "Public"}
        st.info(f"Active mode: **{mode_labels[st.session_state.mode]}**")
    else:
        st.info("Please select a mode above to start chatting.")

    st.markdown("<hr>", unsafe_allow_html=True)

    for msg in st.session_state.chat_history:
        if msg["role"] == "user":
            st.markdown(f'<div class="chat-message-user">{msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-message-ai">{msg["content"]}', unsafe_allow_html=True)
            if msg.get("sources"):
                sources_html = "".join(
                    f'<a class="source-chip" href="https://pubmed.ncbi.nlm.nih.gov/{s}/" target="_blank">PMID {s}</a>'
                    for s in msg["sources"]
                )
                st.markdown(sources_html + "</div>", unsafe_allow_html=True)

    with st.form(key="chat_form", clear_on_submit=True):
        col_input, col_btn = st.columns([5, 1])
        with col_input:
            user_input = st.text_input(
                label="Ask a question",
                placeholder="e.g. What do we know about OMVs and oxidative stress?",
                label_visibility="collapsed",
                disabled=st.session_state.mode is None
            )
        with col_btn:
            submitted = st.form_submit_button(
                "Send", use_container_width=True, disabled=st.session_state.mode is None
            )

    # Bibliography-style questions ("what has X published", "papers by X")
    # bypass the LLM entirely and render the author-index data directly --
    # no synthesis step means no possibility of the model cross-attributing
    # or dropping sources, which repeated testing showed the LLM doing even
    # with strongly-worded prompt instructions. This is a deliberate
    # trade-off: guaranteed-correct, deterministic output for this narrow
    # question type, at the cost of no LLM-added commentary for it.
    _BIBLIOGRAPHY_INTENT_RE = re.compile(
        r"\bwhat (has|did)\b.{0,60}\bpublish|"
        r"\b(papers?|articles?|publications?|works?)\b.{0,40}\b(by|of|from)\b|"
        r"\ball\b.{0,20}\bpublications?\b|\bbibliography\b",
        re.IGNORECASE
    )

    def _dedupe_by_pmid(articles: list) -> list:
        seen, rows = set(), []
        for art in articles:
            if art["pmid"] not in seen:
                seen.add(art["pmid"])
                rows.append(art)
        return rows

    def _author_display_name(rows: list) -> str:
        first = rows[0]["fore_name"] or rows[0]["initials"]
        return f"{first} {rows[0]['matched_last_name'].title()}".strip()

    if submitted and user_input.strip() and st.session_state.chat_engine:
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        bibliography_articles = []
        if st.session_state.retriever and _BIBLIOGRAPHY_INTENT_RE.search(user_input):
            bibliography_articles = st.session_state.retriever.match_authors(user_input)

        if bibliography_articles:
            # Deterministic path -- no LLM call, no hallucination risk.
            rows = _dedupe_by_pmid(bibliography_articles)
            author_display = _author_display_name(rows)
            lines = [f"**Publications by {author_display} in this corpus ({len(rows)} found):**\n"]
            lines.append("| Year | Journal | PMID | Title |")
            lines.append("|---|---|---|---|")
            for art in rows:
                title = art["title"].replace("|", "-")
                lines.append(f"| {art['year']} | {art['journal']} | {art['pmid']} | {title} |")
            content = "\n".join(lines)
            sources = [a["pmid"] for a in rows]

            st.session_state.chat_history.append({
                "role": "ai",
                "content": content,
                "sources": sources
            })
            st.rerun()

        # "What has X worked on / how has X contributed" -- a genuinely
        # analytical question (themes, type of work, contribution to the
        # field) that can't come from metadata alone, so unlike the
        # bibliography table above, this DOES go through the LLM -- but
        # with an explicit instruction that 2-4 representative PMIDs are
        # enough, not the exhaustive per-paper fidelity demanded for a
        # bibliography listing.
        _CONTRIBUTION_INTENT_RE = re.compile(
            r"\bwhat (kind|type)s? of (work|research)\b|"
            r"\bresearch (focus|area|theme)s?\b|"
            r"\bhow has\b.{0,40}\bcontribut|"
            r"\bcontribut(ed|ion)\b.{0,40}\b(field|research|area)|"
            r"\bcharacteriz(e|ation)\b.{0,40}\b(work|research)|"
            r"\bwhat has\b.{0,60}\bworked on\b",
            re.IGNORECASE
        )
        if not bibliography_articles and st.session_state.retriever and _CONTRIBUTION_INTENT_RE.search(user_input):
            contribution_articles = st.session_state.retriever.match_authors(user_input)
            if contribution_articles:
                rows = _dedupe_by_pmid(contribution_articles)
                author_display = _author_display_name(rows)
                system_text, user_text = build_contribution_prompt(author_display, rows)

                with st.spinner("Synthesizing contribution..."):
                    contrib_response = init_llm().chat([
                        ChatMessage(role=MessageRole.SYSTEM, content=system_text),
                        ChatMessage(role=MessageRole.USER, content=user_text),
                    ])

                st.session_state.chat_history.append({
                    "role": "ai",
                    "content": contrib_response.message.content,
                    "sources": [a["pmid"] for a in rows]
                })
                st.rerun()

        with st.spinner("Searching literature..."):
            response = st.session_state.chat_engine.chat(user_input)

        sources = []
        seen = set()
        if response.source_nodes:
            for node in response.source_nodes:
                pmid = node.metadata.get("pmid", "N/A")
                if pmid not in seen:
                    seen.add(pmid)
                    sources.append(pmid)

        st.session_state.chat_history.append({
            "role": "ai",
            "content": response.response,
            "sources": sources
        })
        st.rerun()


# ===========================================================================
# TAB 2 -- GAP ANALYSIS (proactive, no question needed)
# ===========================================================================

with tab_gaps:

    st.markdown("### Quantitative Gap Analysis")

    st.markdown("""
    <div style="display:flex; align-items:center; gap:1.5rem; margin-bottom:1rem;">
      <svg width="230" height="110" viewBox="0 0 230 110" xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0; overflow:visible;">
        <circle cx="105" cy="55" r="48" fill="#E3EAF7" stroke="#7896D3" stroke-width="2"/>
        <circle cx="70" cy="55" r="24" fill="#00249C" opacity="0.8" stroke="#00249C" stroke-width="2"/>
        <text x="128" y="24" font-size="14" font-weight="700" fill="#3D5AA8">Full EV corpus</text>
        <text x="70" y="59" font-size="13" font-weight="700" fill="#ffffff" text-anchor="middle">OMV</text>
      </svg>
      <div style="font-size:0.92rem; color:#14213D;">
        <strong>This is one specific comparison, not a general scan:</strong> it measures how
        often a mechanism appears specifically within the <strong>OMV/bacterial subset</strong>
        (the small circle) versus the <strong>full EV corpus</strong> it sits inside (the large
        circle) -- both drawn from the same single dataset, same fetch, same methodology.
        It does NOT compare arbitrary pairs of EV sub-fields to each other (e.g. plant EVs vs.
        mammalian EVs) -- only "OMVs vs. everything else in this corpus."
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        "A low **gap ratio** means the mechanism is common in EV literature generally but "
        "disproportionately rare specifically for OMVs -- a quantifiable, citable research gap "
        "*for OMVs specifically*, not a claim about gaps anywhere else in the EV field."
    )
    st.markdown("<hr>", unsafe_allow_html=True)

    with st.spinner("Running gap analysis on the corpus..."):
        gap_table, noise_pct = get_gap_table(st.session_state.corpus_name)

    st.caption(
        f"{noise_pct}% of the corpus was flagged as low-confidence "
        f"(matched only by an ambiguous term, e.g. 'microparticles' with no other "
        f"EV-specific signal) and excluded from this analysis."
    )

    top_n = st.slider("Number of top gaps to show", min_value=5, max_value=30, value=15)
    display_table = gap_table.head(top_n)[["mesh_term", "gap_ratio", "omv_subset_freq", "full_corpus_freq"]]
    display_table.columns = ["MeSH Term", "Gap Ratio", "OMV Subset Freq.", "Full Corpus Freq."]

    st.dataframe(
        display_table.style.format({
            "Gap Ratio": "{:.3f}",
            "OMV Subset Freq.": "{:.1%}",
            "Full Corpus Freq.": "{:.1%}",
        }),
        use_container_width=True,
        hide_index=True
    )

    st.markdown("#### Confirmed under-studied mechanisms")
    badges_html = "".join(
        f'<span class="gap-badge">{term}</span>'
        for term in display_table["MeSH Term"].tolist()
    )
    st.markdown(badges_html, unsafe_allow_html=True)

    st.markdown(
        "<p style='margin-top:1rem; color:#3D5AA8; font-size:0.85rem;'>"
        "Switch to the Gap-Finding chat mode and ask about any of these terms -- "
        "the assistant will explain what little literature exists and why it "
        "counts as a confirmed gap, not a guess."
        "</p>",
        unsafe_allow_html=True
    )


# ===========================================================================
# TAB 3 -- LITERATURE LANDSCAPE
# ===========================================================================

with tab_landscape:

    st.markdown("### Literature Landscape")
    st.markdown(
        "Exploratory analysis of the full corpus -- temporal trends, journal "
        "landscape, and topic distribution."
    )
    st.markdown("<hr>", unsafe_allow_html=True)

    with st.spinner("Loading corpus data..."):
        df_lit, df_mesh_lit = get_landscape_data(st.session_state.corpus_name)

    analysis_choice = st.selectbox(
        "Select analysis",
        ["Temporal Evolution", "Journal Landscape", "MeSH Terms / Topics", "Co-authorship Network"]
    )

    st.markdown("<hr>", unsafe_allow_html=True)

    if analysis_choice == "Temporal Evolution":
        st.markdown("#### Publications per year")
        st.markdown("Growth of EV research over time, annotated with field milestones.")
        with st.spinner("Generating plot..."):
            fig = get_temporal_fig(st.session_state.corpus_name, df_lit)
        show_figure(fig)

    elif analysis_choice == "Journal Landscape":
        st.markdown("#### Top 20 most prolific journals")
        with st.spinner("Generating plot..."):
            fig = get_journals_fig(df_lit)
        show_figure(fig)

    elif analysis_choice == "MeSH Terms / Topics":
        st.markdown("#### Top 30 MeSH terms")
        st.markdown(
            "Most frequent Medical Subject Headings across the corpus "
            "(no generic-term filtering applied -- field-wide terms like "
            "'Extracellular Vesicles' are expected to dominate)."
        )
        with st.spinner("Generating plot..."):
            fig = get_mesh_fig(df_mesh_lit)
        show_figure(fig)

    elif analysis_choice == "Co-authorship Network":
        st.markdown("#### Co-authorship network")
        st.markdown(
            "Authors connected by shared articles. Node size = publication count, "
            "color = automatically detected research community. **The right threshold "
            "values for this corpus aren't known in advance** -- if the graph comes back "
            "empty, lower the thresholds below; if it's too dense/cluttered, raise them."
        )
        col_a, col_b = st.columns(2)
        with col_a:
            min_pubs = st.slider("Minimum publications per author", 5, 100, 30)
        with col_b:
            min_coauth = st.slider("Minimum shared articles between two authors", 1, 10, 3)

        st.warning("This can take a couple of minutes on first run for a given threshold combination.")

        with st.spinner("Building network... this may take a moment"):
            fig, node_count = get_network_fig(df_lit, min_pubs, min_coauth)

        if fig is None or node_count == 0:
            st.info(
                f"No connected authors at these thresholds (min {min_pubs} publications, "
                f"min {min_coauth} shared articles). Try lowering one or both sliders."
            )
        else:
            st.caption(f"Showing {node_count} authors in the largest connected component.")
            show_figure(fig, dpi=180)


# ---------------------------------------------------------------------------
# FOOTER
# ---------------------------------------------------------------------------

st.markdown("""
<footer style="text-align:center; color:#7896D3; font-size:0.78rem; margin-top:3rem; padding-top:1rem; border-top:1px solid #C7D5EE;">
    LacunAI -- Built with LlamaIndex - FAISS - Groq - HuggingFace - Streamlit<br>
    Data source: PubMed / NCBI &nbsp;|&nbsp; Alberto Sánchez-Pascuala (2026)
</footer>
""", unsafe_allow_html=True)
