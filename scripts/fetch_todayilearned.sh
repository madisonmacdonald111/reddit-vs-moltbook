#!/usr/bin/env bash
# Resilient downloader for the last missing ConvoKit corpus.
# Writes a progress log to data/reddit_convokit/.todayilearned.log so the
# state survives even if the parent shell dies.
#
# Usage: bash scripts/fetch_todayilearned.sh
set -u

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$PROJECT_ROOT/data/reddit_convokit/todayilearned.corpus.zip"
LOG="$PROJECT_ROOT/data/reddit_convokit/.todayilearned.log"
URL='https://zissou.infosci.cornell.edu/convokit/datasets/subreddit-corpus/corpus-zipped/tipofmytonguepenis~-~todayilearned/todayilearned.corpus.zip'
MAX_ATTEMPTS=20

# Append timestamped lines to the log AND echo to stdout.
say() {
  printf '%s %s\n' "$(date '+%H:%M:%S')" "$*" | tee -a "$LOG"
}

say "===== fetch_todayilearned.sh starting (pid $$) ====="

attempt=0
while true; do
  attempt=$((attempt + 1))
  say ">>> attempt $attempt / $MAX_ATTEMPTS"
  rm -f "$OUT"

  # --retry-all-errors is curl's own retry; combined with our outer loop
  # we get two layers of resilience for transient network failures.
  curl -fL --retry 5 --retry-delay 5 --retry-all-errors --max-time 1800 \
    -o "$OUT" "$URL" 2>>"$LOG"
  rc=$?

  sz=$(stat -f%z "$OUT" 2>/dev/null || echo 0)
  say ">>> curl exit $rc, file size: $sz bytes"

  if [ $rc -eq 0 ] && unzip -tq "$OUT" >/dev/null 2>&1; then
    say ">>> SUCCESS at attempt $attempt — file validates as zip"
    ls -lh "$OUT" | tee -a "$LOG"
    exit 0
  fi

  say ">>> validation failed, retrying after 15s..."
  if [ $attempt -ge $MAX_ATTEMPTS ]; then
    say ">>> giving up after $MAX_ATTEMPTS attempts"
    exit 1
  fi
  sleep 15
done
