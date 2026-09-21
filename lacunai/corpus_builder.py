"""
corpus_builder.py — Generic PubMed Corpus Builder
===================================================
Generalizes GutFeeling's 01_pubmed_fetch.py + 02_prepare_rag_jsonl.py into a
single script that builds a corpus for ANY entry in corpus_registry.py,
instead of one hardcoded to gut microbiota.

This is the piece that Phase 2 (automated query generation) will eventually
call programmatically with a generated query — everything else about this
script stays the same, since it already takes the query as a parameter.

Usage:
    # Cheap: just check how many articles the query would return, per year.
    # No metadata is downloaded. Use this BEFORE committing to a full fetch.
    $ python -m lacunai.corpus_builder --corpus-name ev_omv --count-only

    # Full fetch + JSONL conversion for a registered corpus
    $ python -m lacunai.corpus_builder --corpus-name ev_omv

Requires NCBI_EMAIL and NCBI_API_KEY in your .env file (same as GutFeeling).

Author: Alberto Sánchez-Pascuala
"""

import os
import json
import time
import argparse
from datetime import date, timedelta
from dotenv import load_dotenv
from Bio import Entrez
from http.client import IncompleteRead, RemoteDisconnected

from lacunai.corpus_registry import get_corpus_config


# ---------------------------------------------------------------------------
# AUTHENTICATION (identical to GutFeeling's 01_pubmed_fetch.py)
# ---------------------------------------------------------------------------

load_dotenv()
Entrez.email = os.getenv("NCBI_EMAIL")
Entrez.api_key = os.getenv("NCBI_API_KEY")

if not Entrez.email or not Entrez.api_key:
    raise ValueError(
        "NCBI_EMAIL and NCBI_API_KEY must be set in your .env file.\n"
        "Get a free API key at: https://www.ncbi.nlm.nih.gov/account/"
    )


# ---------------------------------------------------------------------------
# RETRY HELPERS (same logic as GutFeeling, unchanged)
# ---------------------------------------------------------------------------

def safe_esearch(db, term, retstart=0, retmax=50, max_retries=3, sleep_time=1):
    for attempt in range(max_retries):
        try:
            handle = Entrez.esearch(db=db, term=term, retstart=retstart, retmax=retmax)
            record = Entrez.read(handle)
            handle.close()
            return record
        except RemoteDisconnected:
            print(f"RemoteDisconnected in esearch, retry {attempt+1}/{max_retries}")
            time.sleep(sleep_time)
        except Exception as e:
            print(f"Other esearch error: {e}, retry {attempt+1}/{max_retries}")
            time.sleep(sleep_time)
    raise ValueError(f"Failed esearch after {max_retries} retries")


def safe_efetch(db, id_list, retmode="xml", max_retries=3, sleep_time=1):
    for attempt in range(max_retries):
        try:
            handle = Entrez.efetch(db=db, id=id_list, retmode=retmode)
            records = Entrez.read(handle)
            handle.close()
            return records
        except IncompleteRead:
            print(f"IncompleteRead detected, retry {attempt+1}/{max_retries}")
            time.sleep(sleep_time)
        except Exception as e:
            print(f"Other efetch error: {e}, retry {attempt+1}/{max_retries}")
            time.sleep(sleep_time)
    raise ValueError(f"Failed to fetch after {max_retries} retries")


# ---------------------------------------------------------------------------
# COUNT-ONLY MODE
# ---------------------------------------------------------------------------

def count_articles(query_base: str, start_year: int, end_year: int, end_date: str = None) -> dict:
    """
    Cheap per-year count of how many articles a query would return, WITHOUT
    downloading any metadata. retmax=1 means each call costs almost nothing.

    This exists specifically so that, before committing to a multi-hour
    fetch, you can verify the query is sized appropriately for your corpus
    and timeline — the exact check we skipped for GutFeeling's original
    56,000-article microbiota query, and shouldn't skip again for a broader,
    less-tested EV query.

    end_date: optional "YYYY/MM/DD" string. When set, the FINAL year in the
    range is queried as a date range (start_year_start..end_date) instead of
    a full calendar year — needed when end_year is the current, not-yet-
    finished year (e.g. counting only up to 2026/08/31, not all of 2026).
    """
    yearly_counts = {}
    total = 0

    for year in range(start_year, end_year + 1):
        if year == end_year and end_date is not None:
            yearly_query = f'{query_base} AND ("{year}/01/01"[PDAT] : "{end_date}"[PDAT])'
        else:
            yearly_query = f"{query_base} AND {year}[PDAT]"
        record = safe_esearch(db="pubmed", term=yearly_query, retstart=0, retmax=1)
        count = int(record["Count"])
        yearly_counts[year] = count
        total += count
        print(f"  {year}: {count} articles")
        time.sleep(0.4)  # stay well under NCBI's rate limit even with an API key

    label_end = end_date if end_date else str(end_year)
    print(f"\nTOTAL across {start_year}-{label_end}: {total} articles")
    return {"yearly_counts": yearly_counts, "total": total}


