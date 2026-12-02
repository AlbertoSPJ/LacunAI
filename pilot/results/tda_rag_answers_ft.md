# TDA pilot: RAG answers (2026-12-02)

Model: `openai/gpt-oss-120b` (reasoning effort `low`), embeddings `minilm_tuned`, top-10 chunks.

## Q1. Which microorganisms have been reported to degrade or transform toluenediamine (TDA) isomers, and what evidence is given for each?

**Microorganisms reported to degrade or transform toluenediamine (TDA) isomers (based on the supplied literature)**  

| Microorganism (taxonomic level) | TDA isomer(s) addressed | Evidence reported in the cited source |
|--------------------------------|--------------------------|----------------------------------------|
| **Pseudomonas capeferrum TDA1** (bacterial strain) | 2,4‑TDA (2,4‑toluene‑diamine) | Identified as “the first bacterial strain capable of degrading 2,4‑TDA” and also able to degrade a PU oligomer. The degradation pathway was proposed and subsequently confirmed by RNA‑seq analysis of the strain (pmid: 35177693). |
| **Unspecified Pseudomonas spp.** (genus‑level reports) | 2,4‑TDA (released from PU hydrolysis) | Earlier studies documented “microbial attack on polyurethanes by species of the genus Pseudomonas” (Howard & Blake 1998; Howard 2002; Gautam et al. 2007; Peng et al. 2014; Hung et al. 2016). Because PU hydrolysis yields the diamine TDA, the implication is that these Pseudomonas species are involved in the transformation of TDA released from PU (pmid: 32292389). |
| **Pseudomonas sp. AP‑3** (gene‑similarity reference) | Not directly tested for TDA degradation | Two gene products from the PU‑degrading strain showed significant similarity (36 % and 32 %) to 2‑aminomuconate deaminase of *Pseudomonas* sp. AP‑3 (accession Q9KWS2). This similarity supports the presence of enzymes that could participate in aromatic‑amine catabolism, but the source does not provide direct experimental evidence of TDA degradation by *Pseudomonas* sp. AP‑3 (pmid: 32292389). |
| **Acinetobacter spp., Bacillus subtilis, Corynebacterium spp., Comamonas acidovorans, other Pseudomonas spp.** (generic PU‑degrading bacteria) | No specific TDA isomer mentioned | These genera are listed among “well‑studied PU‑degrading organisms” that can hydrolyze urethane bonds, thereby releasing TDA and MDA as breakdown products. The citation notes their PU‑degrading activity but does not present direct data on degradation or transformation of the released TDA itself (pmid: 35177693). |
| **Aspergillus spp. and Penicillium spp.** (fungi) | No specific TDA isomer mentioned | Reported as “principal degraders of PU in nature,” capable of hydrolyzing urethane bonds and thus generating TDA as a degradation product. The source does not provide experimental evidence that these fungi further degrade or transform the liberated TDA (pmid: 35177693). |

### Summary of what is **not** reported in the supplied context
* No experimental degradation of 2,6‑TDA (or other TDA isomers) by any microorganism is described.
* No quantitative kinetic data, metabolite identification, or enzyme assays for TDA degradation are provided for the genera listed (except for the RNA‑seq‑supported pathway in *P. capeferrum* TDA1).
* No proteomic, transcriptomic, or in‑vitro enzyme validation for the proposed pathway beyond the RNA‑seq evidence for *P. capeferrum* TDA1.

Sources retrieved: 32292389, 35386221, 35177693, 12400919, 8173666, 32277289

## Q2. Which enzymes or genes have been reported for the degradation of TDA?

**Enzymes and genes that have been reported (or explicitly noted as absent) in the degradation of 2,4‑TDA**

