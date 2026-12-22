#!/usr/bin/env python3
"""Gera os SVGs animados do perfil a partir de dados públicos do GitHub."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

USER = "kauasousaa"
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

THEMES = {
    "dark": {
        "bg": "#0B1220",
        "card": "#111A2B",
        "card2": "#162033",
        "border": "#243044",
        "text": "#E8EEF7",
        "muted": "#8B9BB4",
        "accent": "#3EE0C5",
        "accent2": "#F5B942",
        "ok": "#3EE0C5",
        "warn": "#F5B942",
        "grid": "rgba(62,224,197,0.07)",
        "dot0": "#1A2436",
        "dot1": "#16443C",
        "dot2": "#1F7A68",
        "dot3": "#2BB39A",
        "dot4": "#3EE0C5",
        "shadow": "rgba(0,0,0,0.35)",
    },
    "light": {
        "bg": "#F6F3EC",
        "card": "#FFFCF7",
        "card2": "#F3EEE4",
        "border": "#E2D9C8",
        "text": "#1B2433",
        "muted": "#4E5D72",
        "accent": "#0F8F7B",
        "accent2": "#B7791F",
        "ok": "#0F8F7B",
        "warn": "#B7791F",
        "grid": "rgba(15,143,123,0.08)",
        "dot0": "#E7E1D6",
        "dot1": "#C6E8E1",
        "dot2": "#7DCEC0",
        "dot3": "#2AA892",
        "dot4": "#0F8F7B",
        "shadow": "rgba(27,36,51,0.08)",
    },
}

PROJECTS = [
    {
        "slug": "museu",
        "stack": ["Java 17", "HTTP", "JS"],
        "scene": "museum",
        "pt": {
            "name": "Museu da Computação",
            "kicker": "Java puro  ·  no ar",
            "line": "Servidor HTTP, JSON, BASIC e ELIZA escritos do zero.",
        },
        "en": {
            "name": "Computer Museum",
            "kicker": "pure Java  ·  live",
            "line": "HTTP server, JSON, BASIC and ELIZA written from scratch.",
        },
    },
    {
        "slug": "livraria",
        "stack": ["Java 17", "JUnit", "Selenium"],
        "scene": "tests",
        "pt": {
            "name": "Livraria Páginas",
            "kicker": "Spring Boot  ·  testes",
            "line": "Vendas com estoque, login e 42 testes automatizados.",
        },
        "en": {
            "name": "Páginas Bookstore",
            "kicker": "Spring Boot  ·  tests",
            "line": "Sales, inventory, login and 42 automated tests.",
        },
    },
    {
        "slug": "maoamiga",
        "stack": ["Spring Boot", "H2", "Expo"],
        "scene": "api",
        "pt": {
            "name": "Instituto Mão Amiga",
            "kicker": "API  ·  app mobile",
            "line": "Pontos e doações em Spring Boot, consumidos no Expo.",
        },
        "en": {
            "name": "Mão Amiga Institute",
            "kicker": "API  ·  mobile app",
            "line": "Pickup points and donations in Spring Boot, used in Expo.",
        },
    },
    {
        "slug": "vitalis",
        "stack": ["Spring Boot", "Angular", "PostgreSQL"],
        "scene": "dispatch",
        "pt": {
            "name": "Vitalis Tech",
            "kicker": "emergências  ·  full stack",
            "line": "Ocorrências, despacho e relatórios com PostgreSQL.",
        },
        "en": {
            "name": "Vitalis Tech",
            "kicker": "emergencies  ·  fullstack",
            "line": "Incidents, dispatch and reports with PostgreSQL.",
        },
    },
]

COPY = {
    "pt": {
        "hero_bar": "perfil · kauasousaa · fullstack",
        "role": "Desenvolvedor fullstack",
        "meta": "Engenharia de Software · Goiânia, GO",
        "learning": "Aprendendo Python · bancos relacionais",
        "pipeline": "validação · DTO · persistência",
        "footer": "Fullstack · APIs, interfaces e bancos relacionais",
        "stats_title": "atividade pública · atualizado em {date}",
        "stats": ("contribuições", "repositórios", "sequência atual", "melhor sequência", "dia mais ativo"),
        "busiest": "{count} em {day}/{month}",
        "langs_title": "stack principal · python em aprendizado",
        "langs_chart": "linguagens nos repositórios públicos",
        "calendar": "calendário de contribuições · último ano",
        "less": "menos",
        "more": "mais",
        "snake": "contribuições · a cobra percorre os dias com atividade",
        "timeline": "timeline · 1642 → agora",
        "unit": "✓ unit     24 casos",
        "api": "✓ api      12 casos",
        "e2e": "✓ e2e       6 casos",
        "dispatch": "central · despacho",
        "incident": "OCORRÊNCIA",
        "crew": "EQUIPE",
        "route": "rota · recurso · status",
    },
    "en": {
        "hero_bar": "profile · kauasousaa · fullstack",
        "role": "Fullstack developer",
        "meta": "Software Engineering · Goiânia, Brazil",
        "learning": "Learning Python · relational databases",
        "pipeline": "validation · DTO · persistence",
        "footer": "Fullstack · APIs, interfaces and relational databases",
        "stats_title": "public activity · updated on {date}",
        "stats": ("contributions", "repositories", "current streak", "longest streak", "busiest day"),
        "busiest": "{count} on {day} {month}",
        "langs_title": "main stack · learning python",
        "langs_chart": "languages in public repositories",
        "calendar": "contribution calendar · last year",
        "less": "less",
        "more": "more",
        "snake": "contributions · the snake crosses active days",
        "timeline": "timeline · 1642 → now",
        "unit": "✓ unit     24 cases",
        "api": "✓ api      12 cases",
        "e2e": "✓ e2e       6 cases",
        "dispatch": "dispatch center",
        "incident": "INCIDENT",
        "crew": "CREW",
        "route": "route · resource · status",
    },
}

MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def fetch_json(url: str) -> object:
    headers = {
        "User-Agent": "kauasousaa-profile-readme",
        "Accept": "application/json",
    }
    if TOKEN and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


CACHE = ASSETS / "profile-cache.json"


def load_profile() -> dict:
    try:
        return fetch_profile()
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError):
        if CACHE.exists():
            return json.loads(CACHE.read_text(encoding="utf-8"))
        raise


def fetch_profile() -> dict:
    user = fetch_json(f"https://api.github.com/users/{USER}")
    repos = fetch_json(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=updated")
    languages: dict[str, int] = defaultdict(int)
    for repo in repos:
        if repo.get("fork") or repo["name"] == USER:
            continue
        langs = fetch_json(repo["languages_url"])
        for name, amount in langs.items():
            languages[name] += int(amount)

    contributions = []
    total = 0
    try:
        payload = fetch_json(f"https://github-contributions-api.jogruber.de/v4/{USER}?y=last")
        contributions = payload.get("contributions", [])
        total = int(payload.get("total", {}).get("lastYear", 0))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, AttributeError):
        today = date.today()
        start = today - timedelta(days=364)
        contributions = [
            {"date": (start + timedelta(days=i)).isoformat(), "count": 0, "level": 0}
            for i in range(365)
        ]

    if not total:
        total = sum(int(day.get("count", 0)) for day in contributions)

    payload = {
        "user": user,
        "repos": repos,
        "languages": dict(languages),
        "contributions": contributions,
        "total": total,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }
    ASSETS.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return payload


def streaks(contributions: list[dict]) -> tuple[int, int, dict | None]:
    longest = run = 0
    busiest = None
    for day in contributions:
        count = int(day.get("count", 0))
        if count > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0
        if busiest is None or count > int(busiest.get("count", 0)):
            busiest = day

    current = 0
    for day in reversed(contributions):
        if int(day.get("count", 0)) > 0:
            current += 1
        elif current == 0 and day is contributions[-1]:
            continue
        else:
            break
    return current, longest, busiest


def top_languages(languages: dict[str, int], limit: int = 5) -> list[tuple[str, int, float]]:
    total = sum(languages.values()) or 1
    ranked = sorted(languages.items(), key=lambda item: item[1], reverse=True)
    ignored = {"HTML", "PowerShell", "Shell", "Batchfile"}
    chosen = [item for item in ranked if item[0] not in ignored][:limit]
    if "C#" in languages and all(name != "C#" for name, _amount in chosen):
        chosen = chosen[: limit - 1] + [("C#", languages["C#"])]
        chosen.sort(key=lambda item: item[1], reverse=True)
    return [(name, amount, amount / total) for name, amount in chosen]


def svg_shell(width: int, height: int, theme: dict, body: str, extra_css: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">
  <defs>
    <linearGradient id="shine" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0" stop-color="{theme["accent"]}" stop-opacity="0"/>
      <stop offset="0.5" stop-color="{theme["accent"]}" stop-opacity="0.55"/>
      <stop offset="1" stop-color="{theme["accent"]}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="frame">
      <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="18"/>
    </clipPath>
  </defs>
  <style>
    .sans {{ font-family: "Segoe UI", Inter, system-ui, sans-serif; }}
    .mono {{ font-family: ui-monospace, "Cascadia Code", Consolas, monospace; }}
    .rise {{ animation: rise 0.7s ease both; }}
    .pulse {{ animation: pulse 2.4s ease-in-out infinite; }}
    .packet {{ animation: packet 3.2s ease-in-out infinite; }}
    .blink {{ animation: blink 1.1s steps(1) infinite; }}
    .grow {{ transform-box: fill-box; transform-origin: left center; animation: grow 1.1s ease both; }}
    .pop {{ animation: pop 0.55s ease both; }}
    @keyframes rise {{ from {{ opacity: 0; transform: translateY(12px); }} to {{ opacity: 1; transform: translateY(0); }} }}
    @keyframes pulse {{ 0%, 100% {{ opacity: 0.45; }} 50% {{ opacity: 1; }} }}
    @keyframes packet {{ 0% {{ transform: translateX(0); opacity: 0; }} 15% {{ opacity: 1; }} 85% {{ opacity: 1; }} 100% {{ transform: translateX(56px); opacity: 0; }} }}
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
    @keyframes pop {{ from {{ opacity: 0; transform: scale(0.92); }} to {{ opacity: 1; transform: scale(1); }} }}
    @keyframes sweep {{ from {{ transform: translateX(-180px); }} to {{ transform: translateX(980px); }} }}
    {extra_css}
    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
    }}
  </style>
  <rect width="{width}" height="{height}" rx="18" fill="{theme["bg"]}"/>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="17" fill="none" stroke="{theme["border"]}"/>
  <g clip-path="url(#frame)">
    {body}
  </g>
</svg>
"""


