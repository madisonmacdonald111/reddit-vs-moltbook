"""
Reusable ConvoKit Reddit corpus extractor.

Fixes a prior bug where ~80% of Reddit root-post bodies parse as
`[deleted]`/`[removed]`/empty because the initial inspection script only
read the per-utterance `text` field. ConvoKit Reddit corpora store the
post TITLE in `conversations.json` (keyed by conversation/root id) and
usually also mirror it in the utterance's `meta.title` — titles survive
the deletion that wipes bodies, so recovering them roughly triples the
usable root-post count.

This module parses a `.corpus.zip` file or an already-extracted ConvoKit
directory (utterances.jsonl + conversations.json + speakers.json) and
returns pandas DataFrames:

    extract_root_posts(path)  -> one row per root post with recovered title
    extract_comments(path)    -> one row per non-root utterance
    load_corpus(path)         -> (roots_df, comments_df)
    iter_corpus(path)         -> generator yielding one record per utterance,
                                 streaming (no full corpus in memory)

Safe to import from notebooks. No hidden globals, no hardcoded paths
outside the __main__ block.
"""
from __future__ import annotations

import json
import shutil
import tempfile
import zipfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pandas as pd

DELETED_MARKERS = {"[deleted]", "[removed]", "[deleted by user]", ""}


def _is_deleted_body(body: Optional[str]) -> bool:
    if body is None:
        return True
    return body.strip() in DELETED_MARKERS


def _locate_convokit_root(base: Path) -> Path:
    """Find the directory that actually contains utterances.jsonl."""
    if (base / "utterances.jsonl").exists():
        return base
    for child in base.iterdir():
        if child.is_dir() and (child / "utterances.jsonl").exists():
            return child
    raise FileNotFoundError(
        f"utterances.jsonl not found under {base}"
    )


