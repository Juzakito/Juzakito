"""Projects agent: builds the projects panel from projects.json plus live GitHub data."""
import base64, datetime, json, math, pathlib, textwrap
from xml.sax.saxutils import escape
import data_agent

ROOT = pathlib.Path(__file__).resolve().parent
CARD_W, CARD_H = 578, 168

def fetch(projects):
    """Merges live data into the cache. A failed request keeps the last good values."""
    path = ROOT / "projects-live.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for p in projects:
        if p.get("private") or not p.get("repo"):
            continue
        try:
            url = f'https://api.github.com/repos/{p["repo"]}'
            info = data_agent.api(url)
            if info.get("private"):
                continue
            cache[p["repo"]] = {"stars": info["stargazers_count"], "pushed_at": info["pushed_at"],
                                "languages": data_agent.api(url + "/languages")}
        except Exception as e:
            print(f'::warning::Could not read {p["repo"]}: {e}')
    if cache:
        path.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return cache

def logo(p, t):
    """Project image embedded in the SVG; falls back to the first letter."""
    path = ROOT / p.get("logo", "")
    if p.get("logo") and path.is_file():
        data = base64.b64encode(path.read_bytes()).decode()
        return f'<image x="14" y="46" width="42" height="42" href="data:image/png;base64,{data}"/>'
    return (f'<rect x="16" y="48" width="38" height="38" rx="9" fill="{t["pill"]}"/>'
            f'<text x="35" y="73" text-anchor="middle" font-size="18" font-weight="700" fill="{t["pilltext"]}">{escape(p["name"][0].upper())}</text>')

def card(p, d, i, x, y, t):
    href = p.get("url") or f'https://github.com/{p["repo"]}'
    header = p.get("header") or p.get("repo") or p["name"]
    s = [f'<g transform="translate({x} {y})"><a href="{escape(href)}">',
         f'<rect width="{CARD_W}" height="{CARD_H}" rx="10" fill="{t["panel"]}" stroke="{t["cyan"]}" stroke-opacity=".35"/>',
         f'<path d="M0 30H{CARD_W}" stroke="{t["dim"]}" opacity=".25"/>',
         f'<text x="18" y="19" font-size="10.5" fill="{t["muted"]}">• {escape(header)}</text>',
         f'<circle cx="{CARD_W - 16}" cy="15" r="3.5" fill="{t["live"]}"><animate attributeName="opacity" values="1;.2;1" dur="2s" begin="{i * .3}s" repeatCount="indefinite"/></circle>',
         logo(p, t),
         f'<text x="68" y="63" font-size="16" font-weight="700" fill="{t["text"]}">{escape(p["name"])}<tspan fill="{t["cyan"]}">_</tspan></text>']
    for n, line in enumerate(textwrap.wrap(p["description"], 42)[:2]):
        s.append(f'<text x="68" y="{83 + n * 15}" font-size="11" fill="{t["muted"]}">{escape(line)}</text>')
    tx = 68
    for tag in p["tags"][:3]:
        w = len(tag) * 6.6 + 16
        s.append(f'<rect x="{tx:.0f}" y="115" width="{w:.0f}" height="18" rx="9" fill="{t["pill"]}"/><text x="{tx + w / 2:.0f}" y="127.5" text-anchor="middle" font-size="10" fill="{t["pilltext"]}">{escape(tag)}</text>')
        tx += w + 7
    pushed = (d.get("pushed_at") or "")[:10]
    if pushed:
        foot = f'★ {d["stars"]}   updated {pushed}'
    elif p.get("status"):
        foot = escape(p["status"])
    else:
        foot = "syncing..."
    s.append(f'<text x="68" y="153" font-size="11" fill="{t["muted"]}" xml:space="preserve">{foot}</text>')
    langs = sorted((d.get("languages") or p.get("languages") or {}).items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs)
    if total:
        cx, cy, r, start = CARD_W - 55, 99, 28, 0.0
        circ = 2 * math.pi * r
        colors = [t["dot"], t["cyan"], t["live"], t["dim"]]
        shown = langs[:3] + ([("Other", sum(v for _, v in langs[3:]))] if len(langs) > 3 else [])
        for (name, size), color in zip(shown, colors):
            frac = size / total
            s.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="9" stroke-dasharray="{frac * circ:.1f} {circ:.1f}" stroke-dashoffset="{-start * circ:.1f}" transform="rotate(-90 {cx} {cy})"/>')
            start += frac
        s.append(f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="11" font-weight="700" fill="{t["text"]}">{langs[0][1] / total:.0%}</text>')
        for n, ((name, size), color) in enumerate(zip(shown[:3], colors)):
            ly = 80 + n * 18
            s.append(f'<circle cx="{CARD_W - 190}" cy="{ly}" r="3.5" fill="{color}"/><text x="{CARD_W - 181}" y="{ly + 4}" font-size="10" fill="{t["muted"]}">{escape(name[:11])} {size / total:.0%}</text>')
    s.append("</a></g>")
    return "".join(s)

def main():
    from render_agent import THEMES
    projects = json.loads((ROOT / "projects.json").read_text(encoding="utf-8"))
    cache = fetch(projects)
    height = 42 + math.ceil(len(projects) / 2) * (CARD_H + 12)
    for theme, t in THEMES.items():
        cards = "".join(card(p, cache.get(p["repo"], {}), i, 5 + (i % 2) * (CARD_W + 14), 38 + (i // 2) * (CARD_H + 12), t)
                        for i, p in enumerate(projects))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="{height}" viewBox="0 0 1180 {height}" font-family="Consolas, \'Liberation Mono\', monospace">'
               f'<rect width="1180" height="{height}" rx="12" fill="{t["bg"]}"/><text x="10" y="20" font-size="12" letter-spacing="2" fill="{t["cyan"]}">PROJECTS.LIST</text>'
               f'<text x="140" y="20" font-size="10.5" fill="{t["dim"]}">./projects.sh --all</text><path d="M5 28H1175" stroke="{t["cyan"]}" opacity=".5"/>{cards}</svg>\n')
        (ROOT / f"projects-{theme}.svg").write_text(svg, encoding="utf-8")
