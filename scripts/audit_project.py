#!/usr/bin/env python3
"""Read-only source-tree inventory for a project adaptation audit.

This script lists file paths, sizes, extension counts and known manifest paths.
It does not read source contents, inspect environment values, execute project code,
run git commands, or access credentials. Review output before sharing it.
"""
from __future__ import annotations
import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

IGNORE_DIRS = {
    '.git', 'node_modules', '.venv', 'venv', '__pycache__', '.pytest_cache',
    '.mypy_cache', '.ruff_cache', '.next', '.nuxt', '.turbo', 'dist', 'build',
    'target', 'vendor', 'coverage', '.idea', '.gradle', 'Pods', 'DerivedData',
    'site-packages', '.tox', '.cache', 'out', 'tmp', 'temp'
}
SECRET_FILENAMES = {
    '.env', '.env.local', '.env.production', '.npmrc', '.pypirc',
    'id_rsa', 'id_ed25519', 'credentials.json', 'service-account.json'
}
MANIFEST_NAMES = {
    'package.json', 'pnpm-lock.yaml', 'yarn.lock', 'package-lock.json',
    'pyproject.toml', 'requirements.txt', 'poetry.lock', 'Pipfile', 'Pipfile.lock',
    'Cargo.toml', 'Cargo.lock', 'go.mod', 'go.sum', 'composer.json', 'composer.lock',
    'pom.xml', 'build.gradle', 'build.gradle.kts', 'settings.gradle',
    'Gemfile', 'Gemfile.lock', 'pubspec.yaml', 'Podfile', 'Package.swift',
    'Dockerfile', 'docker-compose.yml', 'compose.yaml', 'Makefile',
    'tauri.conf.json', 'vite.config.ts', 'next.config.js', 'next.config.ts',
    'angular.json', 'svelte.config.js', 'manage.py', 'alembic.ini'
}
LANG_EXT = {
    '.py': 'Python', '.js': 'JavaScript', '.jsx': 'JavaScript/React',
    '.ts': 'TypeScript', '.tsx': 'TypeScript/React', '.rs': 'Rust',
    '.go': 'Go', '.java': 'Java', '.kt': 'Kotlin', '.cs': 'C#',
    '.php': 'PHP', '.rb': 'Ruby', '.swift': 'Swift', '.dart': 'Dart',
    '.vue': 'Vue', '.svelte': 'Svelte', '.html': 'HTML', '.css': 'CSS',
    '.scss': 'SCSS', '.sql': 'SQL', '.sh': 'Shell', '.ps1': 'PowerShell',
    '.yml': 'YAML', '.yaml': 'YAML', '.json': 'JSON', '.toml': 'TOML'
}

def is_secret_path(path: Path) -> bool:
    low = path.name.lower()
    return low in SECRET_FILENAMES or low.startswith('.env.') or 'secret' in low or 'credential' in low

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default='.', help='Repository root (default: current directory)')
    parser.add_argument('--out', default='project-inventory.json', help='JSON output path')
    parser.add_argument('--max-files', type=int, default=100000, help='Maximum paths to report')
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        parser.error(f'Not a directory: {root}')

    ext_counts: Counter[str] = Counter()
    language_counts: Counter[str] = Counter()
    manifests: list[str] = []
    paths: list[dict] = []
    skipped_secret_count = 0
    total_bytes = 0
    truncated = False

    for current, dirs, files in __import__('os').walk(root):
        current_path = Path(current)
        dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and not d.startswith('.git'))
        for filename in sorted(files):
            p = current_path / filename
            try:
                rel = p.relative_to(root).as_posix()
                if is_secret_path(p):
                    skipped_secret_count += 1
                    continue
                st = p.stat()
            except (OSError, ValueError):
                continue
            ext = p.suffix.lower()
            ext_counts[ext or '[no extension]'] += 1
            if ext in LANG_EXT:
                language_counts[LANG_EXT[ext]] += 1
            if filename in MANIFEST_NAMES:
                manifests.append(rel)
            if len(paths) >= args.max_files:
                truncated = True
                dirs[:] = []
                break
            paths.append({'path': rel, 'bytes': st.st_size})
            total_bytes += st.st_size
        if truncated:
            break

    result = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'root': str(root),
        'mode': 'read-only path inventory; no source contents read; no code executed',
        'file_count_reported': len(paths),
        'total_bytes_reported': total_bytes,
        'truncated': truncated,
        'secret_like_paths_skipped': skipped_secret_count,
        'extension_counts': dict(ext_counts.most_common()),
        'language_counts': dict(language_counts.most_common()),
        'manifest_paths': sorted(manifests),
        'files': paths,
    }
    output = Path(args.out)
    if not output.is_absolute():
        output = Path.cwd() / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f'Inventory written: {output}')
    print(f'Files listed: {len(paths)} | secret-like paths skipped: {skipped_secret_count} | truncated: {truncated}')
    print('No source contents were read and no project commands were executed.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
