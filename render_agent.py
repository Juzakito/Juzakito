"""Render agent: builds the animated banner (dark.svg / light.svg), then the projects panel and README."""
import json, os, pathlib, random
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent
THEMES = {
    "dark": dict(bg="#0A101F", panel="#0C1426", cyan="#22D3EE", muted="#94A3B8", dim="#475569", text="#F8FAFC", dot="#A78BFA", live="#10B981", pill="#4C1D95", pilltext="#EDE9FE"),
    "light": dict(bg="#F8FAFC", panel="#FFFFFF", cyan="#0891B2", muted="#475569", dim="#94A3B8", text="#0F172A", dot="#6D28D9", live="#047857", pill="#EDE9FE", pilltext="#4C1D95"),
}
W, H = 230, 270                      # dot grid of the portrait
CELL, OX, OY = 1.65, 46, 100         # placement inside the VISUAL.MAP frame
LOOP, PARTICLES = 32, 900
# loop timeline: portrait, </>, J, K, scannable QR (held about 9 s), back to portrait
KEYS = [0, 6, 7.5, 9.5, 11, 13, 14.5, 16.5, 18, 29, 30.5, LOOP]
# QR code for https://www.linkedin.com/in/jmgonzalezz/ (precomputed, so the workflow needs no extra library)
QR = [
    "11111110101101111110001111111",
    "10000010011011000101001000001",
    "10111010011100110111001011101",
    "10111010101001101010001011101",
    "10111010111000011110001011101",
    "10000010101100101001101000001",
    "11111110101010101010101111111",
    "00000000101100011111100000000",
    "10001011101010000110111111001",
    "10011001111100011110101111111",
    "00101010101111011010000110001",
    "00011001010100001111111011011",
    "10011111010100111100110000010",
    "00100000101100111110001011111",
    "00000110100001111100110011101",
    "11100001101000100110001000011",
    "01100111011111110100110100010",
    "10001000000010111110001111011",
    "00011011100101110010000010101",
    "00000101011111000100110000011",
    "11000011111001010111111111001",
    "00000000101011111111100010001",
    "11111110110010010011101011101",
    "10000010010000100111100010011",
    "10111010111011100101111111001",
    "10111010001101011110110100001",
    "10111010011111110001010001111",
    "10000010010101010100110011011",
    "11111110110110010100111110010",
]
QR_MODULE = 6                        # grid units per QR module
QR_X, QR_Y = (W - len(QR) * QR_MODULE) // 2, (H - len(QR) * QR_MODULE) // 2

def load_avatar():
    src = ROOT / "avatar.png"
    if not src.exists():
        src = ROOT / "avatar-fallback.png"
    return Image.open(src).convert("RGB")

def portrait_dots(theme):
    """Dithers the avatar into a set of (x, y) dots. The plain white backdrop stays empty."""
    img = load_avatar().resize((W, W), Image.LANCZOS)
    mask = img.copy()
    key = (255, 0, 255)
    for x in range(0, W, 3):          # flood fill the white background from the border
        for pt in ((x, 0), (x, W - 1), (0, x), (W - 1, x)):
            if min(mask.getpixel(pt)) > 232:
                ImageDraw.floodfill(mask, pt, key, thresh=22)
    gray = ImageEnhance.Contrast(img.convert("L")).enhance(1.3)
    gray = gray.filter(ImageFilter.UnsharpMask(radius=2, percent=160))
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES)
    tone = Image.new("L", (W, W), 0)
    for y in range(W):
        for x in range(W):
            if mask.getpixel((x, y)) == key:
                continue
            v = gray.getpixel((x, y))
            e = edges.getpixel((x, y)) if 1 < x < W - 2 and 1 < y < W - 2 else 0
            if theme == "dark":       # light areas glow; edges keep dark shapes readable
                d = (v / 255) ** 1.6 * 235 + min(e, 90) * .9 + 12
            else:                     # on white, ink goes where the picture is dark
                d = (1 - v / 255) ** .85 * 235 + min(e, 90) * .9 + 14
            tone.putpixel((x, y), int(min(d, 255)))
    bits = tone.convert("1")          # Floyd-Steinberg
    top = (H - W) // 2
    return [(x, y + top) for y in range(W) for x in range(W) if bits.getpixel((x, y))]

def shape_dots(draw_fn, rnd):
    m = Image.new("1", (W, H), 0)
    draw_fn(ImageDraw.Draw(m))
    pts = [(x, y) for y in range(H) for x in range(W) if m.getpixel((x, y))]
    return rnd.sample(pts, PARTICLES)

def code_shape(d):                    # </>
    d.line([(75, 85), (30, 135), (75, 185)], fill=1, width=17)
    d.line([(135, 72), (95, 198)], fill=1, width=17)
    d.line([(155, 85), (200, 135), (155, 185)], fill=1, width=17)

def k_shape(d):                       # K for Kuota
    d.line([(72, 65), (72, 205)], fill=1, width=24)
    d.line([(163, 68), (82, 140)], fill=1, width=24)
    d.line([(103, 123), (168, 205)], fill=1, width=24)