def render_hero(theme_name: str, data: dict, locale: str) -> str:
    theme = THEMES[theme_name]
    text = COPY[locale]
    css = """
    .line1 { animation: rise 0.6s ease both; }
    .line2 { animation: rise 0.6s ease 0.12s both; }
    .line3 { animation: rise 0.6s ease 0.24s both; }
    .chip { animation: pop 0.5s ease both; }
    .mark { animation: mark 7.2s linear infinite; }
    .mark2 { animation: mark 7.2s linear 2.4s infinite; }
    .mark3 { animation: mark 7.2s linear 4.8s infinite; }
    @keyframes mark { 0%, 28% { opacity: 1; } 34%, 100% { opacity: 0; } }
    """
    chips = ["C#", "JavaScript", "Java", "React", "TypeScript", "Python"]
    chip_svg = []
    x = 40
    for index, label in enumerate(chips):
        width = max(52, 22 + len(label) * 8)
        chip_svg.append(
            f'<g class="chip" style="animation-delay:{0.35 + index * 0.08:.2f}s">'
            f'<rect x="{x}" y="318" width="{width}" height="28" rx="14" fill="{theme["card2"]}" stroke="{theme["border"]}"/>'
            f'<text class="mono" x="{x + width / 2}" y="337" text-anchor="middle" font-size="12" fill="{theme["accent"]}">{escape(label)}</text>'
            f"</g>"
        )
        x += width + 10

    body = f"""
    <rect width="900" height="380" fill="{theme["bg"]}"/>
    <g opacity="0.9">
      {"".join(f'<line x1="{x}" y1="0" x2="{x}" y2="380" stroke="{theme["grid"]}"/>' for x in range(0, 901, 28))}
      {"".join(f'<line x1="0" y1="{y}" x2="900" y2="{y}" stroke="{theme["grid"]}"/>' for y in range(0, 381, 28))}
    </g>
    <rect x="24" y="22" width="852" height="36" rx="10" fill="{theme["card"]}" stroke="{theme["border"]}"/>
    <circle cx="44" cy="40" r="5" fill="#F07178"/>
    <circle cx="62" cy="40" r="5" fill="{theme["accent2"]}"/>
    <circle cx="80" cy="40" r="5" fill="{theme["accent"]}"/>
    <text class="mono" x="102" y="45" font-size="12" fill="{theme["muted"]}">{escape(text["hero_bar"])}</text>
    <circle class="pulse" cx="848" cy="40" r="5" fill="{theme["accent"]}"/>
    <text class="mono" x="834" y="45" text-anchor="end" font-size="12" fill="{theme["accent"]}">online</text>

    <text class="sans line1" x="40" y="118" font-size="42" font-weight="700" fill="{theme["text"]}">Kauã Sousa</text>
    <rect x="40" y="132" width="210" height="3" rx="1.5" fill="{theme["accent"]}"/>
    <text class="sans line2" x="40" y="168" font-size="18" fill="{theme["text"]}">{escape(text["role"])}</text>
    <text class="sans line3" x="40" y="198" font-size="14" fill="{theme["muted"]}">{escape(text["meta"])}</text>
    <text class="sans line3" x="40" y="224" font-size="14" fill="{theme["muted"]}">C#, JavaScript, Java, React, TypeScript</text>
    <text class="mono line3" x="40" y="252" font-size="13" fill="{theme["accent"]}">{escape(text["learning"])}</text>
    {"".join(chip_svg)}

    <rect x="528" y="78" width="332" height="214" rx="14" fill="{theme["card"]}" stroke="{theme["border"]}"/>
    <text class="mono" x="548" y="104" font-size="12" fill="{theme["muted"]}">request log</text>
    <circle class="pulse" cx="832" cy="99" r="4" fill="{theme["accent"]}"/>
    <rect class="mark" x="540" y="122" width="308" height="24" rx="6" fill="{theme["card2"]}"/>
    <rect class="mark2" x="540" y="152" width="308" height="24" rx="6" fill="{theme["card2"]}"/>
    <rect class="mark3" x="540" y="182" width="308" height="24" rx="6" fill="{theme["card2"]}"/>
    <text class="mono" x="548" y="138" font-size="13" fill="{theme["text"]}">GET  /api/health</text>
    <text class="mono" x="832" y="138" text-anchor="end" font-size="13" fill="{theme["ok"]}">200</text>
    <text class="mono" x="548" y="168" font-size="13" fill="{theme["text"]}">POST /api/v1/doacoes</text>
    <text class="mono" x="832" y="168" text-anchor="end" font-size="13" fill="{theme["ok"]}">201</text>
    <text class="mono" x="548" y="198" font-size="13" fill="{theme["text"]}">GET  /api/v1/pontos/filtro</text>
    <text class="mono" x="832" y="198" text-anchor="end" font-size="13" fill="{theme["ok"]}">200</text>
    <rect x="548" y="222" width="196" height="8" rx="4" fill="{theme["card2"]}"/>
    <rect class="packet" x="548" y="222" width="28" height="8" rx="4" fill="{theme["accent"]}"/>
    <text class="mono" x="548" y="258" font-size="12" fill="{theme["muted"]}">{escape(text["pipeline"])}</text>
    <rect class="blink" x="812" y="248" width="8" height="14" fill="{theme["accent"]}"/>
    """
    return svg_shell(900, 380, theme, body, css)


