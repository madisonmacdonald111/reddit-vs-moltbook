"""
Download per-subreddit corpora from Cornell ConvoKit's subreddit corpus collection.

ConvoKit hosts each subreddit as a separate `.corpus.zip` file inside an
alphabetical "grouping" directory. To find the right URL for each target,
we parse subreddit-groupings.txt (which lists every grouping like "Foo~-~Bar"
meaning "subreddits alphabetically between Foo and Bar"), find the bracket
each target falls into, and download.

Coverage cutoff: October 2018 (this is the cleanest pre-AI human baseline
for our research question about AI vernacular vs human vernacular).

Usage:
    python scripts/download_convokit_subreddits.py

Output:
    data/reddit_convokit/<subreddit>.corpus.zip   (one per available target)
    data/reddit_convokit/coverage.csv              (what we got)
"""

from __future__ import annotations
from pathlib import Path
import csv
import urllib.request
import urllib.error

BASE_URL = "https://zissou.infosci.cornell.edu/convokit/datasets/subreddit-corpus"
GROUPINGS_URL = f"{BASE_URL}/subreddit-groupings.txt"
OUT_DIR = Path("data") / "reddit_convokit"

# Same 12 targets as the Moltbook side. The 4 marked "post-2018" are unlikely
# to exist in this corpus and we'll record them as "missing" for the methods
# section.
TARGET_SUBREDDITS = [
    "AI_Agents",        # post-2018: created during the LLM era, expect missing
    "artificial",       # may exist
    "consciousness",    # may exist
    "todayilearned",
    "science",
    "explainlikeimfive",
    "offmychest",
    "shitposts",        # post-2018: probably missing
    "Showerthoughts",
    "nosleep",
    "news",
    "politics",
]


def fetch_groupings() -> list[tuple[str, str, str]]:
    """Return [(grouping_dirname, low_bound, high_bound), ...]."""
    with urllib.request.urlopen(GROUPINGS_URL) as r:
        text = r.read().decode("utf-8")
    rows = []
    for line in text.strip().splitlines():
        line = line.strip()
        if "~-~" not in line:
            continue
        low, high = line.split("~-~", 1)
        rows.append((line, low, high))
    return rows


def find_grouping(target: str, groupings: list[tuple[str, str, str]]) -> str | None:
    """Find the grouping whose alphabetical range contains `target`.
    Use case-SENSITIVE ASCII order — that's what the underlying file system
    sort is using. Lowercase letters come AFTER uppercase letters in ASCII,
    so lowercase 'todayilearned' lives in a completely different bucket than
    the uppercase 'T...' groupings.
    """
    for dirname, low, high in groupings:
        if low <= target <= high:
            return dirname
    return None


def try_download(target: str, grouping: str) -> Path | None:
    """Attempt to download {target}.corpus.zip from the given grouping.
    Returns the local path on success, None on 404.
    """
    url = f"{BASE_URL}/corpus-zipped/{grouping}/{target}.corpus.zip"
    out_path = OUT_DIR / f"{target}.corpus.zip"
    print(f"  trying {url} ...", end=" ", flush=True)
    try:
        with urllib.request.urlopen(url) as r:
            data = r.read()
        out_path.write_bytes(data)
        print(f"OK ({len(data) / 1e6:.2f} MB)")
        return out_path
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print("404 (not in this grouping)")
        else:
            print(f"HTTP {e.code}")
        return None
    except Exception as e:
        print(f"FAILED: {e}")
        return None


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Fetching groupings from {GROUPINGS_URL}")
    groupings = fetch_groupings()
    print(f"Found {len(groupings)} groupings\n")

    results = []
    for target in TARGET_SUBREDDITS:
        print(f"r/{target}")
        grouping = find_grouping(target, groupings)
        if grouping is None:
            print(f"  no matching grouping found")
            results.append({"subreddit": target, "status": "no_grouping",
                            "size_mb": 0, "path": ""})
            continue

        print(f"  grouping: {grouping}")
        path = try_download(target, grouping)
        if path is not None:
            results.append({
                "subreddit": target, "status": "downloaded",
                "size_mb": round(path.stat().st_size / 1e6, 2),
                "path": str(path),
            })
        else:
            results.append({
                "subreddit": target, "status": "missing",
                "size_mb": 0, "path": "",
            })

    # Save coverage report.
    coverage_path = OUT_DIR / "coverage.csv"
    with open(coverage_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["subreddit", "status", "size_mb", "path"])
        writer.writeheader()
        writer.writerows(results)

    # Summary.
    print("\n=== Summary ===")
    n_ok = sum(1 for r in results if r["status"] == "downloaded")
    n_missing = len(results) - n_ok
    print(f"  downloaded: {n_ok}/{len(results)}")
    print(f"  missing:    {n_missing}/{len(results)}")
    total_mb = sum(r["size_mb"] for r in results)
    print(f"  total size: {total_mb:.1f} MB")
    print(f"\n  full report: {coverage_path}")


if __name__ == "__main__":
    main()
