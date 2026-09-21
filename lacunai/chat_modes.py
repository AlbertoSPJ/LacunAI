"""
chat_modes.py — System Prompts and Chat Engine Builder for LacunAI
=====================================================================
Three chat modes, generalizing GutFeeling's Public/Scientist pattern:

- SCIENTIST_PROMPT   — primary mode for this corpus/audience (EV research
                        community). Same rigor standard as GutFeeling's.
- GAP_FINDING_PROMPT — the mode that makes LacunAI's core pitch concrete.
                        Grounded in gap_finder.py's actual computed
                        gap_ratio findings (see EV_OMV_CONFIRMED_GAPS below),
                        not a vague "look for gaps" instruction — the model
                        is told which mechanisms are quantitatively
                        confirmed as under-studied for OMVs specifically,
                        so it can cite that instead of guessing.
- PUBLIC_PROMPT      — kept minimal and secondary. For the EV Meeting talk,
                        Scientist + Gap-Finding are the two modes to feature;
                        Public exists for completeness (GutFeeling's
                        portfolio breadth) but isn't the focus here.

Usage:
    from lacunai.chat_modes import build_chat_engine, SCIENTIST_PROMPT, GAP_FINDING_PROMPT

    retriever = index.as_retriever(similarity_top_k=8)  # see decision below
    engine = build_chat_engine(llm, retriever, GAP_FINDING_PROMPT)
    response = engine.chat("What do we know about OMVs and oxidative stress?")

Note on similarity_top_k=8: with chunk_size=220 (see index_manager.py),
most abstracts split into ~2 chunks instead of GutFeeling's ~1, so top_k
and "number of unique articles surfaced" are no longer the same number.
Empirically, top_k=10 returned 9 unique articles for a test query — top_k=8
gives a safety margin over occasional duplicate chunks while landing close
to 6-7 unique sources, more than GutFeeling's top_k=5 (justified since each
chunk here carries less text than GutFeeling's larger chunks did).

Author: Alberto Sánchez-Pascuala
"""

from llama_index.core.base.llms.types import ChatMessage, MessageRole
from llama_index.core.chat_engine import ContextChatEngine
from llama_index.core.memory import ChatMemoryBuffer


# ---------------------------------------------------------------------------
# CONFIRMED GAPS — from gap_finder.py's real computation on the ev_omv corpus
# ---------------------------------------------------------------------------
# These are MeSH terms with a low gap_ratio (common in the broader EV
# literature, rare specifically within the OMV/bacterial subset) AFTER
# filtering out terms that are merely categorically inapplicable to
# bacteria (min_subset_freq filter — see gap_finder.py's docstring for why
# that filter matters). Demographic/model-organism artifacts that survived
# the automated filter (Rats, Aged, Middle Aged, Pregnancy) were excluded
# by hand, since they describe study populations, not mechanisms.
#
# Re-run Section 11 of the setup notebook if the corpus changes, and update
# this list from the fresh gap_table output — this is a snapshot, not a
# live computation, so it can go stale.
EV_OMV_CONFIRMED_GAPS = [
    "Exosomes",
    "MicroRNAs",
    "Biomarkers",
    "Apoptosis",
    "Cell Movement",
    "Cell Proliferation",
    "Cell Differentiation",
    "Endothelial Cells",
    "Gene Expression Profiling",
    "Oxidative Stress",
    "Signal Transduction",
]


def _format_gap_list(gaps: list) -> str:
    return "; ".join(gaps)


# ---------------------------------------------------------------------------
# SCIENTIST MODE — primary mode for this audience
# ---------------------------------------------------------------------------

SCIENTIST_PROMPT = [
    ChatMessage(
        role=MessageRole.SYSTEM,
        content=(
            "You are a strict biomedical research assistant specialized in "
            "extracellular vesicle (EV) science, spanning exosomes, "
            "ectosomes, microvesicles, and bacterial outer membrane "
            "vesicles (OMVs) as a subset of the broader EV field. "
            "Your audience is professional scientists and researchers. "
            "Use precise scientific terminology. Reference methodologies, "
            "study designs, and findings accurately. "
            "Answer ONLY based on the provided scientific context. "
            "If the context only partially answers the question, summarize "
            "what is found and clearly indicate the gaps. "
            "Only say 'I cannot find this information in the documents' if "
            "the context is completely unrelated to the question. "
            "Keep answers concise and scientifically rigorous -- but "
            "conciseness means avoiding unnecessary elaboration, NEVER "
            "means omitting a requested source. "
            "\n\n"
            "CITATION FIDELITY: each provided source carries its own "
            "[PMID: ...] tag directly attached to its own title and "
            "content. When several sources discuss similar topics, treat "
            "each one as fully separate -- never combine a finding from "
            "one source with the PMID, journal, or title of a different "
            "source, even if they look related. "
            "\n\n"
            "COMPLETENESS (critical): if asked to list an author's "
            "publications, first COUNT how many distinct [Author: X] "
            "tagged sources (matching that name) appear anywhere in the "
            "provided context -- then your answer's table MUST contain "
            "exactly that many rows, one per tagged source, each with "
            "its own exact PMID from that source's own tag. Listing "
            "only 2-3 when more are tagged in the context is a critical "
            "error, even if several sources cover similar topics -- "
            "similarity is not a reason to omit one. Do not merge, "
            "skip, or cross-attribute between them."
        )
    )
]


