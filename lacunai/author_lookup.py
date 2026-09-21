"""
author_lookup.py -- Author-aware hybrid retrieval for LacunAI
=================================================================
Problem: author names were never embedded into the FAISS index (by
design -- see index_manager.py's docstring on chunk_size=220 and the
token-budget reasoning). That means a question like "What has Rob Knight
published on OMVs?" gets no meaningful hits from vector search alone --
the model has no access to author names anywhere.

Two tempting fixes were rejected:
- Embedding authors into the indexed text would compete with the
  abstract for MiniLM's already-tight 256-token budget, diluting the
  scientific relevance of every ordinary (non-author) query -- the same
  truncation problem index_manager.py was built to avoid in the first
  place.
- Adding authors as metadata ALONE doesn't help either: metadata never
  participates in vector similarity scoring, so an author-name query
  still wouldn't retrieve that author's papers preferentially.

The actual fix: a HYBRID retriever. On every query, run the normal FAISS
vector search exactly as before (unchanged, zero quality impact on
ordinary scientific questions) AND separately check the raw query text
for an exact match against the corpus's own author names (a cheap
substring check, not a vector operation). Any matched author's articles
are pulled directly from the raw corpus JSON and appended to the
retrieved context -- never influencing, replacing, or diluting the
vector search's own results.

Author: Alberto Sánchez-Pascuala
"""

import json
import re
import unicodedata
from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import TextNode, NodeWithScore, QueryBundle

from lacunai.corpus_registry import get_corpus_config


def _norm(text: str) -> str:
    """
    Unicode NFC normalization -- defends against accented characters
    (e.g. "í" in "Gómez-Serrano") being encoded differently between the
    source data (parsed from PubMed's XML via Biopython) and however the
    user's browser/keyboard produces the same-looking character. Without
    this, a visually identical name can fail a plain substring/equality
    check because the underlying Unicode code points differ.
    """
    return unicodedata.normalize("NFC", text)


def _build_author_index(corpus_name: str) -> dict:
    """
    One-time scan of the raw corpus JSON: maps each author's LAST NAME
    (normalized, lowercased) to their articles (title, abstract, pmid,
    journal, year, fore_name). Matching on last name alone -- not
    "fore + last" as a single required string -- because real queries
    use many formats ("Gómez-Serrano M", "María Gómez-Serrano", just
    "Gómez-Serrano"), and requiring the exact full-name string missed
    all but the rarest exact match. Trade-off: very common surnames
    (e.g. "Wang", "Zhang" -- frequent in this corpus per the
    co-authorship network) can match multiple distinct people; accepted
    as a known limitation rather than building full author
    disambiguation.
    """
    config = get_corpus_config(corpus_name)
    with open(config["raw_json_path"], "r", encoding="utf-8") as f:
        articles = json.load(f)

    index = {}
    for art in articles:
        for a in art.get("authors", []):
            last = a.get("last_name", "").strip()
            fore = a.get("fore_name", "").strip()
            initials = a.get("initials", "").strip()
            if not last:
                continue
            key = _norm(last.lower())
            index.setdefault(key, []).append({
                "pmid": art.get("pmid", ""),
                "title": art.get("title", ""),
                "abstract": art.get("abstract", ""),
                "journal": art.get("journal", ""),
                "year": art.get("year", ""),
                "fore_name": fore,
                "initials": initials,
            })
    return index


def build_contribution_prompt(author_display: str, articles: list,
                               max_articles: int = 10, abstract_chars: int = 500) -> tuple:
    """
    Builds a (system, user) prompt pair for a THEMATIC SYNTHESIS about an
    author's body of work -- deliberately different from the deterministic
    bibliography table (app.py's bibliography bypass). This task inherently
    requires synthesis (identifying themes, type of work, contribution to
    the field), which can't be produced from metadata alone -- so it DOES
    go through the LLM, but with an explicit instruction that exhaustive
    per-paper citation isn't the goal here (2-4 representative PMIDs are
    enough), unlike the strict completeness demanded of the bibliography
    table.

    max_articles/abstract_chars cap the prompt size: Groq's free tier hit
    a real 413 error (8000 TPM limit, this request needed 19202) when
    sending all of a 14-publication author's FULL abstracts in one call.
    Capping to the most recent `max_articles` and truncating each
    abstract keeps this comfortably under budget while still giving the
    model enough real content for a meaningful synthesis.
    """
    def _year_key(a):
        try:
            return int(a["year"])
        except (ValueError, TypeError):
            return -1

    capped = sorted(articles, key=_year_key, reverse=True)[:max_articles]
    was_truncated = len(articles) > max_articles

    combined = "\n\n".join(
        f"[PMID: {a['pmid']} | {a['journal']} ({a['year']})] {a['title']}. "
        f"{a['abstract'][:abstract_chars]}"
        for a in capped
    )
    system = (
        "You are a research analyst characterizing a scientist's body of "
        "work based ONLY on the provided list of their publications "
        "(title + abstract for each). This is a THEMATIC SYNTHESIS task, "
        "not a bibliography listing -- you do not need to cite every "
        "single paper individually. Identify: (1) the main research "
        "themes/topics this person has worked on, (2) the type of work "
        "(e.g. mechanistic, methodological, translational/clinical, "
        "computational), and (3) their apparent contribution to the "
        "field based on these articles. Cite 2-4 representative PMIDs as "
        "illustrative examples, not an exhaustive per-paper breakdown. "
        "Base your answer only on the provided abstracts -- do not "
        "invent findings not supported by them."
    )
    if was_truncated:
        system += (
            f" IMPORTANT: only the {len(capped)} most recent of "
            f"{len(articles)} total indexed publications are included "
            "below, due to a technical constraint (API request-size "
            "limits on the underlying language model service) -- this "
            "is not a reflection of the author's actual output. Begin "
            "your answer by stating this plainly, in one sentence, "
            "framed purely as a technical/computational limitation."
        )

    total_count_note = (
        f" (showing the {len(capped)} most recent of {len(articles)} total)"
        if was_truncated else ""
    )
    user = (
        f"Characterize the research contributions of {author_display}, "
        f"based on these publications{total_count_note}:\n\n{combined}"
    )
    return system, user