def j_shape(d):                       # J for Jose
    d.line([(100, 70), (175, 70)], fill=1, width=24)
    d.line([(145, 70), (145, 165)], fill=1, width=24)
    d.arc([64, 117, 157, 210], 0, 180, fill=1, width=24)

def qr_shape(d):                      # same layout as the real QR, so particles land on it
    for r, line in enumerate(QR):
        for c, bit in enumerate(line):
            if bit == "1":
                x, y = QR_X + c * QR_MODULE, QR_Y + r * QR_MODULE
                d.rectangle([x, y, x + QR_MODULE - 1, y + QR_MODULE - 1], fill=1)

def qr_card(t):
    """Crisp, high-contrast QR with a 4-module quiet zone; dots alone cannot be scanned."""
    pad, side = 4 * QR_MODULE, len(QR) * QR_MODULE
    path = "".join(f"M{QR_X + c * QR_MODULE} {QR_Y + r * QR_MODULE}h{QR_MODULE}v{QR_MODULE}h-{QR_MODULE}z"
                   for r, line in enumerate(QR) for c, bit in enumerate(line) if bit == "1")
    times = ";".join(f"{k / LOOP:.4f}" for k in (0, 18.3, 19.2, 28.4, 29, LOOP))
    return (f'<g opacity="0" shape-rendering="crispEdges"><animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" keyTimes="{times}" values="0;0;1;1;0;0"/>'
            f'<rect x="{QR_X - pad}" y="{QR_Y - pad}" width="{side + 2 * pad}" height="{side + 2 * pad}" rx="6" fill="#FFFFFF"/>'
            f'<path d="{path}" fill="#0A101F"/>'
            f'<text x="{W / 2}" y="{QR_Y + side + pad + 16}" text-anchor="middle" font-size="9" fill="{t["cyan"]}">SCAN → LinkedIn</text></g>')