def scene_markup(kind: str, theme: dict, locale: str) -> str:
    text = COPY[locale]
    if kind == "museum":
        return f"""
        <rect x="548" y="28" width="320" height="124" rx="12" fill="{theme["card2"]}" stroke="{theme["border"]}"/>
        <text class="mono" x="564" y="52" font-size="11" fill="{theme["muted"]}">{escape(text["timeline"])}</text>
        <line x1="572" y1="86" x2="844" y2="86" stroke="{theme["border"]}" stroke-width="2"/>
        <circle class="pulse" cx="572" cy="86" r="6" fill="{theme["accent2"]}"/>
        <circle cx="662" cy="86" r="6" fill="{theme["accent"]}"/>
        <circle cx="752" cy="86" r="6" fill="{theme["accent"]}"/>
        <circle class="pulse" cx="844" cy="86" r="6" fill="{theme["accent2"]}"/>
        <text class="mono" x="564" y="122" font-size="12" fill="{theme["text"]}">POST /api/ai/eliza</text>
        <text class="mono" x="844" y="122" text-anchor="end" font-size="12" fill="{theme["ok"]}">200</text>
        """
    if kind == "tests":
        return f"""
        <rect x="548" y="28" width="320" height="124" rx="12" fill="{theme["card2"]}" stroke="{theme["border"]}"/>
        <text class="mono" x="564" y="52" font-size="11" fill="{theme["muted"]}">mvnw test</text>
        <text class="mono pop" x="564" y="80" font-size="13" fill="{theme["ok"]}">{escape(text["unit"])}</text>
        <text class="mono pop" x="564" y="104" font-size="13" fill="{theme["ok"]}" style="animation-delay:0.15s">{escape(text["api"])}</text>
        <text class="mono pop" x="564" y="128" font-size="13" fill="{theme["ok"]}" style="animation-delay:0.3s">{escape(text["e2e"])}</text>
        """
    if kind == "api":
        return f"""
        <rect x="548" y="28" width="320" height="124" rx="12" fill="{theme["card2"]}" stroke="{theme["border"]}"/>
        <text class="mono" x="564" y="52" font-size="11" fill="{theme["muted"]}">Expo  →  Spring Boot</text>
        <rect x="564" y="68" width="88" height="64" rx="8" fill="{theme["card"]}" stroke="{theme["border"]}"/>
        <text class="mono" x="608" y="104" text-anchor="middle" font-size="11" fill="{theme["text"]}">app</text>
        <rect class="packet" x="662" y="96" width="22" height="8" rx="4" fill="{theme["accent"]}"/>
        <rect x="760" y="68" width="88" height="64" rx="8" fill="{theme["card"]}" stroke="{theme["border"]}"/>
        <text class="mono" x="804" y="104" text-anchor="middle" font-size="11" fill="{theme["text"]}">API</text>
        """
    return f"""
    <rect x="548" y="28" width="320" height="124" rx="12" fill="{theme["card2"]}" stroke="{theme["border"]}"/>
    <text class="mono" x="564" y="52" font-size="11" fill="{theme["muted"]}">{escape(text["dispatch"])}</text>
        <rect x="564" y="68" width="100" height="28" rx="8" fill="{theme["card"]}" stroke="{theme["border"]}"/>
    <text class="mono" x="614" y="87" text-anchor="middle" font-size="11" fill="{theme["accent2"]}">{escape(text["incident"])}</text>
    <rect class="packet" x="676" y="78" width="22" height="8" rx="4" fill="{theme["accent"]}"/>
    <rect x="768" y="68" width="80" height="28" rx="8" fill="{theme["card"]}" stroke="{theme["border"]}"/>
    <text class="mono" x="808" y="87" text-anchor="middle" font-size="11" fill="{theme["accent"]}">{escape(text["crew"])}</text>
    <text class="mono" x="564" y="128" font-size="12" fill="{theme["text"]}">{escape(text["route"])}</text>
    """


