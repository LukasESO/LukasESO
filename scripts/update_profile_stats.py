#!/usr/bin/env python3
"""Generate self-hosted profile metric cards from GitHub's public API."""

import json
import os
import urllib.parse
import urllib.request
import xml.sax.saxutils as xml
from pathlib import Path

OWNER = "LukasESO"
API = "https://api.github.com"
ROOT = Path(__file__).resolve().parents[1]
TOKEN = os.environ.get("GITHUB_TOKEN")


def get_json(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "LukasESO-profile-metrics",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = urllib.request.Request(f"{API}{path}", headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def escape(value):
    return xml.escape(str(value), {"\"": "&quot;", "'": "&apos;"})


def svg_start(title, width, height):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f"  <title id=\"title\">{escape(title)}</title>",
        f'  <desc id="desc">Automatically generated GitHub profile metrics.</desc>',
        '  <rect x="1" y="1" width="498" height="198" rx="8" fill="#0d1117" stroke="#30363d"/>',
        '  <style>text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}</style>',
    ]


def write_stats(repo_count, stars, followers):
    parts = svg_start("GitHub profile statistics", 500, 200)
    parts += [
        '  <text x="24" y="34" fill="#e6edf3" font-size="16" font-weight="600">GitHub activity</text>',
        '  <path d="M24 49h452" stroke="#30363d"/>',
    ]
    metrics = [
        ("Repositories", repo_count),
        ("Stars", stars),
        ("Followers", followers),
    ]
    for index, (label, value) in enumerate(metrics):
        x = 28 + index * 157
        parts += [
            f'  <text x="{x}" y="94" fill="#58a6ff" font-size="26" font-weight="700">{value:,}</text>',
            f'  <text x="{x}" y="119" fill="#8b949e" font-size="12">{escape(label)}</text>',
        ]
    parts += [
        '  <text x="24" y="174" fill="#8b949e" font-size="11">Public, non-fork repositories · updated daily</text>',
        "</svg>",
    ]
    (ROOT / "assets/profile-stats.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_languages(language_bytes):
    total = sum(language_bytes.values())
    ranked = sorted(language_bytes.items(), key=lambda item: (-item[1], item[0]))[:5]
    palette = {
        "Rust": "#dea584",
        "Python": "#3572A5",
        "Go": "#00ADD8",
        "TypeScript": "#3178c6",
        "JavaScript": "#f1e05a",
        "Ruby": "#701516",
        "C": "#555555",
        "C++": "#f34b7d",
        "Shell": "#89e051",
    }
    parts = svg_start("Languages in public repositories", 500, 200)
    parts += [
        '  <text x="24" y="34" fill="#e6edf3" font-size="16" font-weight="600">Top languages</text>',
        '  <path d="M24 49h452" stroke="#30363d"/>',
    ]
    if total:
        x = 24.0
        for name, count in ranked:
            width = 452 * count / total
            parts.append(f'  <rect x="{x:.2f}" y="64" width="{width:.2f}" height="8" fill="{palette.get(name, "#8b949e")}"/>')
            x += width
        for index, (name, count) in enumerate(ranked):
            col, row = index % 2, index // 2
            x, y = 28 + col * 220, 103 + row * 27
            percent = count * 100 / total
            parts += [
                f'  <circle cx="{x}" cy="{y - 4}" r="4" fill="{palette.get(name, "#8b949e")}"/>',
                f'  <text x="{x + 12}" y="{y}" fill="#c9d1d9" font-size="12">{escape(name)}</text>',
                f'  <text x="{x + 192}" y="{y}" fill="#8b949e" font-size="12" text-anchor="end">{percent:.1f}%</text>',
            ]
    else:
        parts.append('  <text x="24" y="96" fill="#8b949e" font-size="12">No language data available yet.</text>')
    parts += [
        '  <text x="24" y="174" fill="#8b949e" font-size="11">By source bytes · public, non-fork repositories</text>',
        "</svg>",
    ]
    (ROOT / "assets/profile-languages.svg").write_text("\n".join(parts) + "\n", encoding="utf-8")


def main():
    user = get_json(f"/users/{OWNER}")
    repositories = []
    page = 1
    while True:
        batch = get_json(f"/users/{OWNER}/repos?{urllib.parse.urlencode({'type': 'owner', 'per_page': 100, 'page': page})}")
        repositories.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    originals = [repo for repo in repositories if not repo["fork"] and repo["name"] != OWNER]
    stars = sum(repo["stargazers_count"] for repo in originals)
    languages = {}
    for repo in originals:
        data = get_json(f"/repos/{OWNER}/{urllib.parse.quote(repo['name'], safe='')}/languages")
        for language, count in data.items():
            languages[language] = languages.get(language, 0) + count

    write_stats(len(originals), stars, user["followers"])
    write_languages(languages)


if __name__ == "__main__":
    main()
