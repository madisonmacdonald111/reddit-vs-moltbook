"""
Download the SimulaMet/moltbook-observatory-archive dataset locally,
restricted to the locked study window.

Why the date filter:
The Hugging Face dataset is continuously updated by upstream observers, so
naively running snapshot_download would pull whatever is current at runtime
— and silently extend our corpus window every time anyone re-runs the
script. That would invalidate every analysis result based on a fixed
window. To prevent this, the script generates an explicit allow-list of
parquet patterns covering only the dates inside our locked window
[START_DATE, CUTOFF_DATE], and HF only sends those files.

Why the snapshot at all:
Moltbook was acquired by Facebook. The HF archive is currently public
(MIT license) but may go private. This script defensively pulls every
in-window file so we have a local copy that can't be revoked upstream.

Locked window: 2026-01-28 → 2026-04-07 (~70 days). Treat any extension
as a methodological change, then re-run every downstream analysis.

Usage:
    python scripts/download_moltbook_archive.py

Output:
    data/moltbook_archive_raw/   (parquet files within the locked window)
"""

from datetime import date, timedelta
from pathlib import Path
from huggingface_hub import snapshot_download

REPO_ID = "SimulaMet/moltbook-observatory-archive"
OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "moltbook_archive_raw"

# Locked study window. Do NOT edit these without treating the change as a
# methodological revision and re-running every downstream analysis.
START_DATE = date(2026, 1, 28)
CUTOFF_DATE = date(2026, 4, 7)


def generate_allow_patterns(start: date, end: date) -> list[str]:
    """Build the allow-list of glob patterns for snapshot_download.

    For each date in [start, end], include any parquet file named
    {YYYY-MM-DD}.parquet under any directory in the repo. Also include
    a small set of repo metadata files (README, dataset card, etc.) so
    the local copy is self-describing.
    """
    patterns: list[str] = []
    current = start
    while current <= end:
        patterns.append(f"**/{current.isoformat()}.parquet")
        current += timedelta(days=1)
    # Repo metadata: include the dataset card and gitattributes so the
    # local snapshot can be re-cited and re-uploaded if needed.
    patterns.extend(["README.md", "*.md", ".gitattributes"])
    return patterns


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    allow_patterns = generate_allow_patterns(START_DATE, CUTOFF_DATE)
    n_dates = (CUTOFF_DATE - START_DATE).days + 1
    print(
        f"Downloading {REPO_ID} -> {OUT_DIR}\n"
        f"Window: {START_DATE} -> {CUTOFF_DATE} ({n_dates} days)\n"
        f"Patterns: {len(allow_patterns)} ({n_dates} parquet date globs + "
        f"{len(allow_patterns) - n_dates} metadata)"
    )

    local_path = snapshot_download(
        repo_id=REPO_ID,
        repo_type="dataset",
        local_dir=str(OUT_DIR),
        allow_patterns=allow_patterns,
    )
    print(f"Done. Local path: {local_path}")

    total_bytes = sum(f.stat().st_size for f in Path(local_path).rglob("*") if f.is_file())
    print(f"Total size: {total_bytes / 1e9:.2f} GB")

    # Sanity check: verify nothing dated after the cutoff is on disk.
    leaked = []
    for parquet in Path(local_path).rglob("*.parquet"):
        stem = parquet.stem  # e.g. "2026-04-07"
        try:
            d = date.fromisoformat(stem)
        except ValueError:
            continue
        if d > CUTOFF_DATE or d < START_DATE:
            leaked.append(parquet)
    if leaked:
        print(
            f"\n!!! WARNING: {len(leaked)} files outside the locked window "
            f"are present on disk. This should not happen. Files:"
        )
        for f in leaked[:10]:
            print(f"  {f}")
    else:
        print(f"\nWindow integrity check passed: all parquet files are within {START_DATE}..{CUTOFF_DATE}.")


if __name__ == "__main__":
    main()
