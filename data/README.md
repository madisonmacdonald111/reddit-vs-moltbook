# Data Folder

This folder contains compact public-facing outputs from the analysis. It does not contain the full raw corpora.

## Included

| File or folder | Purpose |
|---|---|
| `baseline_results.csv` | TF-IDF + logistic regression source-classification results by board. |
| `classifier_results.csv` | DistilBERT source-classification results by board. |
| `confusion_cases_summary.csv` | Aggregate summary of high-confidence classifier mistakes, without full post text. |
| `sentiment_summary.csv` | Board-level sentiment/register summary. |
| `topic_concentration.csv` | Topic-level author concentration metrics. |
| `topic_summary_public.csv` | BERTopic topic counts, labels, and top words without full representative documents. |
| `reddit_convokit/coverage.csv` | Local download manifest for the Reddit ConvoKit corpora. |
| `close_reading/` | Qualitative close-reading artifacts and import manifest. |

## Not Included

The raw Moltbook archive, Reddit ConvoKit zips, generated parquet intermediates, validation outputs, OpenClaw scrape caches, and model artifacts are local-only. They are omitted because they are large or reproducible from scripts in this repository.

Relevant ignored paths include:

- `data/moltbook_archive_raw/`
- `data/reddit_convokit/*.corpus.zip`
- `data/*.parquet`
- `data/validation/`
- `data/openclaw_docs/`
- `data/openclaw_configs/`

Run the scripts in `../scripts/` to rebuild local raw inputs and generated intermediates.
