#!/usr/bin/env python3
"""Validate Agent Skills folder names and minimal SKILL.md front matter."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1] / '.agents' / 'skills'
NAME_RE = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')

def main() -> int:
    if not ROOT.is_dir():
        print(f'Missing skills directory: {ROOT}')
        return 1
    errors = []
    count = 0
    for folder in sorted(p for p in ROOT.iterdir() if p.is_dir()):
        count += 1
        md = folder / 'SKILL.md'
        if not NAME_RE.fullmatch(folder.name):
            errors.append(f'{folder.name}: invalid folder name')
        if not md.is_file():
            errors.append(f'{folder.name}: missing SKILL.md')
            continue
        text = md.read_text(encoding='utf-8')
        if not text.startswith('---\n'):
            errors.append(f'{folder.name}: missing YAML front matter')
            continue
        end = text.find('\n---\n', 4)
        if end < 0:
            errors.append(f'{folder.name}: unclosed YAML front matter')
            continue
        front = text[4:end]
        if not re.search(r'^name:\s*' + re.escape(folder.name) + r'\s*$', front, re.M):
            errors.append(f'{folder.name}: front matter name does not match folder')
        if not re.search(r'^description:\s*', front, re.M):
            errors.append(f'{folder.name}: missing description')
        if len(text.splitlines()) > 800:
            errors.append(f'{folder.name}: exceeds Antigravity per-read guidance; split skill')
    if errors:
        print('\n'.join('ERROR: ' + e for e in errors))
        return 1
    print(f'Valid: {count} skills found in {ROOT}')
    return 0

if __name__ == '__main__':
    sys.exit(main())
