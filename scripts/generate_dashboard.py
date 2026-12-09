#!/usr/bin/env python3
"""Generate assets/dashboard.svg from live GitHub public profile & repo telemetry."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.request
from collections import Counter
from pathlib import Path

USER = os.environ.get("GITHUB_USERNAME", "kuttysoftmy")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "dashboard.svg"

LANG_COLORS = {
    "Swift": "#f97316",
    "JavaScript": "#eab308",
    "TypeScript": "#3b82f6",
    "Python": "#38bdf8",
    "Go": "#22d3ee",
    "Shell": "#34d399",
    "PHP": "#a855f7",
    "Rust": "#fb7185",
    "C#": "#10b981",
    "Hack": "#94a3b8",
    "PowerShell": "#60a5fa",
}


def fetch_json(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "kuttysoftmy-profile-generator",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_public_repos(username: str):
    repos = []
    page = 1
    while True:
        chunk = fetch_json(f"https://api.github.com/users/{username}/repos?type=owner&per_page=100&page={page}")
        if not chunk:
            break
        repos.extend(chunk)
        if len(chunk) < 100:
            break
        page += 1
    return repos


def render_svg(profile: dict, repos: list) -> str:
    originals = [r for r in repos if not r.get("fork")]
    total_public = int(profile.get("public_repos", len(repos)))
    original_count = len(originals)
    stars = sum(int(r.get("stargazers_count", 0)) for r in originals)
    followers = int(profile.get("followers", 0))

    lang_counts = Counter(r["language"] for r in originals if r.get("language"))
    top_langs = lang_counts.most_common(5)
    total_lang_repos = sum(c for _, c in top_langs) or 1

    # Build stacked horizontal bar segments (width 260px)
    bar_x = 0.0
    bar_total_w = 264.0
    bar_rects = []
    legend_items = []
    for idx, (lang, cnt) in enumerate(top_langs):
        color = LANG_COLORS.get(lang, "#64748b")
        w = (cnt / total_lang_repos) * bar_total_w
        if idx == len(top_langs) - 1:
            w = max(4.0, bar_total_w - bar_x)
        bar_rects.append(
            f'<rect x="{bar_x:.1f}" y="0" width="{w:.1f}" height="10" fill="{color}"/>'
        )
        bar_x += w

        col = idx % 2
        row = idx // 2
        lx = col * 136
        ly = row * 28
        pct = round((cnt / total_lang_repos) * 100)
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="5" r="4.5" fill="{color}"/>'
            f'<text x="16" y="9" font-family="\'SF Mono\', ui-monospace, monospace" font-size="11.5" fill="#e2e8f0">{html.escape(lang)}</text>'
            f'<text x="122" y="9" text-anchor="end" font-family="\'SF Mono\', ui-monospace, monospace" font-size="11" fill="#64748b">{pct}%</text>'
            f"</g>"
        )

    updated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 236" width="1000" height="236" role="img" aria-label="GitHub Live Telemetry Dashboard">
  <defs>
    <linearGradient id="panelBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070c19"/>
      <stop offset="100%" stop-color="#0d1527"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="0" y="0" width="264" height="10" rx="5"/>
    </clipPath>
  </defs>

  <!-- Panel 1: Telemetry -->
  <g transform="translate(2, 2)">
    <rect x="0" y="0" width="316" height="232" rx="16" fill="url(#panelBg)" stroke="#1e293b" stroke-width="1.4"/>
    <text x="24" y="34" font-family="'SF Mono', ui-monospace, monospace" font-size="11.5" font-weight="700" fill="#22d3ee" letter-spacing="1.2">01 · GITHUB TELEMETRY</text>
    <line x1="24" y1="48" x2="292" y2="48" stroke="#1e293b"/>

    <g transform="translate(24, 72)">
      <rect x="0" y="0" width="128" height="62" rx="10" fill="#0f172a" stroke="#1e293b"/>
      <text x="14" y="22" font-family="'SF Mono', ui-monospace, monospace" font-size="10.5" fill="#64748b">PUBLIC REPOS</text>
      <text x="14" y="48" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="24" font-weight="800" fill="#f8fafc">{total_public}</text>

      <rect x="140" y="0" width="128" height="62" rx="10" fill="#0f172a" stroke="#1e293b"/>
      <text x="154" y="22" font-family="'SF Mono', ui-monospace, monospace" font-size="10.5" fill="#64748b">ORIGINALS</text>
      <text x="154" y="48" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="24" font-weight="800" fill="#38bdf8">{original_count}</text>

      <rect x="0" y="74" width="128" height="62" rx="10" fill="#0f172a" stroke="#1e293b"/>
      <text x="14" y="96" font-family="'SF Mono', ui-monospace, monospace" font-size="10.5" fill="#64748b">ORIG STARS</text>
      <text x="14" y="122" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="24" font-weight="800" fill="#fbbf24">{stars}</text>

      <rect x="140" y="74" width="128" height="62" rx="10" fill="#0f172a" stroke="#1e293b"/>
      <text x="154" y="96" font-family="'SF Mono', ui-monospace, monospace" font-size="10.5" fill="#64748b">FOLLOWERS</text>
      <text x="154" y="122" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="24" font-weight="800" fill="#34d399">{followers}</text>
    </g>
  </g>

  <!-- Panel 2: Language Arsenal -->
  <g transform="translate(334, 2)">
    <rect x="0" y="0" width="332" height="232" rx="16" fill="url(#panelBg)" stroke="#1e293b" stroke-width="1.4"/>
    <text x="24" y="34" font-family="'SF Mono', ui-monospace, monospace" font-size="11.5" font-weight="700" fill="#a855f7" letter-spacing="1.2">02 · LANGUAGE ARSENAL</text>
    <line x1="24" y1="48" x2="308" y2="48" stroke="#1e293b"/>

    <text x="24" y="74" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif" font-size="12.5" fill="#94a3b8">Original public repositories distribution</text>

    <g transform="translate(34, 90)" clip-path="url(#barClip)">
      <rect x="0" y="0" width="264" height="10" fill="#1e293b"/>
      {''.join(bar_rects)}
    </g>

    <g transform="translate(34, 122)">
      {''.join(legend_items)}
    </g>

    <text x="24" y="214" font-family="'SF Mono', ui-monospace, monospace" font-size="10.5" fill="#475569">AUTO-SYNCED: {updated}</text>
  </g>

  <!-- Panel 3: Focus Radar -->
  <g transform="translate(682, 2)">
    <rect x="0" y="0" width="316" height="232" rx="16" fill="url(#panelBg)" stroke="#1e293b" stroke-width="1.4"/>
    <text x="24" y="34" font-family="'SF Mono', ui-monospace, monospace" font-size="11.5" font-weight="700" fill="#10b981" letter-spacing="1.2">03 · FOCUS RADAR</text>
    <line x1="24" y1="48" x2="292" y2="48" stroke="#1e293b"/>

    <!-- Animated radar rings -->
    <g transform="translate(88, 134)">
      <circle cx="0" cy="0" r="52" fill="none" stroke="#1e293b" stroke-width="1"/>
      <circle cx="0" cy="0" r="34" fill="none" stroke="#1e293b" stroke-width="1"/>
      <circle cx="0" cy="0" r="16" fill="none" stroke="#10b981" stroke-opacity="0.35" stroke-width="1"/>
      <line x1="-54" y1="0" x2="54" y2="0" stroke="#1e293b" stroke-width="1"/>
      <line x1="0" y1="-54" x2="0" y2="54" stroke="#1e293b" stroke-width="1"/>
      <circle cx="0" cy="0" r="10" fill="none" stroke="#22d3ee" stroke-width="1.5">
        <animate attributeName="r" values="8;52" dur="3.2s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values="0.85;0" dur="3.2s" repeatCount="indefinite"/>
      </circle>
      <circle cx="0" cy="0" r="4" fill="#10b981"/>
      <circle cx="24" cy="-18" r="3" fill="#22d3ee"/>
      <circle cx="-26" cy="20" r="3" fill="#fbbf24"/>
      <circle cx="18" cy="28" r="3" fill="#a855f7"/>
    </g>

    <!-- Focus domain labels -->
    <g transform="translate(162, 86)" font-family="'SF Mono', ui-monospace, monospace" font-size="11.5">
      <rect x="0" y="0" width="130" height="24" rx="6" fill="#0f172a" stroke="#1e293b"/>
      <circle cx="12" cy="12" r="3.5" fill="#22d3ee"/>
      <text x="23" y="16" fill="#e2e8f0">macOS Native</text>

      <rect x="0" y="32" width="130" height="24" rx="6" fill="#0f172a" stroke="#1e293b"/>
      <circle cx="12" cy="44" r="3.5" fill="#a855f7"/>
      <text x="23" y="48" fill="#e2e8f0">AI &amp; Agents</text>

      <rect x="0" y="64" width="130" height="24" rx="6" fill="#0f172a" stroke="#1e293b"/>
      <circle cx="12" cy="76" r="3.5" fill="#10b981"/>
      <text x="23" y="80" fill="#e2e8f0">Sec Research</text>

      <rect x="0" y="96" width="130" height="24" rx="6" fill="#0f172a" stroke="#1e293b"/>
      <circle cx="12" cy="108" r="3.5" fill="#fbbf24"/>
      <text x="23" y="112" fill="#e2e8f0">Automation</text>
    </g>
  </g>
</svg>
"""


def main() -> None:
    profile = fetch_json(f"https://api.github.com/users/{USER}")
    repos = fetch_all_public_repos(USER)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render_svg(profile, repos), encoding="utf-8")
    print(f"Generated {OUT} ({profile.get('public_repos')} public repos)")


if __name__ == "__main__":
    main()