def visual_map(theme, t):
    rnd = random.Random(7)            # fixed seed: same input gives the same file
    dots = portrait_dots(theme)
    keytimes = ";".join(f"{k / LOOP:.4f}" for k in KEYS)
    # static portrait, revealed in random groups, hidden while the particles travel
    order = dots[:]
    rnd.shuffle(order)
    groups = []
    for i in range(24):
        d = "".join(f"M{x} {y}h1v1h-1z" for x, y in order[i::24])
        groups.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{.2 + i * .07:.2f}s" dur=".8s" fill="freeze"/><path d="{d}"/></g>')
    portrait = (f'<g><animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" keyTimes="{keytimes}" '
                f'values="1;1;0;0;0;0;0;0;0;0;1;1"/>{"".join(groups)}</g>')
    # particles: sorted by position so each one travels a short, coherent path
    arrange = lambda pts: sorted(pts, key=lambda p: (p[0] // 14, p[1]))
    home = arrange(rnd.sample(dots, min(PARTICLES, len(dots))))
    shapes = [arrange(shape_dots(f, rnd))[:len(home)] for f in (code_shape, j_shape, k_shape, qr_shape)]
    splines = ";".join([".45 0 .25 1"] * (len(KEYS) - 1))
    parts = []
    for p0, a, b, c, e in zip(home, *shapes):
        seq = [p0, p0, a, a, b, b, c, c, e, e, p0, p0]
        vals = ";".join(f"{x} {y}" for x, y in seq)
        parts.append(f'<path d="M0 0h1.7v1.7h-1.7z"><animateTransform attributeName="transform" type="translate" dur="{LOOP}s" '
                     f'repeatCount="indefinite" calcMode="spline" keySplines="{splines}" keyTimes="{keytimes}" values="{vals}"/></path>')
    swarm = (f'<g opacity="0"><animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" keyTimes="{keytimes}" '
             f'values="0;0;1;1;1;1;1;1;1;1;0;0"/><g><animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" '
             f'keyTimes="{";".join(f"{k / LOOP:.4f}" for k in (0, 18.3, 19.2, 28.4, 29, LOOP))}" values="1;1;0;0;1;1"/>{"".join(parts)}</g></g>')
    return f'<g transform="translate({OX} {OY}) scale({CELL})" fill="{t["dot"]}">{portrait}{swarm}{qr_card(t)}</g>'

def row(label, value, y, t, delay):
    lw, vw = len(label) * 8.1, len(value) * 8.1   # textLength keeps widths equal on every OS
    return (f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{delay:.2f}s" dur=".4s" fill="freeze"/>'
            f'<text x="470" y="{y}" fill="{t["cyan"]}" textLength="{lw:.0f}" lengthAdjust="spacingAndGlyphs">{escape(label)}</text>'
            f'<path d="M{480 + lw:.0f} {y - 3}H{1115 - vw:.0f}" stroke="{t["dim"]}" stroke-width="2" stroke-dasharray="2 6"/>'
            f'<text x="1125" y="{y}" text-anchor="end" font-weight="700" fill="{t["text"]}" textLength="{vw:.0f}" lengthAdjust="spacingAndGlyphs">{escape(value)}</text></g>')

def divider(title, y, t):
    return (f'<text x="470" y="{y}" font-size="12" fill="{t["muted"]}">- {title}</text>'
            f'<path d="M{490 + len(title) * 8} {y - 4}H1125" stroke="{t["dim"]}" stroke-dasharray="5 4" opacity=".6"/>')

def live_block(t):
    path = ROOT / "live.json"
    if not path.exists():
        return []
    d = json.loads(path.read_text(encoding="utf-8"))
    n = d.get("contributions")
    rows = [("Live.GitHub", f'{d["repos"]} public repos · {d["stars"]} stars · {d["followers"]} followers')]
    if n is not None:
        rows.append(("Live.Activity", f"{n} contributions / 12 months"))
    rows.append(("Live.LatestPush", (d.get("latest_repo") or "-")[:40]))
    return rows

def banner(theme, cfg):
    t = THEMES[theme]
    contact = os.environ.get("PANEL_EMAIL", "").strip()  # set by the owner, never stored in the code
    handle = contact or f'{cfg["user"].lower()}@github'
    who, stack, grid = cfg["sections"]
    if contact:
        grid = [["Grid.Mail", contact]] + grid
    grad = "".join(f'<stop offset="{o}" stop-color="{a}"><animate attributeName="stop-color" values="{a};{b};{c};{a}" dur="10s" repeatCount="indefinite"/></stop>'
                   for o, a, b, c in ((0, "#7C3AED", "#22D3EE", "#10B981"), (1, "#10B981", "#7C3AED", "#22D3EE")))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="610" viewBox="0 0 1180 610" font-family="Consolas, \'Liberation Mono\', \'DejaVu Sans Mono\', monospace" role="img" aria-label="{escape(cfg["display_name"])}">',
         f'<defs><linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">{grad}</linearGradient></defs>',
         f'<rect x="2" y="2" width="1176" height="606" rx="16" fill="{t["bg"]}" stroke="url(#edge)" stroke-width="2"/>',
         f'<path d="M3 48H1177" stroke="{t["dim"]}" opacity=".25"/>',
         '<circle cx="30" cy="25" r="6" fill="#FF5F56"/><circle cx="50" cy="25" r="6" fill="#FFBD2E"/><circle cx="70" cy="25" r="6" fill="#27C93F"/>',
         f'<text x="590" y="29" text-anchor="middle" font-size="12" fill="{t["muted"]}">{escape(handle)} - % ./profile.sh --live</text>',
         f'<text x="38" y="74" font-size="10" letter-spacing="3" fill="{t["dim"]}">VISUAL.MAP</text>',
         f'<rect x="36" y="84" width="400" height="492" fill="{t["panel"]}" stroke="{t["cyan"]}" stroke-opacity=".25"/>',
         f'<path d="M36 100V84h16M420 84h16v16M436 560v16h-16M52 576H36v-16" fill="none" stroke="{t["cyan"]}" stroke-width="2"/>',
         visual_map(theme, t),
         f'<text x="470" y="82" font-size="13" letter-spacing="2" fill="{t["cyan"]}">SYSTEM.INFO</text>',
         f'<path d="M580 78H1055" stroke="{t["dim"]}" opacity=".3"/>',
         '<text x="1125" y="82" text-anchor="end" font-size="12" font-weight="700" fill="#EF4444">● LIVE<animate attributeName="opacity" values="1;.25;1" dur="1.6s" repeatCount="indefinite"/></text>',
         f'<rect x="470" y="96" width="{len(handle) * 8.1 + 20:.0f}" height="22" rx="4" fill="{t["pill"]}"/>',
         f'<text x="480" y="112" font-size="13.5" font-weight="700" fill="{t["pilltext"]}" textLength="{len(handle) * 8.1:.0f}" lengthAdjust="spacingAndGlyphs">{escape(handle)}</text>',
         '<g font-size="13.5">']
    y, delay = 140, .9
    for i, block in enumerate((who, stack, grid)):
        if i:
            y += 4
            s.append(divider("Stack" if i == 1 else "Contact", y, t))
            y += 22
        for label, value in block:
            s.append(row(label, value, y, t, delay))
            y += 21
            delay += .1
    live = live_block(t)
    if live:
        y += 4
        s.append(divider("Live", y, t))
        for label, value in live:
            y += 21
            s.append(row(label, value, y, t, delay))
            delay += .1
    s.append(f'</g><text x="470" y="596" font-size="13" fill="{t["muted"]}">▸ More about me &amp; projects below in README ↓ <tspan fill="{t["cyan"]}">█<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/></tspan></text></svg>\n')
    return "".join(s)

def main():
    cfg = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    for theme in THEMES:
        (ROOT / f"{theme}.svg").write_text(banner(theme, cfg), encoding="utf-8")
    import projects_agent, readme_agent
    projects_agent.main()
    readme_agent.main()

if __name__ == "__main__":
    main()