| Reported element | Role in the proposed or known pathway | Source (PMID) |
|------------------|---------------------------------------|---------------|
| **Anthranilate 1,2‑dioxygenase** – the canonical enzyme that converts anthranilate to catechol in many anthranilate‑utilising bacteria. *Not encoded in the genome of strain TDA1.* | Would normally initiate anthranilate catabolism, but its absence suggests an alternative route in TDA1. | 32292389 |
| **5‑Aminosalicylate 1,2‑dioxygenase** | Ring‑cleaving dioxygenase used in amino‑aromatic degradation; *not present* in TDA1. | 32292389 |
| **2‑Aminophenol 1,6‑dioxygenase** | Ring‑cleaving dioxygenase for aminophenols; *not present* in TDA1. | 32292389 |
| **Hydroxybenzoquinol 1,2‑dioxygenase** | Ring‑cleaving dioxygenase for hydroxybenzoquinols; *not present* in TDA1. | 32292389 |
| **Putative α‑subunits of Rieske non‑heme iron dioxygenases** (≥ 7 genes) | Potentially involved in aromatic ring oxidation; identified in the TDA1 genome but specific substrates not yet assigned. | 32292389 |
| **tsaM_1 (gene GNP06_06615)** | Candidate for the first step of 2,4‑TDA degradation (formation of a primary alcohol) based on similarity to toluene‑4‑sulfonate catabolism. | 35177693 |
| **pobB_1 (gene GNP06_06620)** | Adjacent to tsaM_1; also a candidate for the initial oxidation of 2,4‑TDA. | 35177693 |
| **HpcE_1 (gene GNP06_05120)** | Adjacent to hpaD and hpaE; may tautomerize and carboxylate the intermediate 2,5‑dihydroxy‑muconate in the lower pathway. | 35177693 |
| **2‑Iminobutanoate/2‑iminopropanoate deaminase (gene GNP06_17020)** | Over‑expressed deaminase that could participate in the second deamination step of the lower degradation pathway. | 35177693 |
| **Other transaminases / aminotransferases** (unspecified gene IDs) | Over‑expressed in TDA‑grown cells; proposed to contribute to deamination steps in the lower pathway. | 35177693 |
| **Genes listed in Table 1 (Fig. 2) for the intracellular degradation pathway** – includes candidates for conversion of 4‑aminoanthranilate → 4‑aminocatechol → 4‑amino‑2‑hydroxy‑muconate semialdehyde → 4‑amino‑2‑hydroxy‑muconate. | Provide a putative enzymatic cascade for the upper intracellular pathway of 2,4‑TDA. | 35177693 |

**What is not reported in the provided context**

- No definitive enzymatic activities have been experimentally confirmed for any of the candidate genes (e.g., in vitro assays with intermediates).  
- The complete lower degradation pathway (conversion of 4‑amino‑2‑hydroxy‑muconate to central metabolites) remains unresolved.  
- No single operon encompassing all pathway genes has been identified.  

All statements above are drawn exclusively from the supplied excerpts, with each finding linked to its original PMID.

Sources retrieved: 32292389, 35177693

## Q3. What is known about the first steps of TDA degradation, including the intermediates formed?

**First‑step reactions that have been proposed for 2,4‑TDA (2,4‑toluene‑dicarboxylic acid) degradation**

| Step (proposed) | Intermediates (named in the pathway) | Supporting evidence / gene candidates | PMID |
|-----------------|---------------------------------------|----------------------------------------|------|
| **Initiation** | Conversion of 2,4‑TDA to a primary alcohol‑like intermediate (analogy to toluene‑4‑sulfonate metabolism) | The authors suggest that the adjacent genes **tsaM_1** (GNP06_06615) and **pobB_1** (GNP06_06620) could encode enzymes that generate a primary‑alcohol intermediate from 2,4‑TDA. | 35177693 |
| **Upper intracellular pathway** | 4‑aminoanthranilate → 4‑aminocatechol → 4‑amino‑2‑hydroxy‑muconate semialdehyde → 4‑amino‑2‑hydroxy‑muconate | Figure 2 of the 2022 study depicts this sequence as the “upper” degradation route. The pathway is discussed extensively in the text and several genes of the proposed route are highly over‑expressed when cells are grown on 2,4‑TDA. | 35177693 |
| **Enzymatic context** | The upper pathway enzymes are homologous to known aromatic‑degrading enzymes that accept substituted substrates (e.g., anthranilate dioxygenases, catechol‑dioxygenases). | Earlier work on related enzymes with activity on substituted analogues is cited (Pascal & Huang 1986; Smith et al. 1990; He & Spain 1997; Eby et al. 2001; Chang et al. 2003; Guzik et al. 2011). | 32292389 |
| **Confirmation status** | The proposed sequence (including the four intermediates above) has not yet been validated by proteomics, transcriptomics, or in‑vitro assays with the intermediates. | The authors explicitly state that the pathway “needs further confirmation via proteomic, transcriptomic analysis or in vitro assays with potential intermediates of the proposed pathway.” | 32292389 |
| **Lower pathway** | Not yet defined; the downstream fate of 4‑amino‑2‑hydroxy‑muconate (and subsequent metabolites) remains unknown. | The manuscript repeatedly notes that “the lower degradation pathway of 2,4‑TDA needs to be elucidated in further studies.” | 35177693 |