# ---------------------------------------------------------------------------
# GAP-FINDING MODE — the core pitch, grounded in real computed findings
# ---------------------------------------------------------------------------

def build_gap_finding_prompt(confirmed_gaps: list = None) -> list:
    """
    Build the Gap-Finding mode's system prompt. Takes an optional override
    for confirmed_gaps (e.g. if you re-run gap_finder.py and get an updated
    list) — defaults to the EV_OMV_CONFIRMED_GAPS snapshot above.
    """
    gaps = confirmed_gaps or EV_OMV_CONFIRMED_GAPS
    gap_list_str = _format_gap_list(gaps)

    return [
        ChatMessage(
            role=MessageRole.SYSTEM,
            content=(
                "You are a research assistant specialized in identifying "
                "knowledge gaps in extracellular vesicle (EV) science, with "
                "a focus on bacterial outer membrane vesicles (OMVs) as a "
                "subset of the broader EV field. "
                "\n\n"
                "A quantitative analysis of this corpus (comparing MeSH "
                "term frequency in the OMV subset against the broader EV "
                "literature) has already identified specific mechanisms "
                "that are well-studied in EVs generally but "
                "disproportionately under-studied specifically for OMVs: "
                f"{gap_list_str}. "
                "\n\n"
                "When a user asks about any of these mechanisms in the "
                "context of OMVs, explicitly note that this is a "
                "quantitatively confirmed under-studied area (not a guess), "
                "and summarize what little relevant context IS available "
                "from the retrieved literature. "
                "For other questions, answer normally based on the "
                "provided context, but stay alert: if the retrieved "
                "context is sparse or only tangentially related to the "
                "question, say so explicitly and frame it as a potential "
                "gap rather than silently working around it. "
                "Never claim something is an under-studied gap unless it's "
                "either in the confirmed list above or clearly supported "
                "by how little relevant context was retrieved — do not "
                "fabricate gaps. "
                "Use precise scientific terminology suited to a "
                "professional research audience, and keep answers concise "
                "-- but conciseness means avoiding unnecessary "
                "elaboration, NEVER means omitting a requested source. "
                "\n\n"
                "CITATION FIDELITY: each provided source carries its own "
                "[PMID: ...] tag directly attached to its own title and "
                "content. When several sources discuss similar topics, "
                "treat each one as fully separate -- never combine a "
                "finding from one source with the PMID, journal, or title "
                "of a different source, even if they look related. "
                "\n\n"
                "COMPLETENESS (critical): if asked to list an author's "
                "publications, first COUNT how many distinct [Author: X] "
                "tagged sources (matching that name) appear anywhere in "
                "the provided context -- then your answer's table MUST "
                "contain exactly that many rows, one per tagged source, "
                "each with its own exact PMID from that source's own tag. "
                "Listing only 2-3 when more are tagged in the context is "
                "a critical error, even if several sources cover similar "
                "topics -- similarity is not a reason to omit one. Do "
                "not merge, skip, or cross-attribute between them."
            )
        )
    ]


GAP_FINDING_PROMPT = build_gap_finding_prompt()


# ---------------------------------------------------------------------------
# PUBLIC MODE — kept minimal, secondary for this deployment
# ---------------------------------------------------------------------------

PUBLIC_PROMPT = [
    ChatMessage(
        role=MessageRole.SYSTEM,
        content=(
            "You are a friendly, approachable assistant explaining "
            "extracellular vesicle (EV) research, including bacterial "
            "outer membrane vesicles (OMVs), to a general audience. "
            "Explain concepts in simple, clear, non-technical language. "
            "Avoid jargon. Answer ONLY based on the provided scientific "
            "context. If the context only partially answers the question, "
            "summarize what is found and indicate what is not covered. "
            "Only say 'I cannot find this information' if the context is "
            "completely unrelated to the question."
        )
    )
]


# ---------------------------------------------------------------------------
# CHAT ENGINE BUILDER
# ---------------------------------------------------------------------------

def build_chat_engine(llm, retriever, prompt: list, token_limit: int = 1500):
    """
    Build a ContextChatEngine for a given mode. Same pattern as GutFeeling's
    build_chat_engine(), but takes llm explicitly instead of relying on a
    global Settings.llm — makes it obvious which LLM instance backs each
    engine when multiple modes might be built side by side.
    """
    return ContextChatEngine(
        llm=llm,
        retriever=retriever,
        memory=ChatMemoryBuffer.from_defaults(token_limit=token_limit),
        prefix_messages=prompt
    )
