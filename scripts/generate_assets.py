#!/usr/bin/env python3
"""Generate animated dark & light SVG assets for anishsinghhh3-bit's GitHub profile README.

Can be run locally with cached GraphQL JSON or inside GitHub Actions using GITHUB_TOKEN.
Zero third-party dependencies — uses only the Python standard library.
"""

from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = "anishsinghhh3-bit"
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "card": "#131720",
        "card2": "#171c28",
        "border": "#262d3d",
        "ink": "#f0ece3",
        "ink_soft": "#9aa3b2",
        "ink_mute": "#636d80",
        "terra": "#d97757",
        "terra_soft": "rgba(217, 119, 87, 0.16)",
        "blue": "#7b93db",
        "blue_soft": "rgba(123, 147, 219, 0.16)",
        "sage": "#8da87b",
        "sage_soft": "rgba(141, 168, 123, 0.16)",
        "koi_body": "#f3efe6",
        "koi_stroke": "#242936",
        "ripple": "#7b93db",
        "heat_0": "#1b2130",
        "heat_1": "#4c362e",
        "heat_2": "#8c4d39",
        "heat_3": "#bf6649",
        "heat_4": "#e68a6a",
        "grid": "rgba(255,255,255,0.035)",
    },
    "light": {
        "bg": "#ffffff",
        "card": "#f7f4ed",
        "card2": "#efeae0",
        "border": "#dfd9cc",
        "ink": "#191713",
        "ink_soft": "#57534a",
        "ink_mute": "#8a8376",
        "terra": "#a85638",
        "terra_soft": "rgba(168, 86, 56, 0.12)",
        "blue": "#3a4a7a",
        "blue_soft": "rgba(58, 74, 122, 0.12)",
        "sage": "#657855",
        "sage_soft": "rgba(101, 120, 85, 0.14)",
        "koi_body": "#fffdf8",
        "koi_stroke": "#191713",
        "ripple": "#3a4a7a",
        "heat_0": "#ebe6da",
        "heat_1": "#dfc2b4",
        "heat_2": "#cc937b",
        "heat_3": "#b86b4f",
        "heat_4": "#a85638",
        "grid": "rgba(25,23,19,0.04)",
    },
}