**Key points extracted from the provided literature**

1. **Proposed upper pathway** – 2,4‑TDA is thought to be transformed stepwise into 4‑aminoanthranilate, then to 4‑aminocatechol, followed by 4‑amino‑2‑hydroxy‑muconate semialdehyde and finally 4‑amino‑2‑hydroxy‑muconate (PMID 35177693).

2. **Gene candidates for the initiation step** – The adjacent genes **tsaM_1** (GNP06_06615) and **pobB_1** (GNP06_06620) are proposed to catalyze the first transformation, possibly generating a primary‑alcohol intermediate because of structural similarity between 2,4‑TDA and toluene‑4‑sulfonate (PMID 35177693).

3. **Lack of experimental validation** – No proteomic, transcriptomic, or enzymatic assays have yet confirmed the presence of the listed intermediates; the pathway remains hypothetical (PMID 32292389).

4. **Absence of a canonical anthranilate‑1,2‑dioxygenase** – Although the strain can grow on anthranilate, its genome does not encode a typical anthranilate 1,2‑dioxygenase, suggesting that the upper pathway may involve alternative enzymes (PMID 32292389).

5. **Lower pathway unknown** – The metabolic steps that process 4‑amino‑2‑hydroxy‑muconate (and downstream metabolites) have not been identified; the authors call for further studies (PMID 35177693).

**What is *not* reported in the supplied context**

- No direct detection (e.g., LC‑MS, NMR) of the intermediates 4‑aminoanthranilate, 4‑aminocatechol, etc., in culture super‑ or cell extracts.
- No kinetic or enzymatic characterization of the proteins encoded by **tsaM_1**, **pobB_1**, or any downstream genes.
- No description of the fate of nitrogen from the amino group of 2,4‑TDA (e.g., deamination steps) beyond the speculative involvement of other deaminases (which are mentioned only for the lower pathway, PMID 35177693).

Sources retrieved: 32292389, 35177693, 7979960, 40927457

## Q4. What is known about the cleavage of the aromatic ring of TDA and about the downstream pathway that feeds central metabolism?

**Ring‑cleavage of 2,4‑TDA**

*Peripheral pathway* – The authors propose that the methyl group of 2,4‑TDA (diaminotoluene) is first oxidised, after which a dioxygenation step together with decarboxylation and deamination yields **4‑aminocatechol** as the first catecholic intermediate (pmid: 32292389).

*Ring‑cleaving enzymes* – The genome of the putative *Pseudomonas* strain TDA1 does **not** contain the canonical ring‑cleaving dioxygenases that act on amino‑aromatics (e.g., 5‑aminosalicylate 1,2‑dioxygenase, 2‑aminophenol 1,6‑dioxygenase, hydroxybenzoquinol 1,2‑dioxygenase) (pmid: 32292389). However, at least **seven genes encoding putative α‑subunits of Rieske non‑heme iron dioxygenases** are present, suggesting that one or more of these enzymes could catalyse the meta‑cleavage of 4‑aminocatechol, although the specific gene(s) responsible have not been identified (pmid: 32292389).

*Meta‑cleavage downstream of 4‑aminocatechol* – After the presumed meta‑cleavage, the intermediate **2,5‑dihydroxy‑muconate** is expected to undergo tautomerisation (gene 05105) and a decarboxylation step (gene 05120 or 05125). A subsequent hydroxylation and hydration (hydratase encoded by gene 05095) are also predicted (pmid: 32292389). The exact sequence of reactions and the enzymes that catalyse them remain **unconfirmed** and require proteomic, transcriptomic or in‑vitro validation.

**Feeding of central metabolism**

