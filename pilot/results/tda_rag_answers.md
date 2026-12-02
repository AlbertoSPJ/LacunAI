# TDA pilot: RAG answers (2026-12-02)

Model: `openai/gpt-oss-120b` (reasoning effort `low`), embeddings `minilm_tuned`, top-10 chunks.

## Q1. Which microorganisms have been reported to degrade or transform toluenediamine (TDA) isomers, and what evidence is given for each?

**Microorganism reported to degrade or transform TDA isomers**

| Microorganism | TDA isomer(s) affected | Evidence reported in the literature |
|---------------|-----------------------|--------------------------------------|
| *Aspergillus nidulans* (soil isolate from a polyurethane‑foam dumping site) | 2,4‑TDA | The authors describe their own research experience in which this fungal isolate was used to biodegrade 2,4‑TDA; the degradation was discussed in the context of a review of TDA and TDI monitoring in workers (PMID 11783783). |

**What is not reported in the provided context**

- No other bacterial or fungal species are mentioned as being capable of degrading or transforming any TDA isomer.
- No enzymatic, genetic, or mechanistic details (e.g., specific enzymes, genes, metabolic pathways) are provided for the *A. nidulans* degradation of 2,4‑TDA.

Sources retrieved: 35386221, 12400919, 8173666, 11783783, 1848348, 17728315, 16707328, 9134763, 9260112, 15918038

## Q2. Which enzymes or genes have been reported for the degradation of TDA?

**Enzymes reported**

* **Extracellular hydrolases (including esterase activity)** – identified in the outer‑membrane‑vesicle (OMV) fraction of *Pseudomonas capeferrum* TDA1 grown on a polyurethane oligomer and implicated in the extracellular degradation of 2,4‑diaminotoluene (TDA) (PMID 35177693).  

**Genes reported**

* No specific genes encoding TDA‑degrading enzymes are mentioned in the supplied references.  

**Other observations**

* *Aspergillus nidulans* isolated from a polyurethane‑foam dumping site has been reported to biodegrade 2,4‑TDA, but the study does not name the enzymes or genes involved (PMID 11783783).  

Thus, within the provided context the only enzymatic activities linked to TDA degradation are extracellular hydrolases/esterases from *P. capeferrum* TDA1 (PMID 35177693); no individual genes are identified.

Sources retrieved: 7979960, 9069099, 9260112, 7618164, 11783783, 35177693, 22634710, 8777457, 1848348

## Q3. What is known about the first steps of TDA degradation, including the intermediates formed?

The provided references do not contain any information on the microbial degradation of toluene‑2,4‑diamine (TDA), nor on the initial enzymatic steps or intermediate metabolites that are formed during such a process. All cited studies focus on TDA as a human exposure biomarker, its conjugation and elimination in plasma and urine, its occurrence in environmental samples, or its toxicological relevance, but none describe microbial catabolism of TDA. Consequently, the first steps of TDA degradation and the intermediates that might be produced are **not reported** in the supplied context.

Sources retrieved: 7979960, 8777457, 23507364, 35752150, 9260112, 23172986, 7618164, 39893984, 23077796, 15918038

## Q4. What is known about the cleavage of the aromatic ring of TDA and about the downstream pathway that feeds central metabolism?

**Cleavage of the aromatic ring of TDA**

- The provided literature does not contain any experimental description of a biochemical reaction that cleaves the aromatic ring of 2,4‑diaminotoluene (TDA). No enzyme, gene, or intermediate that effects aromatic‑ring scission of TDA is reported in the cited sources.

**Down‑stream pathway that feeds central metabolism**

- One study reports that a bacterial strain is capable of using 2,4‑diaminotoluene (a common precursor and putative degradation intermediate of polyurethanes) as the sole source of carbon, nitrogen and energy. Whole‑genome sequencing of this strain revealed numerous catabolic genes for aromatic compounds, and the authors proposed a degradation pathway for 2,4‑diaminotoluene based on growth experiments and comparative analysis of oxygenase sequences in the genome【PMID: 32292389】.  
- The specific enzymes, genes, or metabolic intermediates that connect the initial degradation of TDA to central metabolic routes (e.g., the tricarboxylic‑acid cycle, glycolysis, or the pentose‑phosphate pathway) are **not detailed** in the excerpt; only the existence of a proposed pathway and the presence of “numerous catabolic genes for aromatic compounds” are mentioned.

**Summary**

- No ring‑cleavage reaction for TDA is described in the supplied references.  
- A bacterial strain capable of mineralising TDA has been identified, and a putative degradation pathway has been proposed (PMID 32292389), but the exact enzymatic steps and how the resulting metabolites enter central metabolism are not provided in the given context.

Sources retrieved: 8125084, 8819302, 7979960, 1965872, 9260112, 8384886, 7652749, 2233826, 32292389, 31247438

## Q5. Which steps of TDA degradation have no enzyme or gene identified in the literature?

