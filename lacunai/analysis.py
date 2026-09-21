"""
analysis.py -- Literature Landscape Analysis Functions for LacunAI
=====================================================================
Generalizes GutFeeling's analysis.py to work with any corpus registered
in corpus_registry.py, not just gut microbiota. Three visualizations are
ported (the ones that generalize cleanly without domain-specific
hardcoding):

    load_data()      : Load and preprocess a corpus's raw JSON
    plot_temporal()   : Publications per year, with EV-field milestones
    plot_journals()    : Top 20 most prolific journals
    plot_mesh_terms()  : Top 30 MeSH terms

Deliberately NOT ported from GutFeeling (see project decisions):
- Disease heatmap: category keywords were hand-tuned for gut microbiota
  disease groups, not applicable to EV/OMV biology without redesign.
- Co-authorship network: risk of an empty/sparse graph with a corpus this
  size at the min_publications/min_coauthorships thresholds GutFeeling
  used; would need retuning and live-demo risk isn't worth it.

Author: Alberto Sanchez-Pascuala
"""

import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from lacunai.corpus_registry import get_corpus_config
from lacunai.gap_finder import get_noise_pmids

sns.set_theme(style="darkgrid")
plt.rcParams["font.size"] = 11


# =============================================================
# DATA LOADING
# =============================================================

def load_data(corpus_name: str):
    """
    Load a corpus's raw JSON and return two DataFrames, same shape as
    GutFeeling's load_data():
        df      : one row per article (year, journal, mesh_terms, pmid)
        df_mesh : one row per MeSH term (exploded from df)

    No generic-term filtering is applied here (unlike GutFeeling's
    microbiota-specific exclusion list) -- EV/OMV's own generic terms
    (Humans, Animals, etc.) would need their own curated list, and with
    the extra time available it's worth building deliberately rather than
    copying GutFeeling's list verbatim (that list is tuned for microbiota,
    not EVs).
    """
    config = get_corpus_config(corpus_name)
    with open(config["raw_json_path"], "r", encoding="utf-8") as f:
        articles = json.load(f)

    df = pd.DataFrame(articles)

    # Exclude the same noise articles kept out of the vector index and the
    # gap analysis (see gap_finder.get_noise_pmids) — otherwise the top
    # journals / MeSH terms here could be skewed by off-topic materials-
    # science or drug-delivery papers matched only via "microparticles".
    noise_pmids = get_noise_pmids(corpus_name)
    df = df[~df["pmid"].astype(str).isin(noise_pmids)]

    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df[df["year"].between(config["start_year"], config["end_year"])].copy()

    df_mesh = df[df["mesh_terms"].apply(lambda x: len(x) > 0)].copy()
    df_mesh = df_mesh.explode("mesh_terms")
    df_mesh["mesh_terms"] = df_mesh["mesh_terms"].str.strip()

    print(f"Loaded {len(df)} articles | {df_mesh['mesh_terms'].nunique()} unique MeSH terms")
    return df, df_mesh


# =============================================================
# ANALYSIS 1 -- TEMPORAL EVOLUTION
# =============================================================

def plot_temporal(df: pd.DataFrame, corpus_name: str) -> plt.Figure:
    """
    Line chart of publications per year, annotated with EV-field milestones
    (in place of GutFeeling's microbiota milestones):
    - 1981: Trams et al. coin the term "exosome"
    - 2011: ISEV founded, first joint meeting
    - 2018: MISEV2018 guidelines published
    """
    publications_per_year = (
        df.groupby("year")
        .size()
        .reset_index(name="count")
        .sort_values("year")
    )

    fig, ax = plt.subplots(figsize=(10, 4.6))

    sns.lineplot(
        data=publications_per_year,
        x="year", y="count",
        color="#00249C", linewidth=2.5, ax=ax
    )
    ax.fill_between(
        publications_per_year["year"],
        publications_per_year["count"],
        alpha=0.15, color="#00249C"
    )

    # Labels are anchored at the TOP of the y-axis (ax.get_ylim()[1], which
    # matplotlib pads slightly above the actual data max) and then pushed a
    # further FIXED PIXEL offset upward via textcoords="offset points".
    # This guarantees no label can ever overlap the curve, regardless of
    # how high the curve happens to be at that particular x-position --
    # unlike a data-unit offset, which broke down near 2024-2025 where the
    # curve itself approaches the axis top. Horizontal side alternates so
    # adjacent milestones (2011/2018, sharing "before") and (2018/2024)
    # diverge from each other rather than colliding.
    #
    # MISEV2023 is dated 2024 here, not 2023: despite the name, it was
    # actually published in early 2024 (Welsh et al., J Extracell Vesicles
    # 2024) -- placed at its real publication year, matching how
    # MISEV2018/ISEV-founding are placed at their own real years.
    milestones = {
        1981: ("\"Exosome\" term\ncoined (Trams et al.)", "after"),
        2011: ("ISEV\nfounded", "before"),
        2018: ("MISEV2018\nguidelines", "before"),
        2024: ("MISEV2023\nguidelines", "after"),
    }
    for year, (label, side) in milestones.items():
        if year < df["year"].min() or year > df["year"].max():
            continue
        ax.axvline(x=year, color="#7896D3", linestyle="--", linewidth=1, alpha=0.7)
        ha = "left" if side == "after" else "right"
        x_offset_pts = 5 if side == "after" else -5
        ax.annotate(
            label, xy=(year, ax.get_ylim()[1]), xycoords="data",
            xytext=(x_offset_pts, 6), textcoords="offset points",
            fontsize=8.5, color="#3D5AA8", ha=ha, va="bottom"
        )

    config = get_corpus_config(corpus_name)
    ax.set_title(f"{config['label']} -- Publications per Year",
                 fontsize=14, fontweight="bold", pad=32)
    ax.set_xlabel("Year", fontsize=11)
    ax.set_ylabel("Number of Publications", fontsize=11)
    sns.despine()
    plt.tight_layout()

    return fig