The authors state that the downstream metabolites “could be further subjected … to lead to central metabolites of the citric acid cycle or amino‑acid metabolism,” but **the precise pathway linking the ring‑cleavage products to the TCA cycle (or other central pathways) has not been elucidated** (pmid: 32292389).

Transcriptomic analysis of TDA‑treated cells identified several genes that are highly over‑expressed compared with succinate‑grown controls, indicating that the proposed catabolic route is transcriptionally active (pmid: 35177693). Nevertheless, the study does not provide a detailed map of how the cleavage products are funneled into central metabolism, nor does it demonstrate induction of TCA‑cycle genes; in fact, the authors note that utilization of 2,4‑TDA may **prevent induction of the TCA cycle** (pmid: 35177693).

**Summary of what is known**

| Aspect | Current knowledge (source) |
|--------|----------------------------|
| Initial oxidation of the methyl group and formation of 4‑aminocatechol | Proposed peripheral pathway (pmid: 32292389) |
| Presence of canonical amino‑aromatic ring‑cleaving dioxygenases | Absent (pmid: 32292389) |
| Potential ring‑cleaving enzymes | Seven putative Rieske non‑heme iron dioxygenase α‑subunits (pmid: 32292389) |
| Post‑cleavage intermediates | 2,5‑dihydroxy‑muconate → tautomerisation (gene 05105) → decarboxylation (gene 05120/05125) → hydroxylation → hydration (gene 05095) (pmid: 32292389) |
| Connection to central metabolism (TCA cycle, amino‑acid metabolism) | Hypothesised but not experimentally demonstrated; pathway remains to be elucidated (pmid: 32292389) |
| Transcriptional evidence for pathway activity | Several candidate genes are highly over‑expressed in 2,4‑TDA‑treated cells (pmid: 35177693) |
| Effect on TCA‑cycle induction | Possible suppression of TCA‑cycle gene induction when 2,4‑TDA is used as carbon/energy source (pmid: 35177693) |

**What is not reported**

- The specific Rieske dioxygenase(s) that perform the meta‑cleavage of 4‑aminocatechol.
- Enzymatic assays confirming the activity of genes 05105, 05120/05125, 05095.
- Direct metabolic flux data showing incorporation of ring‑cleavage products into TCA‑cycle intermediates or amino‑acid biosynthesis.
- Proteomic or metabolomic validation of the proposed downstream steps.

Sources retrieved: 32292389, 35177693

## Q5. Which steps of TDA degradation have no enzyme or gene identified in the literature?

**Steps of the 2,4‑TDA (TDA) degradation pathway for which no enzyme or gene has been identified in the published literature**

| Degradation step (as described in the proposed pathway) | Evidence that no enzyme/gene is known | PMID |
|---|---|---|
| **Lower (ring‑cleavage) degradation pathway** – conversion of the upper‑pathway intermediates (e.g., 4‑amino‑2‑hydroxy‑muconate, 4‑amino‑2‑hydroxy‑muconate semialdehyde, etc.) to central metabolites. | The authors state explicitly that “the lower degradation pathway of 2,4‑TDA needs to be elucidated in further studies.” No specific genes or enzymes for these steps were detected. | 35177693 |
| **Ring‑cleaving dioxygenases for amino‑aromatic intermediates** – enzymes such as 5‑aminosalicylate 1,2‑dioxygenase, 2‑aminophenol 1,6‑dioxygenase, or hydroxybenzoquinol 1,2‑dioxygenase that would open the aromatic ring. | The genome of strain TDA1 does **not** encode any of these dioxygenases, and the authors note their absence. | 32292389 |
| **Anthranilate 1,2‑dioxygenase** – the canonical enzyme that would initiate catabolism of anthranilate (the putative upstream intermediate of the pathway). | The genome of TDA1 lacks a gene encoding an anthranilate 1,2‑dioxygenase; the authors explicitly state that “No such enzyme is encoded in the genome of TDA1.” | 32292389 |
| **Second deamination step after formation of 2,5‑dihydroxy‑muconate** – the conversion of the deaminated intermediate to the next metabolite in the lower pathway. | The authors suggest that this step “might also be possible that the second deamination step could take place in the lower degradation pathway…,” but no specific deaminase gene has been assigned to it. | 35177693 |

**Summary**

