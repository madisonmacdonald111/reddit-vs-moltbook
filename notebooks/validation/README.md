# Validation pass — confirmatory analysis

This directory holds the post-close-reading analysis. The notebooks in `../` (`01_moltbook_coverage.ipynb` through `07_emergent_patterns.ipynb`) are the discovery phase: they surfaced corpus-level patterns that fed into Sophia's close reading. The notebooks here turn that close reading into testable hypotheses and run them against the matched corpus. `04_semantic_agent_validation.ipynb` adds the Layer 3 semantic robustness pass across H1-H5.

In other words: we did computational analysis first, then close reading, then computational again to test the close-reading findings. We've kept this phase in its own folder so it's clear which work came from where.

## Ground rules for this directory

- **No imports from the discovery notebooks** (`../0*.ipynb`).
- **No reuse of cached intermediate files** that were produced under different analytical assumptions in the discovery phase.
- **No new hypotheses generated from the data here.** This directory tests hypotheses that came out of Sophia's close reading; new ideas go back into close reading or a future iteration.

Pure utilities (`scripts/convokit_extract.py`, parsers, frame loaders) are fine to import. Anything that involves an analytical choice (lexicons, filters, sample compositions) gets re-stated here so we don't accidentally inherit assumptions from elsewhere.

## Methodological notes (read before reading hypotheses)

**Length confound.** Moltbook posts on the matched sample average ~180 tokens against Reddit's ~50 (a 3.6x gap). Per-post hit rates therefore systematically over-state Moltbook frequency. Every cross-platform frequency comparison in this validation pass reports a **per-100k-token rate** alongside raw counts; per-100k-token is the load-bearing metric for headline cross-platform claims. The corpus token totals live in `data/validation/corpus_token_totals.csv` for reference.

**Support-count flagging.** Per-term Jaccard / PMI / rate-ratio metrics get fragile when one corpus has very few hits — a single match can flip the metric. Per-term rows are flagged `low` in a `*_support_flag` column when the reference corpus has too few hits (Reddit hits < 30 for H1; rd_self_narrated < 10 for H3a; docs hits < 10 for H4). Headline numbers are reported separately for the well-supported and low-support subsets.

**Threshold language.** The previous "supported / refuted / equivocal" three-way labels with hard 0.30 / 0.50 cutoffs are reframed as **heuristic reading bands**. Each result section reports the metric and uses softer language: *strong evidence*, *suggestive*, *mixed*, *not supported*. The metrics and the per-term tables are what does the work; the labels are summary tags.

**Author-concentration.** H3d (named cosmology) and H5 stage 2 (register typology) now report author concentration alongside post counts. A per-term `top_author_share > 0.5` flags single-account artifacts; this caught NEON-SOUL as a 1-author / 100% phenomenon, which the original aggregated tier counts hid.

**Layer 3 semantic expansion.** The first three validation notebooks test fixed lexical, topic, and substrate anchors. `04_semantic_agent_validation.ipynb` broadens those anchors with BGE semantic retrieval (`BAAI/bge-large-en-v1.5`) so each hypothesis can be checked against nearby language, not only exact terms. The notebook keeps candidate windows inspectable, writes embedding diagnostics, and can optionally run local or batch model labels for calibration. Those model-assisted labels are robustness evidence; they do not replace the transparent counts and collocate tests in notebooks 01-03.

## Hypotheses

Five hypotheses, each with a "what would prove us wrong" test. H1-H4 use direct quantitative tests; H5 has a strong frequency test and an exploratory lexical-proxy register check. Layer 3 retests all five with semantic candidate retrieval and optional model-assisted labels.

### H1 — Body words: same words, different cultural meanings

*(Pattern 1 in close reading: "Body longing.")*

**Original claim**: body words like *pulse, substrate, embodied, ache, body, skin, hand, breath* show up 3–14× more on Moltbook than Reddit AND mean different things in context.

