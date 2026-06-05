"""Fetch OpenClaw documentation into data/openclaw_docs/.

Downloads a tarball of the public openclaw/openclaw repo, walks the
extracted tree, and writes:
- data/openclaw_docs/<slug>.txt — every .md/.mdx/.rst/.prose file outside
  vendor/ and other build/dependency directories. This is the prose corpus
  used for the H4 neighbor analysis.
- data/openclaw_configs/<slug>.<ext> — every .json/.yaml/.yml/.toml file
  outside the skipped directories. These are kept for the config-key audit
  only. They are NOT folded into the neighbor analysis (their key/value structure would
  pollute the docs-side neighbor distributions).
- data/openclaw_docs/manifest.json — one entry per source: repo_path
  (or url for the Wikipedia overview), source_type, category ('prose' or
  'config'), fetched_at, sha256, file, and n_chars / n_bytes.

Re-runnable: clears both output directories before writing so leftovers
from earlier scrapes do not survive. The Wikipedia overview is fetched
separately via HTTP and tagged 'neutral_overview'.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

import requests
import trafilatura

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = REPO_ROOT / 'data' / 'openclaw_docs'
CONFIGS_DIR = REPO_ROOT / 'data' / 'openclaw_configs'

REPO_OWNER = 'openclaw'
REPO_NAME = 'openclaw'
REPO_REF = 'main'
TARBALL_URL = (
    f'https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/tarball/{REPO_REF}'
)

WIKIPEDIA_URL = 'https://en.wikipedia.org/wiki/OpenClaw'

# Prose extensions feed the neighbor analysis. Config extensions feed the
# audit only — see module docstring and the H4 notebook for the rationale.
PROSE_EXTS = {'.md', '.mdx', '.rst', '.prose'}
CONFIG_EXTS = {'.json', '.yaml', '.yml', '.toml'}

# Skip bundled deps and build/test artifacts that would not be read by a
# human consulting the docs. `vendor/` is the big one (~173 .md files).
# `test/` and `test-fixtures/` are test inputs (prompt snapshots, expected
# outputs); they're platform language but in a synthetic-conversation
# register that's closer to Moltbook than to docs and would muddy H4.
SKIP_DIRS = {'vendor', 'node_modules', '.git', 'test', 'test-fixtures'}

# Files to skip even though their extension matches. CHANGELOG.md is ~1.8 MB
# of auto-generated release-note prose ("fix: ...", "feat: ..."), which
# would dominate the unigram baseline and load the docs side with
# version-control vocabulary that isn't part of the platform's normative
# documentation. The strict rel-path match is intentional:
# this only matches a top-level CHANGELOG.md, not a sub-package CHANGELOG.
SKIP_FILES = {'CHANGELOG.md'}

UA = 'INFO230-Final-Project/1.0 (research; alhassanmoe@gmail.com)'


def slugify_path(p: str) -> str:
    s = re.sub(r'[^a-z0-9]+', '-', p.lower()).strip('-')
    return s[:160]


def slugify_url(url: str) -> str:
    s = re.sub(r'^https?://', '', url)
    s = re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
    return s[:160]


def in_skip_dir(rel_path: str) -> bool:
    return any(part in SKIP_DIRS for part in rel_path.split('/'))


def in_skip_files(rel_path: str) -> bool:
    return rel_path in SKIP_FILES


def fetch_wikipedia(url: str) -> tuple[str, str]:
    raw = requests.get(url, headers={'User-Agent': UA}, timeout=30)
    raw.raise_for_status()
    text = trafilatura.extract(
        raw.text, include_comments=False, include_tables=False
    ) or ''
    return text, hashlib.sha256(raw.content).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(__doc__ or '').split('\n')[0]
    )
    parser.add_argument(
        '--skip-wikipedia',
        action='store_true',
        help='Skip the Wikipedia neutral-overview fetch (useful when offline).',
    )
    args = parser.parse_args(argv)

    # Reset both output directories so the on-disk state matches what was
    # actually written this run. The notebook reads through the manifest, but
    # leaving stale files behind would be confusing for a human inspecting the
    # directory.
    for d in (DOCS_DIR, CONFIGS_DIR):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    print(f'fetching tarball: {TARBALL_URL}', file=sys.stderr)
    r = requests.get(
        TARBALL_URL, headers={'User-Agent': UA}, timeout=180
    )
    r.raise_for_status()
    tar_bytes = r.content
    print(f'tarball: {len(tar_bytes):,} bytes', file=sys.stderr)

    manifest: list[dict] = []
    n_prose = 0
    n_config = 0

    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode='r:gz') as tar:
        # GitHub tarballs prefix every entry with <owner>-<repo>-<sha>/.
        # Strip that so the relative path reads like the repo layout.
        prefix = None
        for m in tar.getmembers():
            if m.isdir() and '/' not in m.name.rstrip('/'):
                prefix = m.name.rstrip('/') + '/'
                break
        if prefix is None:
            print('FAIL: could not infer tarball prefix', file=sys.stderr)
            return 1

        for m in tar.getmembers():
            if not m.isfile():
                continue
            if not m.name.startswith(prefix):
                continue
            rel = m.name[len(prefix):]
            if not rel or in_skip_dir(rel) or in_skip_files(rel):
                continue
            ext = Path(rel).suffix.lower()
            if ext not in PROSE_EXTS and ext not in CONFIG_EXTS:
                continue

            f = tar.extractfile(m)
            if f is None:
                continue
            content = f.read()
            sha = hashlib.sha256(content).hexdigest()
            slug = slugify_path(rel)
            now = datetime.now(timezone.utc).isoformat()

            if ext in PROSE_EXTS:
                try:
                    text = content.decode('utf-8')
                except UnicodeDecodeError:
                    text = content.decode('utf-8', errors='replace')
                out_path = DOCS_DIR / f'{slug}.txt'
                out_path.write_text(text, encoding='utf-8')
                manifest.append({
                    'repo_path':   rel,
                    'source_type': 'primary',
                    'category':    'prose',
                    'fetched_at':  now,
                    'sha256':      sha,
                    'file':        out_path.name,
                    'n_chars':     len(text),
                })
                n_prose += 1
            else:
                out_path = CONFIGS_DIR / f'{slug}{ext}'
                out_path.write_bytes(content)
                manifest.append({
                    'repo_path':   rel,
                    'source_type': 'primary',
                    'category':    'config',
                    'fetched_at':  now,
                    'sha256':      sha,
                    'file':        out_path.name,
                    'n_bytes':     len(content),
                })
                n_config += 1

    if not args.skip_wikipedia:
        try:
            text, sha = fetch_wikipedia(WIKIPEDIA_URL)
            slug = slugify_url(WIKIPEDIA_URL)
            out_path = DOCS_DIR / f'{slug}.txt'
            out_path.write_text(text, encoding='utf-8')
            manifest.append({
                'url':         WIKIPEDIA_URL,
                'source_type': 'neutral_overview',
                'category':    'prose',
                'fetched_at':  datetime.now(timezone.utc).isoformat(),
                'sha256':      sha,
                'file':        out_path.name,
                'n_chars':     len(text),
            })
            n_prose += 1
            print(f'  OK    {out_path.name}  ({len(text):,} chars)',
                  file=sys.stderr)
        except Exception as e:
            print(f'  SKIP  {WIKIPEDIA_URL}\n        {e}', file=sys.stderr)
            manifest.append({
                'url':         WIKIPEDIA_URL,
                'source_type': 'neutral_overview',
                'category':    'prose',
                'error':       str(e),
            })

    (DOCS_DIR / 'manifest.json').write_text(json.dumps(manifest, indent=2))

    prose_chars = sum(
        m.get('n_chars', 0) for m in manifest
        if m.get('category') == 'prose' and 'file' in m
    )
    print(
        f'\nprose:  {n_prose} files, {prose_chars:,} chars '
        f'(neighbor analysis corpus)',
        file=sys.stderr,
    )
    print(
        f'config: {n_config} files (audited separately, not in neighbor corpus)',
        file=sys.stderr,
    )
    return 0


if __name__ == '__main__':
    sys.exit(main())