def render_project(theme_name: str, project: dict, locale: str) -> str:
    theme = THEMES[theme_name]
    labels = project[locale]
    chips = []
    x = 32
    for label in project["stack"]:
        width = 18 + len(label) * 7.2
        chips.append(
            f'<rect x="{x:.1f}" y="122" width="{width:.1f}" height="24" rx="12" fill="{theme["card2"]}" stroke="{theme["border"]}"/>'
            f'<text class="mono" x="{x + width / 2:.1f}" y="138" text-anchor="middle" font-size="11" fill="{theme["accent"]}">{escape(label)}</text>'
        )
        x += width + 8
    body = f"""
    <rect width="900" height="180" fill="{theme["bg"]}"/>
    <text class="mono rise" x="32" y="40" font-size="12" fill="{theme["accent"]}">{escape(labels["kicker"])}</text>
    <text class="sans rise" x="32" y="74" font-size="26" font-weight="700" fill="{theme["text"]}">{escape(labels["name"])}</text>
    <text class="sans rise" x="32" y="104" font-size="14" fill="{theme["muted"]}">{escape(labels["line"])}</text>
    {"".join(chips)}
    {scene_markup(project["scene"], theme, locale)}
    """
    return svg_shell(900, 180, theme, body)


def busiest_label(busiest: dict | None, locale: str) -> str:
    if not busiest or int(busiest.get("count", 0)) <= 0:
        return "—"
    month = int(busiest["date"][5:7])
    day = busiest["date"][8:10]
    month_label = MONTHS_EN[month - 1] if locale == "en" else f"{month:02d}"
    return COPY[locale]["busiest"].format(count=busiest["count"], day=day, month=month_label)