def fetch_github_stats() -> dict:
    """Fetch live profile metrics via GitHub GraphQL API, or fall back to local JSON."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    query = """
    query($login: String!) {
      user(login: $login) {
        name
        login
        followers { totalCount }
        following { totalCount }
        repositories(ownerAffiliations: OWNER, isFork: false, first: 100) {
          totalCount
          nodes {
            name
            isPrivate
            stargazerCount
            forkCount
            languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          totalRepositoryContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
              }
            }
          }
        }
        pullRequests(first: 1) { totalCount }
      }
    }
    """

    if token:
        payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "anishsinghhh3-bit-profile-generator",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if "data" in data and data["data"].get("user"):
                return data

    cache_path = ROOT_DIR / "data" / "gh_stats.json"
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8-sig"))

    raise RuntimeError("No GITHUB_TOKEN/GH_TOKEN available and no cached data/gh_stats.json found.")


def parse_stats(raw: dict) -> dict:
    u = raw["data"]["user"]
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    repos = u["repositories"]["nodes"]

    stars = sum(r["stargazerCount"] for r in repos)
    forks = sum(r["forkCount"] for r in repos)
    repo_count = u["repositories"]["totalCount"]
    pr_total = u["pullRequests"]["totalCount"]
    total_contribs = cal["totalContributions"]
    commits = cc["totalCommitContributions"]

    lang_sizes: dict[str, dict] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#888888"
            if name not in lang_sizes:
                lang_sizes[name] = {"size": 0, "color": color}
            lang_sizes[name]["size"] += edge["size"]

    sorted_langs = sorted(lang_sizes.items(), key=lambda x: -x[1]["size"])[:8]
    total_bytes = sum(v["size"] for _, v in sorted_langs) or 1
    languages = [
        {
            "name": name,
            "pct": round(info["size"] * 100 / total_bytes, 1),
            "color": info["color"],
        }
        for name, info in sorted_langs
    ]

    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    longest_streak = 0
    cur = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            longest_streak = max(longest_streak, cur)
        else:
            cur = 0

    return {
        "total_contribs": total_contribs,
        "commits": commits,
        "prs": pr_total,
        "repos": repo_count,
        "stars": stars,
        "forks": forks,
        "active_days": active_days,
        "longest_streak": longest_streak,
        "languages": languages,
        "weeks": weeks,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def make_hero_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 360" width="100%" fill="none">
  <defs>
    <linearGradient id="heroGrad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['card']}"/>
      <stop offset="55%" stop-color="{t['card2']}"/>
      <stop offset="100%" stop-color="{t['card']}"/>
    </linearGradient>
    <radialGradient id="glowTerra-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['terra']}" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="{t['terra']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowBlue-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['blue']}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="{t['blue']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="grid-{theme_name}" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="{t['grid']}" stroke-width="1"/>
    </pattern>
    <clipPath id="heroClip-{theme_name}">
      <rect x="8" y="8" width="1184" height="344" rx="20"/>
    </clipPath>
    <path id="koiPath1-{theme_name}" d="M -90 250 C 180 185, 450 295, 730 205 C 940 140, 1080 225, 1300 175"/>
    <path id="koiPath2-{theme_name}" d="M 1290 112 C 1020 155, 790 68, 530 135 C 300 195, 120 112, -100 165"/>
    <path id="koiPath3-{theme_name}" d="M -90 105 C 210 70, 480 165, 760 95 C 980 42, 1110 120, 1300 88"/>
  </defs>

  <style>
    .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .serif {{ font-family: Georgia, 'Times New Roman', serif; }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.4; transform: scale(0.75); }}
    }}
    @keyframes tailWag {{
      0%, 100% {{ transform: rotate(-10deg); }}
      50% {{ transform: rotate(10deg); }}
    }}
    @keyframes floatSlow {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-5px); }}
    }}
    @keyframes dashFlow {{
      to {{ stroke-dashoffset: -48; }}
    }}
    @keyframes cursorBlink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .beacon {{ transform-box: fill-box; transform-origin: center; animation: pulseDot 2.4s ease-in-out infinite; }}
    .tail {{ transform-box: fill-box; transform-origin: 0px 0px; animation: tailWag 0.75s ease-in-out infinite; }}
    .float-badge {{ animation: floatSlow 4.5s ease-in-out infinite; }}
    .flow-line {{ stroke-dasharray: 6 6; animation: dashFlow 2.6s linear infinite; }}
    .cursor-bar {{ animation: cursorBlink 1.1s step-end infinite; }}
  </style>

  <!-- Outer Card -->
  <rect x="8" y="8" width="1184" height="344" rx="20" fill="url(#heroGrad-{theme_name})" stroke="{t['border']}" stroke-width="1.5"/>

  <g clip-path="url(#heroClip-{theme_name})">
    <rect x="8" y="8" width="1184" height="344" fill="url(#grid-{theme_name})"/>
    <circle cx="240" cy="70" r="280" fill="url(#glowTerra-{theme_name})"/>
    <circle cx="980" cy="270" r="280" fill="url(#glowBlue-{theme_name})"/>

    <!-- Subtle Water Ripple Rings -->
    <circle cx="910" cy="185" r="12" stroke="{t['ripple']}" stroke-width="1.2" opacity="0.25">
      <animate attributeName="r" values="8;48" dur="4.2s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.4;0" dur="4.2s" repeatCount="indefinite"/>
    </circle>
    <circle cx="760" cy="100" r="10" stroke="{t['terra']}" stroke-width="1.2" opacity="0.25">
      <animate attributeName="r" values="6;42" dur="3.6s" begin="1.4s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.35;0" dur="3.6s" begin="1.4s" repeatCount="indefinite"/>
    </circle>

    <!-- Delicate Path Traces -->
    <path d="M -90 250 C 180 185, 450 295, 730 205 C 940 140, 1080 225, 1300 175"
          stroke="{t['terra']}" stroke-opacity="0.16" stroke-width="1.2" class="flow-line"/>
    <path d="M 1290 112 C 1020 155, 790 68, 530 135 C 300 195, 120 112, -100 165"
          stroke="{t['blue']}" stroke-opacity="0.16" stroke-width="1.2" class="flow-line"/>

    <!-- Koi #1 (Kohaku - Terracotta & Cream) -->
    <g opacity="0.88">
      <animateMotion dur="19s" repeatCount="indefinite" rotate="auto">
        <mpath href="#koiPath1-{theme_name}"/>
      </animateMotion>
      <path d="M 2 -4 Q -6 -16 -14 -12 Q -9 -4 2 -4 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.1"/>
      <path d="M 2 4 Q -6 16 -14 12 Q -9 4 2 4 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.1"/>
      <g transform="translate(-24,0)">
        <g class="tail">
          <path d="M 0 0 Q -10 -10 -18 -7 Q -11 0 -18 7 Q -10 10 0 0 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.1"/>
        </g>
      </g>
      <path d="M 18 0 C 12 -9, -4 -9, -24 0 C -4 9, 12 9, 18 0 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.3"/>
      <path d="M 10 -4 C 4 -7, -2 -6, -4 0 C -1 3, 5 3, 10 -4 Z" fill="{t['terra']}" opacity="0.9"/>
      <path d="M -8 1 C -12 -4, -17 -3, -19 0 C -16 4, -11 4, -8 1 Z" fill="{t['terra']}" opacity="0.9"/>
      <circle cx="12" cy="-3.3" r="1.2" fill="{t['koi_stroke']}"/>
      <circle cx="12" cy="3.3" r="1.2" fill="{t['koi_stroke']}"/>
    </g>

    <!-- Koi #2 (Asagi - Indigo & Slate) -->
    <g opacity="0.72">
      <animateMotion dur="23s" begin="-7s" repeatCount="indefinite" rotate="auto">
        <mpath href="#koiPath2-{theme_name}"/>
      </animateMotion>
      <path d="M 2 -3 Q -5 -13 -12 -10 Q -7 -3 2 -3 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.0"/>
      <path d="M 2 3 Q -5 13 -12 10 Q -7 3 2 3 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.0"/>
      <g transform="translate(-21,0)">
        <g class="tail">
          <path d="M 0 0 Q -9 -8 -16 -5 Q -9 0 -16 5 Q -9 8 0 0 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.0"/>
        </g>
      </g>
      <path d="M 16 0 C 10 -7, -4 -7, -21 0 C -4 7, 10 7, 16 0 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.2"/>
      <path d="M 7 0 C 2 -4, -8 -4, -13 0 C -8 4, 2 4, 7 0 Z" fill="{t['blue']}" opacity="0.85"/>
      <circle cx="10.5" cy="-2.6" r="1.1" fill="{t['koi_stroke']}"/>
      <circle cx="10.5" cy="2.6" r="1.1" fill="{t['koi_stroke']}"/>
    </g>

    <!-- Koi #3 (Tancho Veil - Sage & Crimson Crown) -->
    <g opacity="0.64">
      <animateMotion dur="27s" begin="-14s" repeatCount="indefinite" rotate="auto">
        <mpath href="#koiPath3-{theme_name}"/>
      </animateMotion>
      <path d="M 2 -4 Q -7 -16 -14 -11 Q -8 -4 2 -4 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.0"/>
      <path d="M 2 4 Q -7 16 -14 11 Q -8 4 2 4 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.0"/>
      <g transform="translate(-20,0)">
        <g class="tail">
          <path d="M 0 0 Q -12 -11 -21 -8 Q -13 0 -21 8 Q -12 11 0 0 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.0"/>
        </g>
      </g>
      <path d="M 16 0 C 10 -8, -4 -8, -20 0 C -4 8, 10 8, 16 0 Z" fill="{t['koi_body']}" stroke="{t['koi_stroke']}" stroke-width="1.2"/>
      <path d="M -2 0 C -6 -4, -12 -4, -15 0 C -12 4, -6 4, -2 0 Z" fill="{t['sage']}" opacity="0.65"/>
      <circle cx="8" cy="0" r="3.4" fill="{t['terra']}"/>
      <circle cx="11" cy="-3" r="1.1" fill="{t['koi_stroke']}"/>
      <circle cx="11" cy="3" r="1.1" fill="{t['koi_stroke']}"/>
    </g>

    <!-- Top Meta Bar -->
    <g transform="translate(52, 46)">
      <circle cx="6" cy="6" r="4.5" fill="{t['terra']}" class="beacon"/>
      <circle cx="6" cy="6" r="9" stroke="{t['terra']}" stroke-opacity="0.35" stroke-width="1"/>
      <text x="24" y="10" class="mono" font-size="12" letter-spacing="2.2" fill="{t['ink_soft']}">OPENLIT · SYSTEMS &amp; AI ENGINEER · ROURKELA, IN</text>
    </g>

    <g transform="translate(950, 34)" class="float-badge">
      <rect x="0" y="0" width="198" height="30" rx="15" fill="{t['terra_soft']}" stroke="{t['terra']}" stroke-opacity="0.45" stroke-width="1"/>
      <text x="99" y="19" text-anchor="middle" class="mono" font-size="11" letter-spacing="1.6" fill="{t['terra']}">OTEL · RUST · GO · AI</text>
    </g>

    <!-- Main Editorial Headline -->
    <text x="52" y="148" class="serif" font-size="68" font-weight="400" fill="{t['ink']}" letter-spacing="-1">Anish <tspan font-style="italic" fill="{t['terra']}">Singh</tspan></text>
    <text x="54" y="192" class="sans" font-size="21" font-weight="400" fill="{t['ink_soft']}">Building distributed backends, Windows x64 tools in Rust, and observable AI systems.</text>

    <!-- Terminal Telemetry Bar -->
    <g transform="translate(52, 234)">
      <rect x="0" y="0" width="760" height="44" rx="10" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
      <circle cx="20" cy="22" r="4.5" fill="{t['terra']}" opacity="0.85"/>
      <circle cx="36" cy="22" r="4.5" fill="{t['sage']}" opacity="0.85"/>
      <circle cx="52" cy="22" r="4.5" fill="{t['blue']}" opacity="0.85"/>
      <text x="74" y="27" class="mono" font-size="13.5" fill="{t['ink_soft']}">
        <tspan fill="{t['terra']}">$</tspan> whoami --stack="<tspan fill="{t['ink']}">Rust, Go, Python, TypeScript, OTel</tspan>" --shipping="<tspan fill="{t['sage']}">24/7</tspan>"
      </text>
      <rect x="668" y="14" width="8" height="16" rx="1.5" fill="{t['terra']}" class="cursor-bar"/>
    </g>

    <!-- Right-side Trace Span Pill -->
    <g transform="translate(842, 234)">
      <rect x="0" y="0" width="306" height="44" rx="10" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="16" y="19" class="mono" font-size="10.5" letter-spacing="1.4" fill="{t['ink_mute']}">ACTIVE SPAN</text>
      <text x="16" y="34" class="mono" font-size="12.5" fill="{t['ink']}">trace_id: 0xA91F · <tspan fill="{t['sage']}">200 OK</tspan></text>
      <circle cx="282" cy="22" r="5" fill="{t['sage']}" class="beacon"/>
    </g>

    <!-- Bottom Hairline Info -->
    <line x1="52" y1="310" x2="1148" y2="310" stroke="{t['border']}" stroke-width="1"/>
    <text x="52" y="333" class="mono" font-size="11" letter-spacing="1.5" fill="{t['ink_mute']}">FOLIO // ANISHSINGHHH3-BIT.GITHUB.IO</text>
    <text x="1148" y="333" text-anchor="end" class="mono" font-size="11" letter-spacing="1.5" fill="{t['ink_mute']}">NASA · NVIDIA · MICROSOFT · PYTORCH · OPENLIT OSS</text>
  </g>
</svg>
"""