- The **entire lower degradation segment** of the 2,4‑TDA pathway remains without identified enzymes or genes (PMID 35177693).  
- Specific **ring‑cleaving dioxygenases** that would act on amino‑aromatic intermediates are absent from the TDA1 genome (PMID 32292389).  
- The **anthranilate 1,2‑dioxygenase** that would normally process anthranilate is not present (PMID 32292389).  
- The **second deamination** that may occur after 2,5‑dihydroxy‑muconate is hypothesized but no gene has been linked to it (PMID 35177693).  

These gaps highlight the current need for further functional genomics, proteomics, or biochemical assays to pinpoint the missing enzymatic activities in TDA degradation.

Sources retrieved: 35177693, 32292389

## Q6. Has growth on TDA as the sole source of carbon or nitrogen been reported, and in which organisms?

**Growth on 2,4‑TDA (2,4‑toluene‑di‑amine) as the sole source of carbon and/or nitrogen**

| Organism (strain) | Reported ability to use 2,4‑TDA | Evidence (PMID) |
|-------------------|--------------------------------|-----------------|
| *Pseudomonas* sp. TDA1 (also referred to as *Pseudomonas capeferrum* TDA1) | • Grows in mineral medium with 2 mM 2,4‑TDA as the **sole carbon and energy source** (optical densities comparable to growth with ammonium chloride).  <br>• Grows in **nitrogen‑deficient** mineral medium in which 2,4‑TDA supplies **both carbon and nitrogen**; optical densities are similar to those obtained with an external nitrogen source. | 32292389 |
| *Pseudomonas putida* KT2440 | No growth on 2,4‑TDA as a sole carbon or nitrogen source was reported; only the inhibitory effect of 2,4‑TDA on growth and changes in fatty‑acid composition were described. | 32292389 |

**Summary**

- The only organism in the supplied literature that has been shown to **use 2,4‑TDA as the sole carbon and/or nitrogen source** is *Pseudomonas* sp. TDA1 (PMID 32292389).  
- *P. putida* KT2440 was examined for sensitivity to 2,4‑TDA but not for growth on it as a sole nutrient (PMID 32292389).  

No other microorganisms are reported in the provided context to grow on 2,4‑TDA as the exclusive carbon or nitrogen source.

Sources retrieved: 32292389, 34780548, 16924960

## Q7. What is known about the toxicity of TDA and of its degradation intermediates to bacteria?

**TDA (2,4‑toluene‑diamine) toxicity**

*Human/Environmental toxicity* – 2,4‑TDA (and the related diamine MDA) have been identified as “Substances of Very High Concern” because of their carcinogenic, mutagenic and reproductive‑toxic properties (European Chemicals Agency) and experimental animal studies have demonstrated carcinogenicity (PMID: 32292389).  

*Bacterial toxicity* – The same studies report that *Pseudomonas capeferrum* TDA1 can tolerate and grow on 2,4‑TDA as the sole source of carbon, energy and nitrogen (PMID: 35177693). The strain copes with the inherent toxicity of 2,4‑TDA by:

1. **Active degradation** of the compound (the bacterium “endures the inherent toxicity of 2,4‑TDA by actively degrading it” – PMID: 35177693).  
2. **Efflux mechanisms** – Several proteins of the *ttg* (toluene‑tolerance) efflux system (e.g., *ttgI*, *ttgC*) are over‑expressed in the presence of 2,4‑TDA (PMID: 35177693).  

Thus, while 2,4‑TDA is recognized as a toxic aromatic amine for higher organisms, the isolated *P. capeferrum* TDA1 strain exhibits intrinsic resistance mechanisms that allow it to survive and metabolize the compound.

**Toxicity of degradation intermediates**

The provided literature does **not** contain any experimental data or discussion on the toxicity of the proposed intracellular intermediates (e.g., 4‑aminoanthranilate, 4‑aminocatechol, 4‑amino‑2‑hydroxy‑muconate semialdehyde, 4‑amino‑2‑hydroxy‑muconate) to the bacterium. The authors note that “the lower degradation pathway of 2,4‑TDA needs to be elucidated in further studies” (PMID: 35177693), indicating that the toxicity of these intermediates has not been reported in the cited works.

Sources retrieved: 32292389, 35177693