def render_stats(theme_name: str, data: dict, locale: str) -> str:
    theme = THEMES[theme_name]
    text = COPY[locale]
    current, longest, busiest = streaks(data["contributions"])
    repos = int(data["user"].get("public_repos", 0))
    values = (
        str(data["total"]),
        str(repos),
        f"{current}d",
        f"{longest}d",
        busiest_label(busiest, locale),
    )
    tiles = list(zip(text["stats"], values))
    parts = [
        f'<rect width="900" height="148" fill="{theme["bg"]}"/>',
        f'<text class="mono" x="28" y="32" font-size="12" fill="{theme["muted"]}">{escape(text["stats_title"].format(date=data["generated_at"]))}</text>',
    ]
    width = 160
    gap = 12
    start = 28
    for index, (label, value) in enumerate(tiles):
        x = start + index * (width + gap)
        parts.append(
            f'<g class="pop" style="animation-delay:{index * 0.08:.2f}s">'
            f'<rect x="{x}" y="48" width="{width}" height="78" rx="12" fill="{theme["card"]}" stroke="{theme["border"]}"/>'
            f'<text class="sans" x="{x + 14}" y="82" font-size="20" font-weight="700" fill="{theme["text"]}">{escape(value)}</text>'
            f'<text class="mono" x="{x + 14}" y="106" font-size="11" fill="{theme["muted"]}">{escape(label)}</text>'
            f"</g>"
        )
    return svg_shell(900, 148, theme, "".join(parts))


