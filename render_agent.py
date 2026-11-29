"""Render agent: builds dark.svg and light.svg from the avatar, profile.json and live data."""
import json, os, pathlib
from xml.sax.saxutils import escape
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent
THEMES = {
    "dark": dict(bg="#0A101F", panel="#0F172A", accent="#22D3EE", muted="#94A3B8", text="#E2E8F0", violet="#A78BFA", live="#10B981"),
    "light": dict(bg="#F8FAFC", panel="#FFFFFF", accent="#0891B2", muted="#475569", text="#0F172A", violet="#7C3AED", live="#047857"),
}
GRID, SIZE, X, Y, BANDS = 168, 396, 42, 92, 24

def portrait():
    """Full-colour pixel matrix of the avatar, one <path> per colour in each reveal band."""
    src = ROOT / "avatar.png"
    if not src.exists():
        src = ROOT / "avatar-fallback.png"
    img = Image.open(src).convert("RGB").resize((GRID, GRID), Image.LANCZOS)
    q = img.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal, px = q.getpalette(), q.load()
    mid, step, out = GRID / 2, GRID // BANDS, []
    for band in range(BANDS):
        paths = {}
        for row_ in range(band * step, (band + 1) * step):
            col = 0
            while col < GRID:
                c, end = px[col, row_], col + 1
                while end < GRID and px[end, row_] == c:
                    end += 1
                half = max(mid ** 2 - (row_ + .5 - mid) ** 2, 0) ** .5  # circular crop
                a, b = max(col, round(mid - half)), min(end, round(mid + half))
                if b > a:
                    paths.setdefault(c, []).append(f"M{a} {row_}h{b-a}v1h{a-b}z")
                col = end
        body = "".join('<path fill="#%02x%02x%02x" d="%s"/>' % (*pal[c*3:c*3+3], "".join(d)) for c, d in paths.items())
        out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{.1+band*.06:.2f}s" dur="0.5s" fill="freeze"/>{body}</g>')
    return f'<g transform="translate({X} {Y}) scale({SIZE/GRID:.5f})" shape-rendering="crispEdges">{"".join(out)}</g>'

def row(label, value, y, t, color):
    # textLength fixes the width on every OS, so the leader never overlaps the text
    lw, vw = len(label) * 7.4, len(value) * 7.4
    return (f'<text x="490" y="{y}" fill="{t["muted"]}" textLength="{lw:.0f}" lengthAdjust="spacingAndGlyphs">{escape(label)}</text>'
            f'<path d="M{498+lw:.0f} {y-3}H{1122-vw:.0f}" stroke="{t["accent"]}" stroke-width="2" stroke-dasharray="2 5" opacity="0.7"/>'
            f'<text x="1130" y="{y}" text-anchor="end" fill="{color}" textLength="{vw:.0f}" lengthAdjust="spacingAndGlyphs">{escape(value)}</text>')

def live_rows(d):
    if not d:
        return [(k, "syncing...") for k in ("Live.GitHub", "Live.Activity", "Live.TopLangs", "Live.LatestPush")]
    latest = d.get("latest_repo") or "-"
    n = d.get("contributions")
    return [
        ("Live.GitHub", f'{d["repos"]} public repos · {d["stars"]} stars · {d["followers"]} followers'),
        ("Live.Activity", "-" if n is None else f"{n} contributions / 12 months"),
        ("Live.TopLangs", ", ".join(d.get("languages") or []) or "-"),
        ("Live.LatestPush", latest if len(latest) <= 40 else latest[:37] + "..."),
    ]

def build(theme, cfg, data, art):
    t = THEMES[theme]
    contact = os.environ.get("PANEL_EMAIL", "").strip()  # set by the owner, never stored in the code
    title = contact or f'{cfg["user"].lower()}@github'
    rows = cfg["rows"] + ([["Grid.Mail", contact]] if contact else [])
    s = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="610" viewBox="0 0 1180 610" font-family="Consolas, 'DejaVu Sans Mono', monospace">
<rect x="1" y="1" width="1178" height="608" rx="14" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="2"/>
<circle cx="52" cy="32" r="7" fill="#EF4444"/><circle cx="74" cy="32" r="7" fill="#F59E0B"/><circle cx="96" cy="32" r="7" fill="#10B981"/>
<text x="590" y="37" font-size="13" text-anchor="middle" fill="{t["muted"]}">{escape(title)} - % ./profile.sh --live</text>
<g><rect x="980" y="18" width="70" height="24" rx="12" fill="#B91C1C"><animate attributeName="opacity" values="1;0.5;1" dur="1.6s" repeatCount="indefinite"/></rect><text x="1015" y="35" font-size="12" text-anchor="middle" fill="white">● LIVE</text></g>
<rect x="30" y="55" width="420" height="535" rx="10" fill="{t["panel"]}" stroke="{t["accent"]}" stroke-width="1.5"/>
<text x="45" y="78" font-size="13" fill="{t["accent"]}">VISUAL.MAP — @{escape(cfg["user"])}</text>''',
         art,
         f'<circle cx="240" cy="290" r="200" fill="none" stroke="{t["violet"]}" stroke-width="3"/>',
         f'<circle cx="240" cy="290" r="205" fill="none" stroke="{t["accent"]}" stroke-dasharray="3 9"><animateTransform attributeName="transform" type="rotate" from="0 240 290" to="360 240 290" dur="60s" repeatCount="indefinite"/></circle>',
         f'<text x="240" y="533" font-size="22" font-weight="bold" text-anchor="middle" fill="{t["text"]}">{escape(cfg["display_name"])}</text>',
         f'<text x="240" y="558" font-size="14" text-anchor="middle" fill="{t["muted"]}">{escape(cfg["user"])} · {escape(cfg["pronouns"])}</text>',
         f'<rect x="470" y="55" width="680" height="535" rx="10" fill="{t["panel"]}" stroke="{t["accent"]}" stroke-width="1.5"/>',
         f'<text x="490" y="82" font-size="13" fill="{t["accent"]}">SYSTEM.INFO</text><g font-size="13.5">']
    y = 108
    for label, value in rows:
        s.append(row(label, value, y, t, t["text"]))
        y += 22
    y += 4
    s.append(f'<text x="490" y="{y}" font-size="13" fill="{t["live"]}">LIVE.FEED — public GitHub data</text>')
    for label, value in live_rows(data):
        y += 23
        s.append(row(label, value, y, t, t["live"]))
    stamp = f'last change {data["updated"]}' if data.get("updated") else "waiting for first sync"
    s.append(f'</g><text x="490" y="578" font-size="12" fill="{t["muted"]}">▸ {stamp} · more in README ↓ <tspan fill="{t["live"]}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/>▌</tspan></text>\n</svg>\n')
    return "\n".join(s)

def main():
    cfg = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    path = ROOT / "live.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    art = portrait()
    for theme in THEMES:
        (ROOT / f"{theme}.svg").write_text(build(theme, cfg, data, art), encoding="utf-8")

if __name__ == "__main__":
    main()