def count_by_term(terms: list, start_year: int, end_year: int, end_date: str = None) -> dict:
    """
    Per-term breakdown: how many articles each individual term contributes,
    over the FULL date range (one query per term, not per term-per-year —
    this is purely diagnostic, so we keep it cheap).

    Note: terms overlap heavily (an article can match several terms at once),
    so these numbers do NOT sum to the combined query's total — that's
    expected and fine. The point is relative weight: which terms are pulling
    in the most volume, so you can spot a term worth reconsidering (too
    broad, or too tangential) before committing to the full fetch.
    """
    if end_date is not None:
        date_range = f'("{start_year}/01/01"[PDAT] : "{end_date}"[PDAT])'
    else:
        date_range = f'("{start_year}/01/01"[PDAT] : "{end_year}/12/31"[PDAT])'

    term_counts = {}
    for term in terms:
        term_query = f"{term} AND english[lang] AND {date_range}"
        record = safe_esearch(db="pubmed", term=term_query, retstart=0, retmax=1)
        count = int(record["Count"])
        term_counts[term] = count
        print(f"  {term}: {count} articles")
        time.sleep(0.4)

    return term_counts


def sample_titles(term: str, start_year: int, end_year: int, end_date: str = None, n: int = 8) -> list:
    """
    Fetch N article titles for a single term, for quick manual eyeballing of
    whether a high-volume term (like "microparticles") is genuinely on-topic
    or mostly noise from an unrelated field (materials science, drug
    delivery, environmental science, etc.) before deciding to keep or drop it.

    Uses ESummary rather than EFetch — much lighter than full metadata, since
    all we need here is the title.
    """
    if end_date is not None:
        date_range = f'("{start_year}/01/01"[PDAT] : "{end_date}"[PDAT])'
    else:
        date_range = f'("{start_year}/01/01"[PDAT] : "{end_year}/12/31"[PDAT])'

    term_query = f"{term} AND english[lang] AND {date_range}"
    record = safe_esearch(db="pubmed", term=term_query, retstart=0, retmax=n)
    pmids = record["IdList"]

    handle = Entrez.esummary(db="pubmed", id=",".join(pmids))
    summaries = Entrez.read(handle)
    handle.close()

    return [str(s.get("Title", "(no title)")) for s in summaries]


# ---------------------------------------------------------------------------
# FULL FETCH — PMIDs then metadata (same structure as GutFeeling's script,
# parameterized instead of hardcoded to the microbiota query)
# ---------------------------------------------------------------------------

def get_count(query: str) -> int:
    """Cheap retmax=1 count for a fully-formed query string."""
    record = safe_esearch(db="pubmed", term=query, retstart=0, retmax=1)
    return int(record["Count"])


def split_date_range(query_base: str, date_from: date, date_to: date, sleep_time: float = 0.4):
    """
    Yield (date_from, date_to, count) sub-ranges that each stay under
    PubMed's hard 9,999-result ESearch pagination cap, by recursively
    bisecting the date range wherever a sub-range still exceeds it.

    Why this is needed: GutFeeling's microbiota query never hit this limit
    (no single year exceeded ~2,000 results), but the broader EV/OMV query
    is dense enough that recent years alone can exceed 9,999 — ESearch
    flatly refuses retstart > 9998, so pagination inside an oversized range
    fails outright rather than just being slow. Bisecting by date is the
    standard workaround NCBI itself suggests (short of adopting EDirect).
    """
    query = f'{query_base} AND ("{date_from.isoformat().replace("-", "/")}"[PDAT] : ' \
            f'"{date_to.isoformat().replace("-", "/")}"[PDAT])'
    count = get_count(query)
    time.sleep(sleep_time)

    if count <= 9999 or date_from >= date_to:
        yield (date_from, date_to, count)
        return

    mid = date_from + (date_to - date_from) // 2
    yield from split_date_range(query_base, date_from, mid, sleep_time)
    yield from split_date_range(query_base, mid + timedelta(days=1), date_to, sleep_time)