def render_languages(theme_name: str, data: dict, locale: str) -> str:
    theme = THEMES[theme_name]
    text = COPY[locale]
    rows = top_languages(data["languages"])
    stack_rows = [
        ["C#", "JavaScript", "Java", "React", "TypeScript"],
        ["Python", "PostgreSQL", "MySQL", "Firebird"],
    ]
    parts = [
        f'<rect width="900" height="340" fill="{theme["bg"]}"/>',
        f'<text class="mono" x="28" y="32" font-size="12" fill="{theme["muted"]}">{escape(text["langs_title"])}</text>',
    ]
    for row_index, labels in enumerate(stack_rows):
        x = 28
        y = 48 + row_index * 40
        for label in labels:
            width = max(64, 24 + len(label) * 8)
            parts.append(
                f'<rect x="{x}" y="{y}" width="{width}" height="28" rx="14" fill="{theme["card"]}" stroke="{theme["border"]}"/>'
                f'<text class="mono" x="{x + width / 2:.1f}" y="{y + 19}" text-anchor="middle" font-size="12" fill="{theme["accent"]}">{escape(label)}</text>'
            )
            x += width + 10
    parts.append(
        f'<text class="mono" x="28" y="148" font-size="12" fill="{theme["muted"]}">{escape(text["langs_chart"])}</text>'
    )
    colors = [theme["accent"], theme["accent2"], "#7AA2F7", "#C0A0F0", theme["muted"]]
    for index, (name, _amount, ratio) in enumerate(rows):
        y = 164 + index * 32
        bar = max(8, int(560 * ratio))
        parts.append(
            f'<text class="sans" x="28" y="{y + 14}" font-size="14" fill="{theme["text"]}">{escape(name)}</text>'
            f'<rect x="180" y="{y}" width="560" height="16" rx="8" fill="{theme["card2"]}"/>'
            f'<rect class="grow" x="180" y="{y}" width="{bar}" height="16" rx="8" fill="{colors[index % len(colors)]}" style="animation-delay:{index * 0.08:.2f}s"/>'
            f'<text class="mono" x="756" y="{y + 13}" font-size="12" fill="{theme["muted"]}">{ratio * 100:.0f}%</text>'
        )
    return svg_shell(900, 340, theme, "".join(parts))