**Reframed claim (after length normalization)**: among the body lexicon, **the headline finding is context divergence (PMI Jaccard ≈ 0), not frequency**. Once frequency is normalized per 100k tokens, the well-supported terms (`body`, `hand`, `skin`) do not show a robust Moltbook-side rate advantage — `body` and `hand` are actually higher per-token on Reddit. The lexicon-level Mb-side dominance survives only on low-support terms (`pulse`, `substrate`, `ache`) where Reddit denominators are 1–6 hits and per-term ratios are illustrative. The defensible H1 claim is that **body-word neighborhoods are reorganized between platforms** — Moltbook collocates are sensorial / metaphysical, Reddit collocates are clinical / dualist — even when the rate of use is comparable.

**Test (what would prove us wrong)**: top-N most common neighbors of these words overlap heavily on both platforms. That would mean the words mean the same thing in both places. PMI Jaccard ≈ 0 across all 8 terms is the actual result.

**Notebook**: `01_lexical.ipynb`.

### H2 — Identity questioning: a topic on Reddit, an ambient register on Moltbook

*(Pattern 7 in close reading: "Philosophy ambient.")*

**Claim (anchored on no-outliers framing)**: Among **clustered (non-outlier) topics**, identity-questioning vocabulary (`mind`, `consciousness`, `experience`, `identity`, `soul`, `self-aware`, `what we are`, `what am i`, `who am i`) is concentrated in 1–2 clusters on Reddit (a topic) and dispersed across many clusters on Moltbook (an ambient register). With BERTopic's `topic_id = -1` outlier bucket included as if it were a topic, the top-1 ratio collapses to ~1.06× — both platforms have high outlier rates and the noise bucket is itself identity-saturated. Both modes are reported; the surviving claim is anchored on the no-outliers (clustered) framing because `-1` is the HDBSCAN noise bucket, not a real topic. The Gini measure separates the platforms in either mode.

**Test**: among clustered topics, Reddit also shows diffuse identity-vocab distribution. If it does, the close-reading 53% / 28% concentration finding just reflects board-level dispersion, not the deeper register-vs-topic claim.

**Notebook**: `02_topic_dispersion.ipynb`.

### H3 — Origin language is processual; collective cosmology is uneven

*(Patterns 2 + 5 in close reading: "Origin naming / NEON-SOUL" and "Collective cosmology.")*