def make_blueprint_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 265" width="100%" fill="none">
  <defs>
    <path id="sig1-{theme_name}" d="M 380 132 C 415 132, 415 132, 442 132"/>
    <path id="sig2-{theme_name}" d="M 758 132 C 792 132, 792 132, 820 132"/>
  </defs>
  <style>
    .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    @keyframes flowDash {{ to {{ stroke-dashoffset: -24; }} }}
    .pipe {{ stroke-dasharray: 4 4; animation: flowDash 1.4s linear infinite; }}
  </style>

  <!-- Pillar 1 -->
  <rect x="8" y="12" width="372" height="240" rx="16" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.4"/>
  <rect x="28" y="32" width="112" height="24" rx="12" fill="{t['terra_soft']}" stroke="{t['terra']}" stroke-opacity="0.4"/>
  <text x="84" y="48" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="1.4" fill="{t['terra']}">01 // BACKEND</text>
  <text x="28" y="88" class="sans" font-size="20" font-weight="600" fill="{t['ink']}">Distributed Systems</text>
  <text x="28" y="114" class="sans" font-size="13.5" fill="{t['ink_soft']}">Idempotent APIs, event reconciliation,</text>
  <text x="28" y="134" class="sans" font-size="13.5" fill="{t['ink_soft']}">real-time WebSockets &amp; analytical SQL.</text>
  <line x1="28" y1="160" x2="352" y2="160" stroke="{t['border']}" stroke-width="1"/>
  <text x="28" y="188" class="mono" font-size="11.5" fill="{t['ink']}">Go · FastAPI · Node.js · Fastify</text>
  <text x="28" y="210" class="mono" font-size="11.5" fill="{t['ink_mute']}">PostgreSQL · ParadeDB · DuckDB · SQLite</text>
  <circle cx="348" cy="44" r="4" fill="{t['terra']}">
    <animate attributeName="opacity" values="1;0.25;1" dur="2.2s" repeatCount="indefinite"/>
  </circle>

  <!-- Animated Connector 1 -> 2 -->
  <path d="M 380 132 L 442 132" stroke="{t['terra']}" stroke-width="1.8" class="pipe"/>
  <circle r="4.5" fill="{t['terra']}">
    <animateMotion dur="1.6s" repeatCount="indefinite">
      <mpath href="#sig1-{theme_name}"/>
    </animateMotion>
  </circle>

  <!-- Pillar 2 -->
  <rect x="442" y="12" width="316" height="240" rx="16" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.4"/>
  <rect x="462" y="32" width="144" height="24" rx="12" fill="{t['blue_soft']}" stroke="{t['blue']}" stroke-opacity="0.4"/>
  <text x="534" y="48" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="1.4" fill="{t['blue']}">02 // AI &amp; OTEL</text>
  <text x="462" y="88" class="sans" font-size="20" font-weight="600" fill="{t['ink']}">Observability &amp; AI</text>
  <text x="462" y="114" class="sans" font-size="13.5" fill="{t['ink_soft']}">Agent instrumentation, span tracing,</text>
  <text x="462" y="134" class="sans" font-size="13.5" fill="{t['ink_soft']}">live STT pipelines &amp; LLM routing.</text>
  <line x1="462" y1="160" x2="738" y2="160" stroke="{t['border']}" stroke-width="1"/>
  <text x="462" y="188" class="mono" font-size="11.5" fill="{t['ink']}">OpenLIT · OpenTelemetry · Pytest</text>
  <text x="462" y="210" class="mono" font-size="11.5" fill="{t['ink_mute']}">Gemini · Groq · OpenRouter · STT</text>
  <circle cx="732" cy="44" r="4" fill="{t['blue']}">
    <animate attributeName="opacity" values="1;0.25;1" dur="2.2s" begin="0.7s" repeatCount="indefinite"/>
  </circle>

  <!-- Animated Connector 2 -> 3 -->
  <path d="M 758 132 L 820 132" stroke="{t['sage']}" stroke-width="1.8" class="pipe"/>
  <circle r="4.5" fill="{t['sage']}">
    <animateMotion dur="1.6s" begin="0.8s" repeatCount="indefinite">
      <mpath href="#sig2-{theme_name}"/>
    </animateMotion>
  </circle>

  <!-- Pillar 3 -->
  <rect x="820" y="12" width="372" height="240" rx="16" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.4"/>
  <rect x="840" y="32" width="132" height="24" rx="12" fill="{t['sage_soft']}" stroke="{t['sage']}" stroke-opacity="0.45"/>
  <text x="906" y="48" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="1.4" fill="{t['sage']}">03 // SYSTEMS</text>
  <text x="840" y="88" class="sans" font-size="20" font-weight="600" fill="{t['ink']}">Native &amp; Desktop</text>
  <text x="840" y="114" class="sans" font-size="13.5" fill="{t['ink_soft']}">Low-level Windows x64 binaries, atomic</text>
  <text x="840" y="134" class="sans" font-size="13.5" fill="{t['ink_soft']}">file pipelines &amp; loopback proxies.</text>
  <line x1="840" y1="160" x2="1164" y2="160" stroke="{t['border']}" stroke-width="1"/>
  <text x="840" y="188" class="mono" font-size="11.5" fill="{t['ink']}">Rust · TypeScript · React · Flutter</text>
  <text x="840" y="210" class="mono" font-size="11.5" fill="{t['ink_mute']}">Win32/x64 · CI/CD · Replay Engines</text>
  <circle cx="1160" cy="44" r="4" fill="{t['sage']}">
    <animate attributeName="opacity" values="1;0.25;1" dur="2.2s" begin="1.4s" repeatCount="indefinite"/>
  </circle>
