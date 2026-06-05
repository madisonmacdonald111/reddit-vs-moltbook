"""
Reddit coverage v2 — re-runs per-subreddit viability stats using
the corrected ConvoKit extractor (which recovers titles from
conversations.json instead of looking at the nonexistent
utterance.meta.title).

Streams from the .corpus.zip files in data/reddit_convokit/ without
permanently extracting any >500MB zip. Writes per-subreddit numbers
to data/reddit_convokit/usability.csv and prints a summary table.
"""
from __future__ import annotations

import csv
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

# Import the reusable extractor from the same scripts/ dir.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from convokit_extract import iter_corpus  # noqa: E402

import zipfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CORPUS_DIR = PROJECT_ROOT / "data" / "reddit_convokit"
OUT_CSV = PROJECT_ROOT / "data" / "reddit_convokit" / "usability.csv"
TMP_DIR = PROJECT_ROOT / "data" / "tmp_inspect_v2"
MIN_TODAYILEARNED_BYTES = 100 * 1024 * 1024  # 100 MB


def analyze(zip_path: Path) -> Dict[str, Any]:
    n_roots = 0
    n_roots_with_title = 0
    n_roots_usable = 0  # title present OR body not deleted
    n_roots_full_body = 0
    n_comments = 0
    title_lengths: List[int] = []
    body_lengths_nondeleted: List[int] = []
    min_ts = None
    max_ts = None
    speakers: Counter = Counter()

    for rec in iter_corpus(zip_path):
        ts = rec["timestamp"]
        if isinstance(ts, (int, float)):
            if min_ts is None or ts < min_ts:
                min_ts = ts
            if max_ts is None or ts > max_ts:
                max_ts = ts

        author = rec.get("author")
        if author and author != "[deleted]":
            speakers[author] += 1

        if rec["is_root"]:
            n_roots += 1
            title = rec["title"] or ""
            has_title = bool(title.strip())
            body_ok = not rec["body_is_deleted"]
            if has_title:
                n_roots_with_title += 1
                title_lengths.append(len(title))
            if body_ok:
                n_roots_full_body += 1
                body_lengths_nondeleted.append(len(rec["body"] or ""))
            if has_title or body_ok:
                n_roots_usable += 1
        else:
            n_comments += 1

    def _fmt_ts(ts):
        if ts is None:
            return ""
        try:
            return datetime.fromtimestamp(int(ts), tz=timezone.utc).strftime(
                "%Y-%m-%d"
            )
        except (OSError, ValueError, OverflowError):
            return str(ts)

    return {
        "subreddit": zip_path.stem.replace(".corpus", ""),
        "file_size_mb": round(zip_path.stat().st_size / (1024 * 1024), 1),
        "roots_total": n_roots,
        "roots_usable": n_roots_usable,
        "roots_with_title": n_roots_with_title,
        "roots_full_body": n_roots_full_body,
        "comments_total": n_comments,
        "median_title_len": int(statistics.median(title_lengths))
        if title_lengths
        else 0,
        "median_body_len": int(statistics.median(body_lengths_nondeleted))
        if body_lengths_nondeleted
        else 0,
        "date_min": _fmt_ts(min_ts),
        "date_max": _fmt_ts(max_ts),
        "top_speakers": ";".join(f"{u}:{c}" for u, c in speakers.most_common(10)),
    }


def main() -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    zips = sorted(CORPUS_DIR.glob("*.corpus.zip"))
    results: List[Dict[str, Any]] = []

    for zp in zips:
        size = zp.stat().st_size
        if zp.name == "todayilearned.corpus.zip" and size < MIN_TODAYILEARNED_BYTES:
            print(f"[skip] {zp.name}: partial download ({size} bytes)")
            continue
        if not zipfile.is_zipfile(zp):
            print(f"[skip] {zp.name}: not a valid zip")
            continue
        print(f"[scan] {zp.name} ({size / (1024*1024):.1f} MB)")
        try:
            res = analyze(zp)
            results.append(res)
            print(
                f"       roots={res['roots_total']:,} "
                f"usable={res['roots_usable']:,} "
                f"with_title={res['roots_with_title']:,} "
                f"full_body={res['roots_full_body']:,} "
                f"comments={res['comments_total']:,}"
            )
        except Exception as e:
            print(f"[err]  {zp.name}: {e}")

    results.sort(key=lambda r: r["roots_usable"], reverse=True)

    fieldnames = [
        "subreddit",
        "file_size_mb",
        "roots_total",
        "roots_usable",
        "roots_with_title",
        "roots_full_body",
        "comments_total",
        "median_title_len",
        "median_body_len",
        "date_min",
        "date_max",
        "top_speakers",
    ]
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in results:
            w.writerow(r)
    print(f"\nwrote {OUT_CSV}")

    # Clean up tmp dir (we never write to it, but honor the convention).
    try:
        for p in TMP_DIR.glob("*"):
            if p.is_file():
                p.unlink()
        TMP_DIR.rmdir()
    except OSError:
        pass

    print("\n=== SUMMARY (sorted by usable root posts) ===")
    hdr = (
        f"{'subreddit':<22}{'roots':>12}{'usable':>12}"
        f"{'w/title':>12}{'full_body':>12}{'comments':>14}"
    )
    print(hdr)
    print("-" * len(hdr))
    for r in results:
        print(
            f"{r['subreddit']:<22}"
            f"{r['roots_total']:>12,}"
            f"{r['roots_usable']:>12,}"
            f"{r['roots_with_title']:>12,}"
            f"{r['roots_full_body']:>12,}"
            f"{r['comments_total']:>14,}"
        )


if __name__ == "__main__":
    main()