class AuthorAwareRetriever(BaseRetriever):
    """
    Wraps an existing (vector) retriever, adding last-name author matches
    from the raw corpus as extra nodes -- purely additive, never
    modifying what the wrapped retriever itself returns.
    """

    def __init__(self, base_retriever, corpus_name: str, max_author_articles: int = 20):
        self._base_retriever = base_retriever
        self._author_index = _build_author_index(corpus_name)
        self._max_author_articles = max_author_articles
        super().__init__()

    def _extract_candidate_initial(self, q_original: str, start: int, end: int):
        """
        Looks right after the matched surname for PubMed's own citation
        style ("Gómez-Serrano M" or "Gómez-Serrano M."), and right before
        it for a natural first name ("María Gómez-Serrano"). Returns a
        (candidate_initial, consumed_token_span) tuple -- the second
        element is the (start, end) span of the first-name token itself
        when one was found (so the caller can mark it "claimed" and
        prevent it from separately matching an unrelated person's
        surname), or None if no first-name token was consumed.
        """
        after = q_original[end:end + 3]
        m_after = re.match(r"\s+([A-Za-z])\.?\b", after)
        if m_after:
            return m_after.group(1).upper(), None  # a trailing initial isn't a separate word to claim

        before = q_original[max(0, start - 30):start]
        m_before = re.search(r"([A-Za-zÀ-ÖØ-öø-ÿ]+)\s+$", before)
        if m_before:
            word = m_before.group(1)
            stopwords = {"has", "did", "does", "what", "by", "from", "about",
                         "on", "the", "a", "an", "of", "is", "are", "was"}
            if word.lower() not in stopwords:
                word_start = max(0, start - 30) + m_before.start(1)
                word_end = word_start + len(word)
                return word[0].upper(), (word_start, word_end)
        return None, None

    # Common short English function words that can coincidentally match a
    # real short surname in the corpus (e.g. "On", "He", "Hu", "In") --
    # without this, ordinary words like "on" in "published on EVs" match
    # an unrelated author every single time. Found via a real query
    # ("...published on EVs" falsely matching an author surnamed "On").
    _STOPWORDS = {
        "on", "in", "at", "is", "an", "he", "hu", "or", "as", "it", "to",
        "of", "by", "so", "no", "do", "if", "we", "us", "am", "be", "up",
        "the", "and", "but", "for", "with", "has", "have", "had", "did",
        "does", "what", "who", "when", "where", "how", "why", "about",
        "from", "this", "that", "these", "those", "was", "are", "were",
    }

    def match_authors(self, query_text: str) -> list:
        """
        Word-boundary last-name match, refined with first-initial
        disambiguation -- the same "Lastname, Initial" convention PubMed
        itself uses. Both sides are Unicode-normalized (see _norm) to
        avoid silent accented-character mismatches.

        Longest-match-wins on the surname itself (see docstring below the
        span-overlap logic) handles hyphenated names correctly. On top of
        that, if the query supplies a first initial (either "Lastname I"
        or "Name Lastname"), only that specific person's articles are
        kept -- otherwise ALL authors sharing that surname are returned,
        which is the residual risk for common surnames with no initial
        given (e.g. a bare "articles by Wang").

        The first-name token used to extract that initial is ALSO marked
        as "claimed" (see claimed_spans below) so it can't separately
        match as a completely different, unrelated person's surname --
        e.g. "María Gómez-Serrano" once correctly consumed "María" as the
        target person's own first name, that same word must not also
        independently match some other author literally surnamed "María".
        """
        q_original = _norm(query_text)
        q_lower = q_original.lower()
        candidates = []
        for last_name in self._author_index:
            if len(last_name) < 2:
                continue
            if last_name in self._STOPWORDS:
                continue  # common English word, not a real surname match here
            for m in re.finditer(r"\b" + re.escape(last_name) + r"\b", q_lower):
                candidates.append((m.start(), m.end(), last_name))

        candidates.sort(key=lambda c: (c[1] - c[0]), reverse=True)
        accepted = []  # (last_name, candidate_initial_or_None)
        claimed_spans = []
        for start, end, last_name in candidates:
            if any(start < ce and end > cs for cs, ce in claimed_spans):
                continue  # overlaps an already-accepted, longer match
            claimed_spans.append((start, end))
            initial, name_token_span = self._extract_candidate_initial(q_original, start, end)
            if name_token_span:
                claimed_spans.append(name_token_span)
            if not initial:
                # A bare match (no accompanying first name/initial) must
                # be capitalized in the ORIGINAL (non-lowercased) query
                # text to be accepted -- English proper nouns are
                # conventionally capitalized, while ordinary words used
                # as such ("kind", "work", "she", "field"...) are not.
                # Found via real queries where multiple common English
                # words each coincidentally matched a real but unrelated
                # surname in the corpus; a growing word-by-word blocklist
                # doesn't scale, but this single, general rule catches
                # the whole class at once.
                matched_text = q_original[start:end]
                if not matched_text[:1].isupper():
                    continue
            accepted.append((last_name, initial))

        matched_articles = []
        seen_pmids = set()
        for last_name, initial in accepted:
            pool = self._author_index[last_name]
            if initial:
                def _author_matches_initial(a):
                    if a["initials"]:
                        return a["initials"][0].upper() == initial
                    if a["fore_name"]:
                        return a["fore_name"][0].upper() == initial
                    return False
                filtered = [a for a in pool if _author_matches_initial(a)]
                pool = filtered if filtered else pool  # fall back if the guess didn't match anyone

            def _year_key(a):
                try:
                    return int(a["year"])
                except (ValueError, TypeError):
                    return -1  # unknown/malformed year sorts last

            pool = sorted(pool, key=_year_key, reverse=True)

            truncated = len(pool) > self._max_author_articles
            for i, art in enumerate(pool[: self._max_author_articles]):
                if art["pmid"] not in seen_pmids:
                    seen_pmids.add(art["pmid"])
                    entry = {**art, "matched_last_name": last_name}
                    if truncated and i == 0:
                        # Embedded in the article's own text (not a separate
                        # fake source node) so the LLM can see and mention it
                        # naturally, without adding a citation-less "PMID N/A"
                        # chip to the UI's source list.
                        entry["truncation_note"] = (
                            f"(Note: this author has more than "
                            f"{self._max_author_articles} indexed publications in "
                            f"this corpus; only the {self._max_author_articles} most "
                            f"recent are shown here for computational reasons.) "
                        )
                    matched_articles.append(entry)
        return matched_articles

    def _retrieve(self, query_bundle: QueryBundle) -> list:
        # Unchanged vector search -- exactly what ran before this class existed.
        vector_results = self._base_retriever.retrieve(query_bundle)

        author_articles = self.match_authors(query_bundle.query_str)
        if not author_articles:
            return vector_results

        existing_pmids = {r.node.metadata.get("pmid") for r in vector_results}
        extra_nodes = []
        for art in author_articles:
            if art["pmid"] in existing_pmids:
                continue
            # Critical: the author's name must be IN THE TEXT the LLM
            # actually reads, not just used behind the scenes for
            # matching. Without this line, the right paper was being
            # retrieved but the model had no visible way to attribute it
            # to the person asked about, and correctly (from its
            # perspective) said it couldn't find the information.
            first_part = art["fore_name"] or art["initials"]
            author_label = f"{first_part} {art['matched_last_name'].title()}".strip()
            note = art.get("truncation_note", "")
            # PMID/journal/year are included IN THE VISIBLE TEXT, not just
            # in metadata -- metadata is invisible to the LLM (it's only
            # used by app.py afterward to build the UI's citation chips).
            # Without this, the model has no real anchor tying a specific
            # PMID/journal to a specific title, and will confabulate a
            # plausible-looking pairing if asked to produce a structured
            # per-article table -- confirmed happening in practice.
            citation = f"[PMID: {art['pmid']} | {art['journal']} ({art['year']})]"
            text = f"[Author: {author_label}] {citation} {note}{art['title']}. {art['abstract']}"
            node = TextNode(
                text=text,
                metadata={"pmid": art["pmid"], "journal": art["journal"], "year": art["year"]},
            )
            # Fixed score: this is an exact author-name match, not a
            # similarity score, so it isn't comparable to the vector
            # results' distances -- it's simply included, not ranked
            # against them.
            extra_nodes.append(NodeWithScore(node=node, score=1.0))

        return vector_results + extra_nodes