# =============================================================
# ANALYSIS 2 -- JOURNAL LANDSCAPE
# =============================================================

def plot_journals(df: pd.DataFrame) -> plt.Figure:
    """Horizontal bar chart of the top 20 most prolific journals."""
    journal_counts = (
        df.groupby("journal")
        .size()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
    )
    top20 = journal_counts.head(20)

    fig, ax = plt.subplots(figsize=(9, 6))
    sns.barplot(data=top20, x="count", y="journal", palette="Blues_r", ax=ax)

    for i, count in enumerate(top20["count"]):
        ax.text(count + 10, i, str(count), va="center", fontsize=9, color="#444")

    ax.set_title("Top 20 Most Prolific Journals", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Number of Publications", fontsize=11)
    ax.set_ylabel("")
    ax.set_xlim(0, top20["count"].max() * 1.15)
    sns.despine()
    plt.tight_layout()

    return fig


# =============================================================
# ANALYSIS 3 -- MESH TERMS LANDSCAPE
# =============================================================

def plot_mesh_terms(df_mesh: pd.DataFrame) -> plt.Figure:
    """
    Horizontal bar chart of the top 30 MeSH terms. Unlike GutFeeling, no
    generic-term exclusion list is applied here -- EV-field-generic terms
    (Extracellular Vesicles, Humans, etc.) will naturally show up at the
    top, which is itself informative for a first look at the corpus.
    """
    top_mesh = (
        df_mesh.groupby("mesh_terms")
        .size()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
        .head(30)
    )

    fig, ax = plt.subplots(figsize=(9, 7))
    sns.barplot(data=top_mesh, x="count", y="mesh_terms", palette="Blues_r", ax=ax)

    for i, count in enumerate(top_mesh["count"]):
        ax.text(count + 10, i, str(count), va="center", fontsize=8.5, color="#444")

    ax.set_title("Top 30 MeSH Terms", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Number of Articles", fontsize=11)
    ax.set_ylabel("")
    sns.despine()
    plt.tight_layout()

    return fig


# =============================================================
# ANALYSIS 4 -- CO-AUTHORSHIP NETWORK
# =============================================================
# Ported from GutFeeling's build_author_data()/plot_network(), which was
# deliberately left out of LacunAI's first pass over live-demo risk (an
# empty/sparse graph at GutFeeling's thresholds, tuned for a 56k-article
# microbiota corpus, not this ~96k-article EV/OMV corpus). With more time
# available, it's back -- but min_publications/min_coauthorships are
# exposed as parameters (wired to UI sliders in app.py) instead of fixed,
# since the right threshold for THIS corpus's author distribution isn't
# known in advance and is faster to tune empirically than to guess.

import networkx as nx
from itertools import combinations
from collections import Counter
from networkx.algorithms import community as nx_community


def build_author_data(df: pd.DataFrame):
    """
    Extract author publication counts and co-authorship edges.
    Returns (edges, author_counts) -- same shape as GutFeeling's version.
    """
    edges = []
    author_counts = {}

    for _, row in df.iterrows():
        authors = row["authors"]
        if not isinstance(authors, list) or len(authors) < 2:
            continue

        names = []
        for a in authors:
            last = a.get("last_name", "").strip()
            fore = a.get("fore_name", "").strip()
            if last:
                full = f"{fore} {last}" if fore else last
                names.append(full)
                author_counts[full] = author_counts.get(full, 0) + 1

        for pair in combinations(names, 2):
            edges.append(pair)

    return edges, author_counts


def plot_network(df: pd.DataFrame, min_publications: int = 30,
                  min_coauthorships: int = 3) -> tuple:
    """
    Co-authorship network of the most prolific authors in the corpus.
    Returns (fig, node_count) -- node_count lets the caller show a
    friendly "no graph at these thresholds" message instead of a blank
    plot when the filtered graph ends up empty.

    Community palette uses navy/blue/teal tones plus the site's amber
    accent, instead of GutFeeling's more varied palette -- keeps the
    visualization consistent with the rest of the site's branding while
    still giving enough contrast to distinguish communities.
    """
    edges, author_counts = build_author_data(df)

    prolific = {a for a, c in author_counts.items() if c >= min_publications}

    edge_weights = Counter()
    for a1, a2 in edges:
        if a1 in prolific and a2 in prolific:
            edge_weights[tuple(sorted([a1, a2]))] += 1

    strong_edges = {p: w for p, w in edge_weights.items() if w >= min_coauthorships}

    G = nx.Graph()
    for (a1, a2), weight in strong_edges.items():
        G.add_edge(a1, a2, weight=weight)
    for node in G.nodes():
        G.nodes[node]["publications"] = author_counts.get(node, 0)

    if G.number_of_nodes() == 0:
        return None, 0

    largest_cc = max(nx.connected_components(G), key=len)
    G_main = G.subgraph(largest_cc).copy()

    communities_list = list(nx_community.greedy_modularity_communities(G_main))
    community_map = {}
    for i, comm in enumerate(communities_list):
        for node in comm:
            community_map[node] = i

    pos = nx.spring_layout(G_main, k=1.2, seed=42, iterations=100)

    node_sizes = [G_main.nodes[n]["publications"] * 4 for n in G_main.nodes()]
    # More distinct hues between communities than an all-blue palette
    # (which made adjacent communities hard to tell apart) -- still
    # anchored by the site's navy and amber, but with enough hue
    # separation that 6+ communities remain visually distinguishable.
    palette = ["#00249C", "#0E7C7B", "#E8A33D", "#7C2D8E", "#B5541F", "#3D5AA8"]
    node_list = list(G_main.nodes())
    node_colors = [palette[community_map[n] % len(palette)] for n in node_list]
    node_color_map = dict(zip(node_list, node_colors))
    edge_widths = [G_main[u][v]["weight"] * 0.4 for u, v in G_main.edges()]

    fig, ax = plt.subplots(figsize=(14, 11))
    fig.patch.set_facecolor("#F5F7FB")
    ax.set_facecolor("#F5F7FB")

    nx.draw_networkx_edges(G_main, pos, width=edge_widths, alpha=0.3,
                            edge_color="#B8C9EA", ax=ax)
    nx.draw_networkx_nodes(G_main, pos, node_size=node_sizes,
                            node_color=node_colors, alpha=0.9, ax=ax)

    # Highlight #1 -- the 10 most prolific authors OVERALL get a dark
    # outline ring on their node marker (same fill color, drawn again on
    # top with an edge) as an at-a-glance cue even before reading labels.
    top10_global = sorted(node_list, key=lambda n: G_main.nodes[n]["publications"],
                           reverse=True)[:10]
    top10_set = set(top10_global)
    nx.draw_networkx_nodes(
        G_main, pos, nodelist=top10_global,
        node_size=[G_main.nodes[n]["publications"] * 4 for n in top10_global],
        node_color=[node_color_map[n] for n in top10_global],
        edgecolors="#14213D", linewidths=2.2, alpha=0.95, ax=ax
    )

    # Highlight #2 -- ONE labeled representative per community (its most
    # prolific member), guaranteeing every color gets a name attached
    # instead of leaving some communities entirely unlabeled just because
    # none of their members happened to crack the global top 10.
    community_reps = {}
    for node in node_list:
        c = community_map[node]
        pubs = G_main.nodes[node]["publications"]
        if c not in community_reps or pubs > G_main.nodes[community_reps[c]]["publications"]:
            community_reps[c] = node

    # Every labeled node (community rep, top-10-overall, or both) gets its
    # TEXT colored to match its community -- ties the name directly to the
    # same color coding used for nodes, instead of uniform dark text that
    # gave no group information. Top-10-overall status gets its own visual
    # cue -- an amber box border -- so it stays distinguishable from "just
    # a community representative" even for someone who is both.
    labeled_nodes = set(community_reps.values()) | top10_set
    for node in labeled_nodes:
        x, y = pos[node]
        text_color = node_color_map[node]
        is_top10 = node in top10_set
        ax.text(x, y, node, fontsize=10, fontweight="bold", color=text_color,
                ha="center", va="center",
                bbox=dict(facecolor="white", alpha=0.88,
                          edgecolor="#E8A33D" if is_top10 else "none",
                          linewidth=1.8 if is_top10 else 0,
                          boxstyle="round,pad=0.2"))

    ax.set_title(
        "Co-authorship Network\n"
        "Size = publications  -  Node/label color = research community  -  Edge = shared articles\n"
        "Dark node ring + amber label border = top 10 most prolific overall  -  "
        "Label = most prolific author per community",
        fontsize=11.5, fontweight="bold", pad=15, color="#14213D"
    )
    ax.axis("off")
    plt.tight_layout()

    return fig, G_main.number_of_nodes()