def load_pmid_checkpoint(checkpoint_path: str) -> dict:
    """Load {year: [pmids]} from a previous run, or {} if none exists yet."""
    if os.path.exists(checkpoint_path):
        with open(checkpoint_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_pmid_checkpoint(checkpoint_path: str, checkpoint: dict) -> None:
    os.makedirs(os.path.dirname(checkpoint_path), exist_ok=True)
    with open(checkpoint_path, "w", encoding="utf-8") as f:
        json.dump(checkpoint, f)


def fetch_pmids(query_base: str, start_year: int, end_year: int, checkpoint_path: str,
                 batch_size: int = 20, end_date: str = None) -> list:
    """
    Resumable PMID collection: after each year finishes, its PMIDs are saved
    to checkpoint_path. If the process is interrupted (network drop, laptop
    sleep, etc.) and re-run, years already present in the checkpoint are
    skipped entirely — only years not yet fetched are queried again.

    Years whose total exceeds PubMed's 9,999-result ESearch cap are
    transparently split into smaller date sub-ranges via split_date_range()
    before pagination — see that function's docstring for why this is
    necessary for a broad, high-volume query like EV/OMV.
    """
    checkpoint = load_pmid_checkpoint(checkpoint_path)
    if checkpoint:
        done_years = sorted(int(y) for y in checkpoint.keys())
        print(f"Resuming from checkpoint: {len(done_years)} year(s) already done ({done_years[0]}-{done_years[-1]})")

    for year in range(start_year, end_year + 1):
        if str(year) in checkpoint:
            continue  # already fetched in a previous run

        year_start = date(year, 1, 1)
        if year == end_year and end_date is not None:
            year_end = date.fromisoformat(end_date.replace("/", "-"))
        else:
            year_end = date(year, 12, 31)

        year_pmids = []
        for sub_from, sub_to, sub_count in split_date_range(query_base, year_start, year_end):
            if sub_count == 0:
                continue
            if sub_count > 9999:
                # Should not happen (split_date_range already guarantees <=9999),
                # but guard against an infinite-recursion edge case just in case.
                print(f"  WARNING: sub-range {sub_from}-{sub_to} still has {sub_count} results, skipping pagination for it")
                continue

            sub_query = f'{query_base} AND ("{sub_from.isoformat().replace("-", "/")}"[PDAT] : ' \
                        f'"{sub_to.isoformat().replace("-", "/")}"[PDAT])'
            if (sub_from, sub_to) != (year_start, year_end):
                print(f"  Sub-range {sub_from} to {sub_to}: {sub_count} articles (year total exceeded 9,999)")

            for start in range(0, sub_count, batch_size):
                record = safe_esearch(db="pubmed", term=sub_query, retstart=start, retmax=batch_size)
                year_pmids.extend(record["IdList"])
                time.sleep(0.5)

        if year_pmids:
            print(f"Year {year}: {len(year_pmids)} articles found")

        checkpoint[str(year)] = year_pmids
        save_pmid_checkpoint(checkpoint_path, checkpoint)  # persist after EVERY year

    all_pmids = [pmid for year_pmids in checkpoint.values() for pmid in year_pmids]
    print(f"\nTotal PMIDs retrieved: {len(all_pmids)}")
    return all_pmids


def fetch_metadata(pmids: list, raw_jsonl_path: str, batch_size: int = 20) -> None:
    """
    Resumable metadata fetch: each article is appended to raw_jsonl_path
    (one JSON object per line) as soon as it's fetched, instead of being
    held in memory until the very end. If interrupted and re-run, PMIDs
    already present in raw_jsonl_path are skipped — only the remaining ones
    are fetched.
    """
    already_done = set()
    if os.path.exists(raw_jsonl_path):
        with open(raw_jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    already_done.add(json.loads(line)["pmid"])
        print(f"Resuming: {len(already_done)} article(s) already fetched, skipping those.")

    remaining = [p for p in pmids if p not in already_done]
    print(f"{len(remaining)} article(s) left to fetch.")

    os.makedirs(os.path.dirname(raw_jsonl_path), exist_ok=True)

    for start in range(0, len(remaining), batch_size):
        batch_pmids = remaining[start:start + batch_size]
        print(f"Fetching article metadata: {start}-{start + len(batch_pmids)} of {len(remaining)} remaining")
        records = safe_efetch(db="pubmed", id_list=batch_pmids)

        with open(raw_jsonl_path, "a", encoding="utf-8") as f_out:
            for article in records["PubmedArticle"]:
                medline = article["MedlineCitation"]
                article_data = medline["Article"]
                pmid = medline["PMID"]

                title = article_data.get("ArticleTitle", "")

                abstract_text = ""
                if "Abstract" in article_data:
                    abstract_text = " ".join(str(x) for x in article_data["Abstract"]["AbstractText"])

                journal = article_data["Journal"]["Title"]
                year_pub = article_data["Journal"]["JournalIssue"]["PubDate"].get("Year", "")

                mesh_terms = []
                if "MeshHeadingList" in medline:
                    mesh_terms = [str(mh["DescriptorName"]) for mh in medline["MeshHeadingList"]]

                doi, pmc_id = "", ""
                if "ArticleIdList" in article["PubmedData"]:
                    for aid in article["PubmedData"]["ArticleIdList"]:
                        if aid.attributes.get("IdType") == "doi":
                            doi = str(aid)
                        if aid.attributes.get("IdType") == "pmc":
                            pmc_id = str(aid)

                authors = []
                if "AuthorList" in article_data:
                    for a in article_data["AuthorList"]:
                        authors.append({
                            "last_name": a.get("LastName", ""),
                            "fore_name": a.get("ForeName", ""),
                            "initials": a.get("Initials", "")
                        })

                article_obj = {
                    "pmid": str(pmid), "doi": doi, "pmc_id": pmc_id,
                    "title": title, "abstract": abstract_text, "journal": journal,
                    "year": year_pub, "mesh_terms": mesh_terms, "authors": authors
                }
                f_out.write(json.dumps(article_obj, ensure_ascii=False) + "\n")
                f_out.flush()  # write to disk immediately, don't wait for buffer

        time.sleep(0.5)

    print(f"\nDone. All metadata saved incrementally to {raw_jsonl_path}")


def load_articles_from_jsonl(raw_jsonl_path: str) -> list:
    """Read the incrementally-saved raw metadata back into a list of dicts."""
    articles = []
    with open(raw_jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                articles.append(json.loads(line))
    return articles


def build_jsonl(articles: list, jsonl_path: str) -> None:
    """Same content/metadata split as GutFeeling's 02_prepare_rag_jsonl.py."""
    with open(jsonl_path, "w", encoding="utf-8") as f_out:
        for art in articles:
            title = art.get("title", "")
            abstract = art.get("abstract", "")
            mesh_terms = ", ".join(art.get("mesh_terms", []))
            content = f"{title}. {abstract} MeSH: {mesh_terms}"

            authors_str = "; ".join(
                f"{a.get('last_name', '')}, {a.get('fore_name', '')}"
                for a in art.get("authors", [])
            )

            metadata = {
                "pmid": art.get("pmid", ""), "doi": art.get("doi", ""),
                "pmc_id": art.get("pmc_id", ""), "journal": art.get("journal", ""),
                "year": art.get("year", ""), "authors": authors_str
            }

            obj = {"id": art.get("pmid", ""), "content": content, "metadata": metadata}
            f_out.write(json.dumps(obj, ensure_ascii=False) + "\n")

    print(f"Done. RAG-ready JSONL saved to: {jsonl_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Build or size-check a LacunAI corpus")
    parser.add_argument("--corpus-name", required=True, help="Key in CORPUS_REGISTRY, e.g. ev_omv")
    parser.add_argument("--count-only", action="store_true",
                         help="Only count articles per year; no download")
    parser.add_argument("--by-term", action="store_true",
                         help="Show per-term breakdown over the full date range; no download")
    parser.add_argument("--sample-term", type=str, default=None,
                         help="Fetch a handful of sample titles for one term, to eyeball relevance")
    args = parser.parse_args()

    config = get_corpus_config(args.corpus_name)
    query = config["pubmed_query"]
    start_year = config["start_year"]
    end_year = config["end_year"]
    end_date = config.get("end_date")  # optional "YYYY/MM/DD" cutoff for a partial final year

    if args.sample_term:
        term_str = f'{args.sample_term}[Title/Abstract]'
        print(f"Sample titles for {term_str}:\n")
        titles = sample_titles(term_str, start_year, end_year, end_date=end_date)
        for i, title in enumerate(titles, 1):
            print(f"  {i}. {title}")
        return

    if args.by_term:
        print(f"Per-term breakdown for corpus '{args.corpus_name}':")
        term_counts = count_by_term(config["terms"], start_year, end_year, end_date=end_date)
        print("\nSorted by volume (highest first):")
        for term, count in sorted(term_counts.items(), key=lambda x: -x[1]):
            print(f"  {count:>7}  {term}")
        return

    if args.count_only:
        label_end = end_date if end_date else str(end_year)
        print(f"Counting articles for corpus '{args.corpus_name}' ({start_year}-{label_end})...")
        count_articles(query, start_year, end_year, end_date=end_date)
        return

    print(f"Building corpus '{args.corpus_name}'...")
    pmids = fetch_pmids(query, start_year, end_year, checkpoint_path=config["pmids_checkpoint_path"],
                         end_date=end_date)
    fetch_metadata(pmids, raw_jsonl_path=config["raw_jsonl_path"])

    articles = load_articles_from_jsonl(config["raw_jsonl_path"])

    os.makedirs(os.path.dirname(config["raw_json_path"]), exist_ok=True)
    with open(config["raw_json_path"], "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)
    print(f"Raw metadata (final JSON array) saved to {config['raw_json_path']}")

    build_jsonl(articles, config["jsonl_path"])


if __name__ == "__main__":
    main()