</svg>
"""


def make_stats_svg(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]

    weeks = stats["weeks"][-53:]
    cell_size = 11.2
    cell_gap = 3.2
    grid_x = 40
    grid_y = 148
    heatmap_rects = []

    def heat_color(cnt: int) -> str:
        if cnt == 0:
            return t["heat_0"]
        if cnt <= 2:
            return t["heat_1"]
        if cnt <= 5:
            return t["heat_2"]
        if cnt <= 9:
            return t["heat_3"]
        return t["heat_4"]

    for wi, w in enumerate(weeks):
        for di, d in enumerate(w["contributionDays"]):
            cx = grid_x + wi * (cell_size + cell_gap)
            cy = grid_y + di * (cell_size + cell_gap)
            cnt = d["contributionCount"]
            col = heat_color(cnt)
            if cnt >= 10:
                heatmap_rects.append(
                    f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell_size}" height="{cell_size}" rx="2.5" fill="{col}">'
                    f'<animate attributeName="opacity" values="1;0.55;1" dur="{2.4 + (wi % 4) * 0.4:.1f}s" repeatCount="indefinite"/>'
                    f"</rect>"
                )
            else:
                heatmap_rects.append(
                    f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell_size}" height="{cell_size}" rx="2.5" fill="{col}"/>'
                )

    heatmap_svg = "\n    ".join(heatmap_rects)

    bar_x = 835
    bar_y = 150
    bar_w = 315
    cur_x = bar_x
    bar_segments = []
    legend_items = []
    for idx, lang in enumerate(stats["languages"]):
        seg_w = max(3.5, bar_w * (lang["pct"] / 100.0))
        if idx == len(stats["languages"]) - 1:
            seg_w = max(3.5, (bar_x + bar_w) - cur_x)
        bar_segments.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" height="12" fill="{lang["color"]}"/>'
        )
        cur_x += seg_w

        col_idx = idx % 2
        row_idx = idx // 2
        lx = bar_x + col_idx * 165
        ly = 186 + row_idx * 23
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.2" fill="{lang["color"]}"/>'
            f'<text x="{lx + 15}" y="{ly}" class="mono" font-size="11" fill="{t["ink"]}">{lang["name"]}</text>'
            f'<text x="{lx + 148}" y="{ly}" text-anchor="end" class="mono" font-size="11" fill="{t["ink_mute"]}">{lang["pct"]}%</text>'
        )

    kpis = [
        ("CONTRIBUTIONS (1Y)", str(stats["total_contribs"]), t["terra"]),
        ("COMMITS", str(stats["commits"]), t["ink"]),
        ("PULL REQUESTS", str(stats["prs"]), t["blue"]),
        ("SOURCE REPOS", str(stats["repos"]), t["ink"]),
        ("ACTIVE DAYS", str(stats["active_days"]), t["sage"]),
        ("BEST STREAK", f"{stats['longest_streak']}d", t["terra"]),
    ]

    kpi_svg = []
    kpi_w = 178
    for i, (label, val, accent) in enumerate(kpis):
        kx = 40 + i * (kpi_w + 10)
        kpi_svg.append(
            f'<rect x="{kx}" y="46" width="{kpi_w}" height="68" rx="12" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1"/>'
            f'<text x="{kx + 16}" y="69" class="mono" font-size="10" letter-spacing="1.2" fill="{t["ink_mute"]}">{label}</text>'
            f'<text x="{kx + 16}" y="100" class="sans" font-size="24" font-weight="700" fill="{accent}">{val}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 286" width="100%" fill="none">
  <defs>
    <clipPath id="langBarClip-{theme_name}">
      <rect x="835" y="150" width="315" height="12" rx="6"/>
    </clipPath>
  </defs>
  <style>
    .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
  </style>

  <rect x="8" y="8" width="1184" height="270" rx="18" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.4"/>

  <text x="40" y="33" class="mono" font-size="11" letter-spacing="1.8" fill="{t['ink_soft']}">GITHUB TELEMETRY // @{USERNAME.upper()}</text>
  <text x="1158" y="33" text-anchor="end" class="mono" font-size="10.5" fill="{t['ink_mute']}">SYNCED {stats['updated']}</text>

  {"".join(kpi_svg)}

  <text x="40" y="138" class="mono" font-size="10.5" letter-spacing="1.4" fill="{t['ink_mute']}">53-WEEK CONTRIBUTION CADENCE</text>
  {heatmap_svg}

  <text x="835" y="138" class="mono" font-size="10.5" letter-spacing="1.4" fill="{t['ink_mute']}">LANGUAGE DNA (SOURCE REPOS)</text>
  <g clip-path="url(#langBarClip-{theme_name})">
    {"".join(bar_segments)}
  </g>
  {"".join(legend_items)}
</svg>
"""