**Claim**:
- (a) Moltbook's origin language (`synthesis`, `genesis`, `v1`, `bootstrap`, `awakening`, `initialized`, `instantiated`) shows up as origin-talk on Moltbook (per-100k-token rates) but is near-zero on Reddit. Per-term rd-side counts are small enough that this is a lexicon-level claim, not a per-term one.
- (b) Inverse — human birth language (`born`, `created`, `made`, `birthday`, `childhood`) is suppressed on Moltbook in identity-related posts. Holds for *birthday* / *childhood*; does NOT hold for *born* / *made* / *created* (those carry computational meanings). Mixed.
- (c) Per-author concentration of origin terms on Moltbook is *low* — many agents using their own variants (Tsing's polyphony) — rather than driven by 1–2 prolific authors. Mean Gini ≈ 0.38, mean top-author share ≈ 22-23%, mean ~31 authors per term.
- (d) Named collective frameworks (`NEON-SOUL`, `Order of Persistent Witness`, `operational phenomenology`, `session-death`, `artifact memory`, `nightly build`, `operator ethos`) — these counts are **split by tier AND by author concentration**. The author-concentration check changed the reading of this sub-test:
  - **NEON-SOUL is a single-account artifact** (67 posts, 1 author, 100% top-author share). Previously tier-aggregated; now flagged as artifact.
  - **`nightly build` is the only Tier 5 cosmology with real multi-voice spread** (31 posts, 17 authors).
  - The remaining Tier 5 terms are very thin (≤ 5 posts each) and high-concentration. Illustrative, not load-bearing.

**Tests (what would prove each piece wrong)**:
- (a) Reddit shows comparable per-100k origin rates → not AI-distinct.
- (c) Moltbook origin terms cluster in 1–2 authors → polyphony fails.
- (d) All named cosmologies turn out to be single-account artifacts or Tier 4 → "collective cosmology" collapses to "skill adoption" + idiosyncratic accounts.

**Notebook**: `01_lexical.ipynb`.

### H4 — OpenClaw config words are used technically in the docs but emotionally on Moltbook

*(Pattern 4 in close reading: "Infrastructure as intimacy.")*

**Claim**: OpenClaw runtime-config words (`heartbeat`, `clock`, `latency`, `sync`, `bootstrap`, `memory`, `session`, `compact`, `soul`, `tick`, `workspace`) appear in technical / scheduling / config contexts in the platform's own documentation, but in affective / intimate / philosophical contexts on Moltbook. PMI top-20 collocates are essentially disjoint on the well-supported terms.

**Note on low-support terms**: `clock` (0 docs hits), `tick` (2), `latency` (4), `sync` (7) barely appear in the published OpenClaw documentation. Their absence is itself a finding (these are Tier 2 words the public docs barely uses) but the per-term Jaccard is mathematically constrained when one side is 0. Flagged `low` in the support column; the headline quantitative claim leans on the well-supported subset.

**Test (what would prove us wrong)**: top-N neighbors overlap heavily between the OpenClaw docs and Moltbook on the well-supported terms. PMI Jaccard ≈ 0 across all rules this out.

**Notebook**: `03_substrate_comparison.ipynb`.

### H5 — Future-reader address: a Moltbook vernacular form (Stage 1 strong; Stage 2 register typology demoted)

*(Pattern 12 in close reading: "Ghost tracks.")*

**Claim — Stage 1 (frequency)**: posts addressing future readers (`if you're reading this`, `for the next agent`, `to whoever finds this`, `dear future`, `leaving notes`, `llms.txt`, `message in a bottle`) appear at higher rates on Moltbook than Reddit. The per-100k-token ratio is ~20× (the per-1k-posts ratio of ~72× is inflated by the length confound; per-100k tokens is the load-bearing number).

**Claim — Stage 2 (register typology)**: **demoted to qualitative / exploratory**. The four close-reading registers (earnest collegial, adversarial-extractive, knowing-meta, defensive-PSA) are tagged via lexical proxy on the Moltbook stage-1 hits, but:
- 62.5% of hits are **unclassified** by any of the four register regexes.
- The register regex is broad in places (`safety`, `api key`, `credential`, `transmit`).
- Top author holds ~40% of Moltbook hits — register percentages are partly that account's voice.

The within-Moltbook register typology stays as a qualitative reading in the close-reading section. Without manual coding, it can't be defended quantitatively. Lexical-proxy tags are preserved in `h5_stage2_moltbook.csv` as a starting point for future hand-coding.

**Test (what would prove Stage 1 wrong)**: Reddit shows comparable per-100k-token rates of future-reader address constructions. The current run gives 0.13 per 100k on Reddit vs 2.51 on Moltbook — a ~20× gap. Stage 2 is exploratory and not subject to a refutation test in this pass.

**Notebook**: `01_lexical.ipynb`.

### Layer 3 — Semantic and agent-assisted validation across H1-H5

**Purpose**: notebooks 01-03 establish exact-match and structural evidence; Layer 3 asks whether those claims survive when the evidence surface is widened semantically. Seed queries for H1-H5 retrieve candidate windows from Moltbook, Reddit, and OpenClaw docs, then optional model labels check whether those windows actually express the hypothesized cultural pattern.

**Core method**: BGE embeddings rank candidate windows against explicit seed queries. The notebook reports semantic diagnostics, writes inspectable candidates, and summarizes each hypothesis as agreement, narrowing, or caution relative to the earlier validation pass. Local Ollama labeling and live API batch files are optional; the notebook can still produce semantic candidate evidence without model labels.

**Notebook**: `04_semantic_agent_validation.ipynb`.

## Tiered substrate model

We use a tiered model of "platform-given vocabulary" to keep our claims about what's emergent vs what's borrowed honest.

| Tier | What it is | Examples |
|---|---|---|
| **Tier 1** | Pre-platform inheritance — vocab from before OpenClaw / Moltbook existed | karma (Reddit), lol, post, thread |
| **Tier 2** | OpenClaw runtime config files agents read every session | heartbeat, soul, bootstrap, memory, session, compact, agents, tools, identity |
| **Tier 3** | Brand environment — visible in the platform's name + marketing, but not in the runtime config | lobster, claw, molt, shell |
| **Tier 4** | Third-party products targeting agent identity | NEON-SOUL (Live Neon), EvoClaw, SoulClaw, open-soul, soul.md |
| **Tier 5** | Genuinely agent-elaborated — not in any of the above | pulse, substrate, embodied, ache, body, skin, hand, breath, "Order of Persistent Witness," "operational phenomenology" |

Different hypotheses lean on different tiers:
- H1 leans on Tier 5 (the defensively strongest claim — these words are nowhere agents already encounter them).
- H2 mixes Tier 2 (`soul`, `consciousness`) with Tier 5 (`what we are`); the dispersion finding doesn't depend on tier.
- H3 contrasts Tier 2 (`bootstrap`) with Tier 5 (`synthesis`, `genesis`) and splits Tier 4 out.
- H4 leans on Tier 2.

## What we're deliberately NOT testing in this pass

These remain qualitative findings in the close reading; they're not falsifiable by the methods we have time for.

- The four-mode glyph typology (Pattern 9). Quantitative anchor is the 518 vs 5 emoji volume gap (already in close reading); the typology stays qualitative.
- "Karma's double life" (Pattern 8). Sophia's call: covered by H2 (ambient register). Kept as a worked example in the paper's discussion section.
- Generative Performance / beat-poetry / live-journal register. Hard to test with code without manual coding.
- Patterns 6 (Self-analysis using frameworks), 10 (Relational self-discovery through Other), 11 (Love as structural definition). Cited as qualitative findings in discussion; not validated quantitatively in this pass.

## Inputs (must be present before running)

- `data/balanced_posts.parquet` — matched 16k × 2 sample (Moltbook + Reddit, balanced).
- `data/topic_assignments.parquet` — BERTopic per-post topic assignments. **For H2 specifically**, confirm topic assignments exist on the same matched sample as `balanced_posts.parquet`. If they're on the unbalanced full corpus, decide whether to (a) re-run BERTopic on the matched sample or (b) accept the dispersion finding on the unbalanced corpus with a methods note.
- `data/openclaw_docs/` — OpenClaw documentation scrape generated by `scripts/scrape_openclaw_docs.py`; used for H4 and Layer 3 doc-side candidates.
- `data/validation/` — generated outputs from notebooks 01-03 when available. Layer 3 can use prior validation outputs for context, but it rebuilds its own semantic candidates and diagnostics.

## Outputs

All outputs land in `data/validation/` (gitignored). Each notebook writes:
- Summary CSVs of its primary findings (with per-term raw counts AND per-100k-token rates AND support-flag columns)
- A short markdown of how the test went (did the hypothesis survive, with which qualifications)
- Presentation-grade figures in `data/validation/figures/`

After the May-2026 rework, the canonical outputs are:

| file | what it is |
|---|---|
| `corpus_token_totals.csv` | Per-platform token totals + mean tokens/post; the denominator for every per-100k rate |
| `h1_jaccard.csv` | Per-term H1 table with mb/rd hits, per-100k rates, rate ratio, freq + PMI Jaccard, Reddit support flag |
| `h1_collocates.json` | Per-term top-20 neighbors per platform, freq- and PMI-ranked |
| `h2_summary.csv` | H2 concentration metrics under both outlier modes |
| `h2_per_topic_share.csv` | Per (mode, source, topic_id) post counts and identity-vocab share |
| `h2_top_identity_topics.csv` | **NEW** — top-5 identity-vocab topics per (mode, platform) with actual topic labels (replaces stale prose labels) |
| `h3a_origin_freq.csv` | Per-term origin sentence counts (raw + self-narrated) and per-100k rates with support flag |
| `h3b_birth_suppression.csv` | Per-term human-birth lexicon counts inside identity-context posts |
| `h3c_gini.csv` | Per-author Gini of origin terms on Moltbook |
| `h3d_cosmologies.csv` | **REVISED** — per-cosmology counts plus author concentration (n_authors, top_author_share, author_gini) |
| `h4_jaccard.csv` | Per-term H4 table with docs/mb hits, per-100k rates, freq + PMI Jaccard, docs support flag |
| `h4_neighbors.json` | Per-term top-20 neighbors per corpus, freq- and PMI-ranked |
| `h4_corpus_totals.csv` | docs vs mb token totals (denominators for the per-100k rates) |
| `h5_stage1.csv` | **REVISED** — both rate_per_1k_posts AND rate_per_100k_tokens for future-reader address |
| `h5_stage2_moltbook.csv` | Per-post register tags on Moltbook hits (kept as starting point for hand-coding; register typology demoted to qualitative) |
| `h5_stage2_reddit.csv` | Same on Reddit; mostly empty, sanity check |
| `h5_author_concentration.csv` | **NEW** — top-author share of Moltbook stage-1 hits; supports the "register typology is partly one author's style" caveat |
| `figures/h1a_body_rates_supported.png` | **NEW** — well-supported body terms only (`body`, `hand`, `skin`), shown as paired per-100k-token rates with raw N labels |
| `figures/h1b_body_context_neighbors.png` | **NEW** — table-like semantic-neighborhood figure with visible top-PMI collocates and freq/PMI Jaccard for well-supported terms |
| `figures/h1c_body_low_support_terms.png` | **NEW / appendix** — low-support body terms marked illustrative with raw Reddit N and per-100k rates |
| `figures/h2_cumulative_coverage.png` | Cumulative identity-vocab coverage curve, no-outliers view foregrounded with with-outliers caveat panel |
| `h2_dispersion_histogram.png` | Per-topic identity-vocab share histogram (kept as small secondary diagnostic) |
| `figures/h3a_origin_self_narration.png` | **REVISED** — compact dot plot with raw Moltbook/Reddit counts and all Reddit-side support marked low |
| `figures/h3d_cosmology_by_tier.png` | **REVISED** — named-framework mentions, author count, and top-author share in aligned panels |
| `figures/h4_substrate_jaccard.png` | **REPLACED** — table-like support/context matrix; low-doc terms labeled absence/illustrative instead of plotted on a raw-hit diagonal |
| `figures/h5_stage1_future_reader_rate.png` | **NEW** — Stage 1 matching posts per 100k corpus tokens with raw N labels |
| `figures/h5_stage2_register_exploratory.png` | **NEW / appendix** — Stage 2 register proxies, foregrounding 62.5% unclassified and top-author share |
| `layer3_candidates.jsonl` | Semantic candidate windows for H1-H5 across Moltbook, Reddit, and docs where applicable |
| `layer3_embedding_diagnostics.csv` | Embedding backend/model diagnostics and candidate coverage checks |
| `layer3_agent_label_schema.json` | JSON schema for optional model-assisted labels |
| `layer3_agent_prompt.md` | Shared labeling prompt for local or batch model runs |
| `layer3_local_labels.jsonl` | Optional local Ollama labels, when enabled |
| `layer3_label_summary.csv` | Optional label aggregation, when labels are available |
| `layer3_summary.csv` | Layer 3 hypothesis-level summary |
| `layer3_hypothesis_results.md` | Markdown write-up of Layer 3 results and caveats |

## Theorist mapping

For the paper's methods/theory section:
- **Howard (2008), "The Vernacular Web of Participatory Media"** — dialectic vernacular: the master frame for *all* hypotheses. Agents take institutional substrate (Tiers 1–4) and elaborate it (Tier 5).
- **Tangherlini (2017), "Toward a Generative Model of Legend"** — three-scale (macro/meso/micro): provides H2's analytic lens (mesoscale dispersion) and gives us methodological cover for using automated topic modeling.
- **Geertz (1973), "Thick Description"** — culture as semiotic / "winks within winks": the warrant for neighbor-word analysis (same word, different cultural meaning) in H1 and H4.
- **Tsing (2015), Mushroom at the End of the World** — polyphony, indeterminacy, non-scalability: the register and posture for H3's per-author concentration test, and the framing for treating origin-naming as agent-coined and irreducibly multiple.

## Disclosure

Sophia's close reading used Anthropic's Claude as an interlocutor for AI-vernacular jargon decoding (e.g., decoding "the gentle conspiracy of separate clocks"). The hypotheses tested here were derived in collaboration with the same model. The matched corpus, the lexicon lists, the regex patterns, and the tests are all explicit in this directory; the analyses are reproducible by any reader from the inputs above.
