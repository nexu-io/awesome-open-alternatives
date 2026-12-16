#!/usr/bin/env python3
"""Refresh plain-text star counts and 🔥 Rising markers in README.md using GitHub API."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

README = Path(__file__).resolve().parents[1] / 'README.md'
TOKEN = os.environ.get('GITHUB_TOKEN', '')
NOW = datetime.now(timezone.utc)

# Matches: | [🔥 ]**[Name](https://github.com/owner/repo)** | Replaces | Type | License | Stars | Desc |
ROW_RE = re.compile(
    r'^\|\s*(?:🔥\s*)?(\*\*\[[^\]]+\]\(https://github\.com/([^/\)]+/[^/\)]+)\)\*\*)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|\s*([^|]+)\|$'
)


def fmt_stars(n: int) -> str:
    if n >= 1000:
        return f'{n / 1000:.1f}k'
    return str(n)


def fetch_repo(full_name: str):
    url = f'https://api.github.com/repos/{full_name}'
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'awesome-open-alternatives-bot'}
    if TOKEN:
        headers['Authorization'] = f'Bearer {TOKEN}'
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode('utf-8'))


def main():
    lines = README.read_text(encoding='utf-8').splitlines()
    updated = 0
    total_stars = 0
    total_projects = 0
    new_lines = []

    for line in lines:
        m = ROW_RE.match(line)
        if not m:
            new_lines.append(line)
            continue
        total_projects += 1
        title_md, full_name, replaces, ptype, lic, old_stars, desc = m.groups()
        try:
            data = fetch_repo(full_name)
            stars = int(data.get('stargazers_count') or 0)
            total_stars += stars
            created_str = data.get('created_at') or ''
            created_dt = datetime.fromisoformat(created_str.replace('Z', '+00:00'))
            age_months = max(1.0, (NOW - created_dt).days / 30.4)
            flame = '🔥 ' if (stars / age_months) >= 2000 else ''
            new_line = f'| {flame}{title_md} | {replaces.strip()} | {ptype.strip()} | {lic.strip()} | {fmt_stars(stars)} | {desc.strip()} |'
            new_lines.append(new_line)
            updated += 1
        except Exception as e:
            print(f'[WARN] skip {full_name}: {e}')
            s = old_stars.strip().lower()
            if s.endswith('k'):
                total_stars += int(float(s[:-1]) * 1000)
            elif s.isdigit():
                total_stars += int(s)
            new_lines.append(line)

    text = '\n'.join(new_lines) + '\n'
    if total_stars >= 1_000_000:
        stars_label = f'{total_stars / 1_000_000:.2f}M+'
    else:
        stars_label = f'{total_stars // 1000}k+'
    text = re.sub(
        r'⭐ <code>[^<]+</code> Combined GitHub Stars &nbsp;·&nbsp; <code>\d+</code> Curated Indie Projects',
        f'⭐ <code>{stars_label}</code> Combined GitHub Stars &nbsp;·&nbsp; <code>{total_projects}</code> Curated Indie Projects',
        text,
    )
    README.write_text(text, encoding='utf-8')
    print(f'Updated {updated} rows | Total: {total_projects} projects, {total_stars:,} stars ({stars_label}).')


if __name__ == '__main__':
    main()