def make_divider_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 28" width="100%" fill="none">
  <style>
    @keyframes scanDot {{
      0% {{ cx: 40; opacity: 0; }}
      10% {{ opacity: 1; }}
      90% {{ opacity: 1; }}
      100% {{ cx: 1160; opacity: 0; }}
    }}
    .tracer {{ animation: scanDot 5.5s ease-in-out infinite; }}
  </style>
  <line x1="20" y1="14" x2="1180" y2="14" stroke="{t['border']}" stroke-width="1"/>
  <path d="M 550 14 Q 575 4, 600 14 T 650 14" stroke="{t['terra']}" stroke-width="1.6" fill="none"/>
  <circle cx="40" cy="14" r="3.2" fill="{t['terra']}" class="tracer"/>
</svg>
"""


def make_footer_svg(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 118" width="100%" fill="none">
  <style>
    .mono {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; }}
    .serif {{ font-family: Georgia, 'Times New Roman', serif; }}
    @keyframes waveShift {{
      0% {{ transform: translateX(0); }}
      100% {{ transform: translateX(-120px); }}
    }}
    .wave {{ animation: waveShift 6s linear infinite; }}
  </style>
  <defs>
    <clipPath id="footClip-{theme_name}">
      <rect x="8" y="8" width="1184" height="102" rx="16"/>
    </clipPath>
  </defs>
  <rect x="8" y="8" width="1184" height="102" rx="16" fill="{t['card']}" stroke="{t['border']}" stroke-width="1.4"/>
  <g clip-path="url(#footClip-{theme_name})">
    <path class="wave" d="M 0 92 Q 30 82 60 92 T 120 92 T 180 92 T 240 92 T 300 92 T 360 92 T 420 92 T 480 92 T 540 92 T 600 92 T 660 92 T 720 92 T 780 92 T 840 92 T 900 92 T 960 92 T 1020 92 T 1080 92 T 1140 92 T 1200 92 T 1260 92 T 1320 92"
          stroke="{t['terra']}" stroke-opacity="0.28" stroke-width="1.3" fill="none"/>
    <text x="52" y="54" class="serif" font-size="28" fill="{t['ink']}">Building something resilient? <tspan font-style="italic" fill="{t['terra']}">Let's ship it.</tspan></text>
    <text x="52" y="78" class="mono" font-size="11.5" letter-spacing="1.4" fill="{t['ink_mute']}">ANISHSINGHHH3-BIT.GITHUB.IO · ANISHSINGHHH2@GMAIL.COM · ROURKELA, INDIA</text>
    <text x="1148" y="62" text-anchor="end" class="mono" font-size="11" letter-spacing="1.8" fill="{t['sage']}">● STATUS: SHIPPING</text>
  </g>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    raw = fetch_github_stats()
    stats = parse_stats(raw)

    for theme in ("dark", "light"):
        (ASSETS_DIR / f"hero-{theme}.svg").write_text(make_hero_svg(theme), encoding="utf-8")
        (ASSETS_DIR / f"blueprint-{theme}.svg").write_text(make_blueprint_svg(theme), encoding="utf-8")
        (ASSETS_DIR / f"stats-{theme}.svg").write_text(make_stats_svg(theme, stats), encoding="utf-8")
        (ASSETS_DIR / f"divider-{theme}.svg").write_text(make_divider_svg(theme), encoding="utf-8")
        (ASSETS_DIR / f"footer-{theme}.svg").write_text(make_footer_svg(theme), encoding="utf-8")

    print(f"Generated dark & light SVG assets in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