**Steps of the 2,4‑toluene‑diamine (TDA) degradation pathway for which no specific enzyme or gene has been reported in the supplied literature**

| Degradation step (as described in the provided sources) | Evidence that the step occurs | Evidence that **no** enzyme or gene has been identified |
|---|---|---|
| **Extracellular hydrolysis of a polyurethane (PU) oligomer by outer‑membrane vesicles (OMVs)** – activity measured as “esterase activity” in the OMV fraction of *Pseudomonas capeferrum* TDA1. | Purified OMVs from cells grown on a PU oligomer showed higher esterase activity than whole‑cell pellets, and mass‑spectrometry detected hydrolases in the OMV fraction. (PMID 35177693) | The study reports only **hydrolase activity** and mass‑spectrometry identification of proteins; it does **not** assign any of those proteins to a specific gene or name a defined enzyme responsible for the PU‑ester cleavage. (PMID 35177693) |
| **Uptake and intracellular catabolism of the released 2,4‑TDA (or its immediate oxidation products)** after the extracellular hydrolytic step. | RNA‑seq data confirmed that the previously described degradation pathway for 2,4‑TDA is operative in *P. capeferrum* TDA1 when grown on a PU oligomer. (PMID 35177693) | The RNA‑seq analysis validates the pathway but does **not** pinpoint individual genes or enzymes for the downstream transformations (e.g., deamination, ring‑opening, further oxidation). No specific gene names or enzyme activities are reported for these intracellular steps. (PMID 35177693) |
| **Fungal degradation of 2,4‑TDA by *Aspergillus nidulans*** isolated from a PU‑foam dumping site. | The review describes successful biodegradation of 2,4‑TDA by this fungus and mentions the existence of “biosensors for various biogenic and synthetic amines.” (PMID 11783783) | No enzymes, catalytic proteins, or genes are cited in the review for the fungal catabolic reactions; the discussion is limited to the occurrence of degradation and to biosensor development. (PMID 11783783) |

### Summary
- The **extracellular PU‑ester hydrolysis** mediated by OMV‑associated esterases is demonstrated (PMID 35177693), but the **specific enzyme(s) and corresponding gene(s) have not been identified** in that report.
- The **subsequent intracellular breakdown of the liberated 2,4‑TDA** is inferred from pathway confirmation (PMID 35177693), yet **no individual genes or enzymes are assigned** to those metabolic steps.
- **Fungal degradation** of 2,4‑TDA by *A. nidulans* is reported (PMID 11783783) without any identified catalytic genes or enzymes.

These are the only degradation steps mentioned in the supplied context that lack a reported enzyme or gene. No other steps are described in the provided references, so any additional gaps cannot be addressed with the given information.

Sources retrieved: 7979960, 9260112, 35177693, 8777457, 22634710, 9069099, 11783783, 7885366, 39893984

## Q6. Has growth on TDA as the sole source of carbon or nitrogen been reported, and in which organisms?

The supplied literature does **not** contain a report of any microorganism or plant that has been shown to grow with 2,4‑diaminotoluene (TDA) as the **sole** source of carbon or nitrogen.

* The only organism mentioned in connection with TDA is **Aspergillus nidulans**, which was isolated from a polyurethane‑foam dumping site and used in a study of **biodegradation** of 2,4‑TDA (PMID 11783783). The article describes the fungus’s ability to degrade TDA, but it does **not** state that the fungus can use TDA as its exclusive carbon or nitrogen source.

* All other references (PMID 7979960, 8777457, 9069099, 15918038, 16924960, 23507364) discuss TDA/TDI exposure, metabolism, or environmental concentrations, but none report growth on TDA as the sole nutrient.

**Conclusion:** Within the provided context, growth on TDA as the sole carbon or nitrogen source has not been reported for any organism.

Sources retrieved: 16924960, 7979960, 8777457, 23507364, 11783783, 9069099, 15918038

## Q7. What is known about the toxicity of TDA and of its degradation intermediates to bacteria?

The supplied literature does not contain any reported data on the toxicity of 2,4‑toluene‑diamine (TDA) or of its degradation intermediates toward bacterial cells.  

- The study on *Pseudomonas capeferrum* TDA1 describes extracellular degradation of a polyurethane oligomer and confirms the known TDA degradation pathway (PMID 35177693), but it does not assess the toxic effects of TDA or its metabolites on the bacterium.  
- The other references (PMIDs 7979960, 7652749, 15534959, 23507364, 9260112, 39893984, 35386221, 8777457) discuss TDA formation, environmental concentrations, toxicokinetics in mammals, analytical methods, or ecological effects on non‑bacterial organisms, but none evaluate bacterial toxicity.  

**Conclusion:** Within the provided context, toxicity of TDA and its degradation intermediates to bacteria is not reported.

Sources retrieved: 7979960, 35177693, 23172986, 7652749, 15534959, 39893984, 23507364, 9260112, 35386221, 8777457