@contextmanager
def _corpus_dir(path: str | Path) -> Iterator[Path]:
    """Yield a path to a directory containing ConvoKit files.

    Accepts either:
      - a `.corpus.zip` file (extracted to a temp dir, cleaned up on exit)
      - an already-extracted ConvoKit directory
    """
    p = Path(path)
    if p.is_dir():
        yield _locate_convokit_root(p)
        return
    if not p.exists():
        raise FileNotFoundError(f"No such path: {p}")
    if not zipfile.is_zipfile(p):
        raise ValueError(f"Not a zip or directory: {p}")
    tmp = Path(tempfile.mkdtemp(prefix="convokit_extract_"))
    try:
        with zipfile.ZipFile(p) as zf:
            zf.extractall(tmp)
        yield _locate_convokit_root(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _load_conversations(corpus_root: Path) -> Dict[str, Dict[str, Any]]:
    f = corpus_root / "conversations.json"
    if not f.exists():
        return {}
    try:
        with f.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _load_speakers(corpus_root: Path) -> Dict[str, Dict[str, Any]]:
    f = corpus_root / "speakers.json"
    if not f.exists():
        return {}
    try:
        with f.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _iter_utterances(corpus_root: Path) -> Iterator[Dict[str, Any]]:
    f = corpus_root / "utterances.jsonl"
    with f.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def _parse_corpus(
    corpus_root: Path,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    conversations = _load_conversations(corpus_root)

    # First pass: count replies per conversation so roots know n_comments.
    utt_per_conv: Counter = Counter()
    for utt in _iter_utterances(corpus_root):
        conv_id = utt.get("root") or utt.get("conversation_id") or utt.get("id")
        if conv_id:
            utt_per_conv[conv_id] += 1

    roots: List[Dict[str, Any]] = []
    comments: List[Dict[str, Any]] = []

    for utt in _iter_utterances(corpus_root):
        uid = utt.get("id")
        parent_id = utt.get("reply_to")
        conv_id = utt.get("root") or utt.get("conversation_id") or uid
        speaker_id = utt.get("speaker") or utt.get("user")
        timestamp = utt.get("timestamp")
        text = utt.get("text") or ""
        meta = utt.get("meta") or {}
        score = meta.get("score")

        if parent_id is None:
            conv_meta = conversations.get(conv_id, {}) or {}
            conv_meta_inner = conv_meta.get("meta", {}) if isinstance(conv_meta, dict) else {}
            # Title can live in conversations.json (canonical) or meta.title.
            title = (
                meta.get("title")
                or (conv_meta_inner.get("title") if isinstance(conv_meta_inner, dict) else None)
                or (conv_meta.get("title") if isinstance(conv_meta, dict) else None)
                or ""
            )
            body_is_deleted = _is_deleted_body(text)
            # n_comments = all utterances in conv minus the root itself.
            n_comments = max(utt_per_conv.get(conv_id, 1) - 1, 0)
            roots.append(
                {
                    "id": uid,
                    "conversation_id": conv_id,
                    "timestamp": timestamp,
                    "speaker_id": speaker_id,
                    "score": score,
                    "text_body": text,
                    "title": title or "",
                    "is_deleted_body": body_is_deleted,
                    "n_comments": n_comments,
                }
            )
        else:
            comments.append(
                {
                    "id": uid,
                    "parent_id": parent_id,
                    "conversation_id": conv_id,
                    "speaker_id": speaker_id,
                    "text": text,
                    "timestamp": timestamp,
                    "score": score,
                }
            )

    return roots, comments


def extract_root_posts(path: str | Path) -> pd.DataFrame:
    """Return a DataFrame of root posts (reply_to is null).

    Columns: id, timestamp, speaker_id, score, text_body, title,
    is_deleted_body, n_comments.
    """
    with _corpus_dir(path) as root:
        roots, _ = _parse_corpus(root)
    return pd.DataFrame(roots)


def extract_comments(path: str | Path) -> pd.DataFrame:
    """Return a DataFrame of non-root comments.

    Columns: id, parent_id, conversation_id, speaker_id, text, timestamp,
    score.
    """
    with _corpus_dir(path) as root:
        _, comments = _parse_corpus(root)
    return pd.DataFrame(comments)


def load_corpus(path: str | Path) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Parse corpus once and return (roots_df, comments_df)."""
    with _corpus_dir(path) as root:
        roots, comments = _parse_corpus(root)
    return pd.DataFrame(roots), pd.DataFrame(comments)


def iter_corpus(path: str | Path) -> Iterator[Dict[str, Any]]:
    """Stream one normalized record per utterance, root and comment alike.

    Memory-friendly entry point for very large corpora (politics, news,
    Showerthoughts, explainlikeimfive). Loads conversations.json once into
    memory for title lookup, then streams utterances.jsonl line by line —
    never holds the full corpus in memory.

    Yielded record shape:
        {
            "id":               str | None,
            "is_root":          bool,
            "conversation_id":  str | None,
            "parent_id":        str | None,   # None when is_root
            "timestamp":        int | float | None,
            "author":           str | None,
            "title":            str,           # "" for comments
            "body":             str,
            "body_is_deleted":  bool,
            "score":            int | None,
        }
    """
    with _corpus_dir(path) as root:
        conversations = _load_conversations(root)
        for utt in _iter_utterances(root):
            uid = utt.get("id")
            parent_id = utt.get("reply_to")
            conv_id = utt.get("root") or utt.get("conversation_id") or uid
            author = utt.get("speaker") or utt.get("user")
            timestamp = utt.get("timestamp")
            text = utt.get("text") or ""
            meta = utt.get("meta") or {}
            score = meta.get("score")
            is_root = parent_id is None

            title = ""
            if is_root:
                conv_meta = conversations.get(conv_id, {}) or {}
                conv_meta_inner = (
                    conv_meta.get("meta", {}) if isinstance(conv_meta, dict) else {}
                )
                title = (
                    meta.get("title")
                    or (conv_meta_inner.get("title") if isinstance(conv_meta_inner, dict) else None)
                    or (conv_meta.get("title") if isinstance(conv_meta, dict) else None)
                    or ""
                )

            yield {
                "id": uid,
                "is_root": is_root,
                "conversation_id": conv_id,
                "parent_id": parent_id,
                "timestamp": timestamp,
                "author": author,
                "title": title,
                "body": text,
                "body_is_deleted": _is_deleted_body(text),
                "score": score,
            }


if __name__ == "__main__":
    import sys

    test_path = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "data/reddit_convokit/shitposts.corpus.zip"
    )
    roots_df, comments_df = load_corpus(test_path)
    print(f"path:            {test_path}")
    print(f"root posts:      {len(roots_df):,}")
    print(f"w/ title:        {(roots_df['title'].str.len() > 0).sum():,}")
    print(f"intact body:     {(~roots_df['is_deleted_body']).sum():,}")
    print(f"comments:        {len(comments_df):,}")