def render_calendar(theme_name: str, data: dict, locale: str) -> str:
    theme = THEMES[theme_name]
    text = COPY[locale]
    days = data["contributions"][-371:]
    if not days:
        days = []
    first = datetime.fromisoformat(days[0]["date"]).date() if days else date.today()
    pad = first.weekday()  # Monday=0
    cells = [None] * pad + days
    while len(cells) % 7:
        cells.append(None)

    parts = [
        f'<rect width="900" height="196" fill="{theme["bg"]}"/>',
        f'<text class="mono" x="28" y="32" font-size="12" fill="{theme["muted"]}">{escape(text["calendar"])}</text>',
    ]
    size = 11
    gap = 3
    origin_x = 28
    origin_y = 52
    level_color = {
        0: theme["dot0"],
        1: theme["dot1"],
        2: theme["dot2"],
        3: theme["dot3"],
        4: theme["dot4"],
    }
    for index, day in enumerate(cells):
        week = index // 7
        weekday = index % 7
        x = origin_x + week * (size + gap)
        y = origin_y + weekday * (size + gap)
        if day is None:
            continue
        level = int(day.get("level", 0))
        delay = week * 0.012
        parts.append(
            f'<rect class="pop" x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{level_color.get(level, theme["dot0"])}" style="animation-delay:{delay:.3f}s">'
            f'<title>{escape(day["date"])}: {int(day.get("count", 0))}</title>'
            f"</rect>"
        )
    legend_x = 28
    parts.append(f'<text class="mono" x="{legend_x}" y="178" font-size="11" fill="{theme["muted"]}">{escape(text["less"])}</text>')
    for i, level in enumerate(range(5)):
        parts.append(
            f'<rect x="{legend_x + 48 + i * 16}" y="168" width="11" height="11" rx="2" fill="{level_color[level]}"/>'
        )
    parts.append(f'<text class="mono" x="{legend_x + 136}" y="178" font-size="11" fill="{theme["muted"]}">{escape(text["more"])}</text>')
    return svg_shell(900, 196, theme, "".join(parts))


def calendar_cells(contributions: list[dict]) -> tuple[list[dict | None], int]:
    days = contributions[-371:]
    first = datetime.fromisoformat(days[0]["date"]).date() if days else date.today()
    pad = first.weekday()
    cells: list[dict | None] = [None] * pad + days
    while len(cells) % 7:
        cells.append(None)
    return cells, pad


