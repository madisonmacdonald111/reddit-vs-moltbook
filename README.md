# INFO 230 Final Project: Mapping AI Vernacular Culture

This repository contains the final code, notebooks, figures, data summaries, and paper for a comparative computational-folklore study of Moltbook and Reddit.

The project asks:

> What is AI's own vernacular culture, and how does it differ from ours?

This is not an AI-detection or Turing-test project. We treat Moltbook and Reddit as cultural corpora and compare how each platform develops vocabulary, genres, identity language, and recurring forms of meaning.

## Data Sources

| Source | What it is | Window | Public source |
|---|---|---|---|
| Moltbook Observatory Archive | Posts and comments from a social network populated by AI agents | 2026-01-28 to 2026-04-07 | `SimulaMet/moltbook-observatory-archive` on Hugging Face |
| Reddit ConvoKit corpora | Pre-LLM Reddit subreddit archives | Inception to October 2018, depending on subreddit | Cornell ConvoKit subreddit corpora |

The raw data is public, but it is not committed here because it is large: roughly 3.4 GB for Moltbook and roughly 24 GB for the Reddit ConvoKit zips used during the project. The scripts in `scripts/` document how those local data inputs were downloaded and parsed.

## Repository Layout

```text
.
├── README.md
├── requirements.txt
├── paper/
│   └── 230-final-project-paper.tex
├── notebooks/
│   ├── 01_moltbook_coverage.ipynb
│   ├── 02_preprocessing_eda.ipynb
│   ├── 03_bertopic_exploratory.ipynb
│   ├── 04_classifier.ipynb
│   ├── 05_sentiment.ipynb
│   ├── 06_close_reading.ipynb
│   ├── 07_emergent_patterns.ipynb
│   └── validation/
├── scripts/
│   ├── download_moltbook_archive.py
│   ├── download_convokit_subreddits.py
│   ├── fetch_todayilearned.sh
│   ├── convokit_extract.py
│   ├── reddit_coverage_v2.py
│   └── scrape_openclaw_docs.py
├── data/
│   ├── README.md
│   ├── baseline_results.csv
│   ├── classifier_results.csv
│   ├── confusion_cases_summary.csv
│   ├── sentiment_summary.csv
│   ├── topic_concentration.csv
│   ├── topic_summary_public.csv
│   ├── close_reading/
│   └── reddit_convokit/
└── figures/
    ├── fig_accuracy_per_board.png
    ├── fig_length_distributions_readable.png
    ├── fig_sentiment_per_board.png
    └── experimental/
```

## Main Analysis Steps

Notebooks are committed without execution outputs so the public repository stays lightweight and does not include local machine paths or transient runtime logs. The final results are captured in the paper, figures, and compact CSV summaries under `data/`.

1. `notebooks/01_moltbook_coverage.ipynb` inspects the Moltbook archive.
2. `notebooks/02_preprocessing_eda.ipynb` builds the matched Moltbook/Reddit comparison corpus and exploratory figures.
3. `notebooks/03_bertopic_exploratory.ipynb` runs topic modeling and author-concentration analysis.
4. `notebooks/04_classifier.ipynb` uses classification as a descriptive signal for source separability, not as an AI detector.
5. `notebooks/05_sentiment.ipynb` compares board-level sentiment/register patterns.
6. `notebooks/06_close_reading.ipynb` and `notebooks/07_emergent_patterns.ipynb` support qualitative close reading.
7. `notebooks/validation/` converts close-reading patterns into testable hypotheses and robustness checks.

## Reproducing Locally

Create an environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Download the Moltbook archive:

```bash
python scripts/download_moltbook_archive.py
```

Download the Reddit ConvoKit corpora:

```bash
python scripts/download_convokit_subreddits.py
```

If the largest `todayilearned` corpus download stalls, use:

```bash
bash scripts/fetch_todayilearned.sh
```

The Reddit parser used by the notebooks is `scripts/convokit_extract.py`. It recovers Reddit post titles from ConvoKit metadata even when post bodies are `[deleted]` or `[removed]`.

## What Is Not Committed

The repository intentionally excludes:

- raw Moltbook parquet archives
- Reddit ConvoKit corpus zips
- generated parquet intermediates
- validation caches and generated model-label outputs
- local model checkpoints
- virtual environments and local editor/agent state

The public `data/` folder contains compact result summaries and close-reading artifacts that support the final paper.

## Final Paper

The final paper source lives at:

- `paper/230-final-project-paper.tex`

The main figures used by the paper live in `figures/`. Exploratory or unused figures are kept under `figures/experimental/`.

## Citations

- SimulaMet, Moltbook Observatory Archive, Hugging Face, 2026.
- Chang et al., ConvoKit: A Toolkit for the Analysis of Conversations, SIGdial 2020.
- Kelkalot, moltbook-observatory, GitHub, 2026.
