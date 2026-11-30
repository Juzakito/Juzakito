"""Stats agent: draws the GitHub stats and top languages cards from live.json (no external stats server)."""
import json, pathlib
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent
W, H = 578, 220

def frame(title, t, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="Consolas, \'Liberation Mono\', \'DejaVu Sans Mono\', monospace" role="img" aria-label="{title}">'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="10" fill="{t["panel"]}" stroke="{t["cyan"]}" stroke-opacity=".35"/>'
            f'<text x="24" y="36" font-size="16" font-weight="700" fill="{t["cyan"]}">{title}</text>'
            f'<path d="M24 50H{W - 24}" stroke="{t["dim"]}" opacity=".35"/>{body}</svg>\n')

def stats_card(live, t):
    rows = [("Stars earned", live.get("stars")), ("Commits", live.get("commits")),
            ("Pull requests", live.get("prs")), ("Issues", live.get("issues")),
            ("Repos contributed to", live.get("contributed_to"))]
    body = []
    for i, (label, value) in enumerate(rows):
        y = 80 + i * 29
        body.append(f'<circle cx="29" cy="{y - 5}" r="4" fill="{t["dot"]}"/>'
                    f'<text x="46" y="{y}" font-size="15" fill="{t["muted"]}">{label}</text>'
                    f'<text x="{W - 24}" y="{y}" text-anchor="end" font-size="17" font-weight="700" fill="{t["text"]}">'
                    f'{"-" if value is None else value}</text>')
    body.append(f'<text x="{W - 24}" y="36" text-anchor="end" font-size="11" fill="{t["muted"]}">updated {escape(live.get("updated", "-"))}</text>')
    return frame("GitHub stats", t, "".join(body))

def languages_card(live, t):
    sizes = sorted((live.get("language_bytes") or {}).items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in sizes)
    if not total:
        return frame("Top languages", t, f'<text x="24" y="90" font-size="14" fill="{t["muted"]}">syncing...</text>')
    shown = sizes[:5] + ([("Other", sum(v for _, v in sizes[5:]))] if len(sizes) > 5 else [])
    colors = [t["dot"], t["cyan"], t["live"], "#F59E0B", "#EC4899", t["dim"]]
    body, x, width = [f'<clipPath id="bar"><rect x="24" y="68" width="{W - 48}" height="14" rx="7"/></clipPath><g clip-path="url(#bar)">'], 24.0, W - 48
    for (_, size), color in zip(shown, colors):
        part = width * size / total
        body.append(f'<rect x="{x:.2f}" y="68" width="{part:.2f}" height="14" fill="{color}"/>')
        x += part
    body.append("</g>")
    for i, ((name, size), color) in enumerate(zip(shown, colors)):
        cx, y = 24 + (i % 2) * 280, 118 + (i // 2) * 34
        body.append(f'<circle cx="{cx + 5}" cy="{y - 5}" r="5" fill="{color}"/>'
                    f'<text x="{cx + 20}" y="{y}" font-size="14" fill="{t["text"]}">{escape(name[:16])}</text>'
                    f'<text x="{cx + 250}" y="{y}" text-anchor="end" font-size="14" fill="{t["muted"]}">{size / total:.1%}</text>')
    return frame("Top languages", t, "".join(body))

def main(themes):
    path = ROOT / "live.json"
    live = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for name, t in themes.items():
        (ROOT / f"stats-{name}.svg").write_text(stats_card(live, t), encoding="utf-8")
        (ROOT / f"languages-{name}.svg").write_text(languages_card(live, t), encoding="utf-8")