def render_snake(theme_name: str, data: dict, locale: str) -> str:
    theme = THEMES[theme_name]
    text = COPY[locale]
    cells, _pad = calendar_cells(data["contributions"])
    size = 11
    gap = 3
    origin_x = 28
    origin_y = 52
    level_color = {
        0: theme["dot0"],
        1: theme["dot1"],
        2: theme["dot2"],
        3: theme["dot3"],
        4: theme["dot4"],
    }
    parts = [
        f'<rect width="900" height="196" fill="{theme["bg"]}"/>',
        f'<text class="mono" x="28" y="32" font-size="12" fill="{theme["muted"]}">{escape(text["snake"])}</text>',
    ]
    path_points: list[tuple[float, float]] = []
    for index, day in enumerate(cells):
        week = index // 7
        weekday = index % 7
        x = origin_x + week * (size + gap)
        y = origin_y + weekday * (size + gap)
        if day is None:
            continue
        level = int(day.get("level", 0))
        parts.append(
            f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2" fill="{level_color.get(level, theme["dot0"])}"/>'
        )
        if int(day.get("count", 0)) > 0:
            path_points.append((x + size / 2, y + size / 2))

    if len(path_points) >= 2:
        d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in path_points)
        duration = max(10, min(22, len(path_points) * 0.45))
        parts.append(f'<path id="trail" d="{d}" fill="none" stroke="none"/>')
        for offset, radius, opacity in ((0, 5.2, 1), (0.18, 4.4, 0.75), (0.36, 3.6, 0.5), (0.54, 2.8, 0.3)):
            begin = duration * offset
            parts.append(
                f'<circle r="{radius}" fill="{theme["accent"]}" opacity="{opacity}">'
                f'<animateMotion dur="{duration:.1f}s" begin="-{begin:.2f}s" repeatCount="indefinite" rotate="auto">'
                f'<mpath href="#trail" xlink:href="#trail"/>'
                f"</animateMotion>"
                f"</circle>"
            )
    return svg_shell(900, 196, theme, "".join(parts))


def render_footer(theme_name: str, locale: str) -> str:
    theme = THEMES[theme_name]
    body = f"""
    <rect width="900" height="88" fill="{theme["bg"]}"/>
    <text class="sans" x="450" y="40" text-anchor="middle" font-size="16" fill="{theme["text"]}">{escape(COPY[locale]["footer"])}</text>
    <text class="mono" x="450" y="64" text-anchor="middle" font-size="12" fill="{theme["accent"]}">github.com/kauasousaa</text>
    """
    return svg_shell(900, 88, theme, body)


def write(locale: str, name: str, content: str) -> None:
    folder = ASSETS / "en" if locale == "en" else ASSETS
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(content, encoding="utf-8")


def main() -> None:
    data = load_profile()
    for locale in COPY:
        for theme_name in THEMES:
            write(locale, f"hero-{theme_name}.svg", render_hero(theme_name, data, locale))
            write(locale, f"stats-{theme_name}.svg", render_stats(theme_name, data, locale))
            write(locale, f"langs-{theme_name}.svg", render_languages(theme_name, data, locale))
            write(locale, f"calendar-{theme_name}.svg", render_calendar(theme_name, data, locale))
            write(locale, f"snake-{theme_name}.svg", render_snake(theme_name, data, locale))
            write(locale, f"footer-{theme_name}.svg", render_footer(theme_name, locale))
            for project in PROJECTS:
                write(locale, f"project-{project['slug']}-{theme_name}.svg", render_project(theme_name, project, locale))
    snapshot = {
        "generated_at": data["generated_at"],
        "total": data["total"],
        "public_repos": data["user"].get("public_repos"),
        "languages": data["languages"],
    }
    (ASSETS / "profile-data.json").write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print(f"Gerados SVGs em {ASSETS}")


if __name__ == "__main__":
    main()
