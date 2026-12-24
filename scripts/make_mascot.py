"""연멩이 픽셀 캐릭터로 파비콘과 페이지용 SVG를 만든다.
사용: python3 -I scripts/make_mascot.py  (저장소 루트에 favicon.*, apple-touch-icon.png, assets/mascot-*.svg 생성)"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
COL = {"O": "#2a2550", "E": "#2a2550", "W": "#f8f2ee", "P": "#6b63c9"}
TILE = "#1b1836"
# 14×9 몸통: O 외곽선, W 몸, E 눈
BODY = [
    "....OOOOOO....",
    "...OWWWWWWOO..",
    "..OWWWWWWWWWO.",
    ".OWWWWWWWWWWWO",
    ".OWWWEWWWEWWWO",
    "OWWWWEWWWEWWWO",
    "OWWWWWWWWWWWWO",
    ".OWWWWWWWWWWO.",
    "..OOOOOOOOOO..",
]


def grid(w, h):
    return [["."] * w for _ in range(h)]


def put(g, x, y, pat):
    for j, row in enumerate(pat):
        for i, c in enumerate(row):
            if c != ".":
                g[y + j][x + i] = c


def closed_eyes(g, top):
    # 눈(2칸 높이)을 지우고 아래 줄에 가로 2칸으로 감은 눈을 그린다.
    for y in (top + 4, top + 5):
        g[y] = ["W" if c == "E" else c for c in g[y]]
    put(g, 5, top + 5, ["EE"])
    put(g, 9, top + 5, ["EE"])


def sprite(kind):
    """표정별 격자. 위 5줄, 오른쪽 7칸은 소품 자리."""
    g = grid(21, 14)
    put(g, 0, 5, BODY)
    if kind == "blink":
        closed_eyes(g, 5)
    elif kind == "sleep":
        closed_eyes(g, 5)
        put(g, 13, 2, ["PPP", "..P", ".P.", "PPP"])
        put(g, 17, 0, ["PPPP", "...P", "..P.", ".P..", "PPPP"])
    elif kind == "heart":
        put(g, 14, 0, [".P.P.", "PPPPP", "PPPPP", ".PPP.", "..P.."])
    elif kind == "sparkle":
        put(g, 15, 0, [".P.", "PPP", ".P."])
    elif kind == "book":
        put(g, 3, 11, ["PPPPOPPPP", "PPPPOPPPP"])
    return g


def crop(g):
    ys = [y for y, r in enumerate(g) if any(c != "." for c in r)]
    xs = [x for r in g for x, c in enumerate(r) if c != "."]
    return [r[min(xs):max(xs) + 1] for r in g[min(ys):max(ys) + 1]]


def rects(g, dx=0, dy=0):
    out = []
    for y, row in enumerate(g):
        x = 0
        while x < len(row):
            c = row[x]
            if c == ".":
                x += 1
                continue
            n = 1
            while x + n < len(row) and row[x + n] == c:
                n += 1
            out.append(f'<rect x="{x + dx}" y="{y + dy}" width="{n}" height="1" fill="{COL[c]}"/>')
            x += n
    return "".join(out)


def svg(g, extra="", bg=""):
    h, w = len(g), len(g[0])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'shape-rendering="crispEdges">{bg}{rects(g)}{extra}</svg>\n')


def favicon_grid():
    g = grid(16, 16)
    put(g, 1, 4, BODY)
    return g


def png(g, scale, size, tile):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if tile:
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=round(size * 0.22), fill=TILE)
    w, h = len(g[0]) * scale, len(g) * scale
    ox, oy = (size - w) // 2, (size - h) // 2
    for y, row in enumerate(g):
        for x, c in enumerate(row):
            if c != ".":
                d.rectangle([ox + x * scale, oy + y * scale, ox + (x + 1) * scale - 1, oy + (y + 1) * scale - 1], fill=COL[c])
    return im


os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
for kind in ("base", "sparkle", "book", "sleep", "heart"):
    open(os.path.join(ROOT, "assets", f"mascot-{kind}.svg"), "w").write(svg(crop(sprite(kind))))

# 불러오는 중: 눈을 감은 칸을 겹쳐 두고 CSS로 잠깐씩 보여 깜빡이게 한다(움직임 줄이기 설정이면 멈춤).
base, blink = crop(sprite("base")), crop(sprite("blink"))
diff = [[c2 if c1 != c2 else "." for c1, c2 in zip(r1, r2)] for r1, r2 in zip(base, blink)]
anim = ("<style>.lid{opacity:0;animation:b 2.4s steps(1) infinite}@keyframes b{0%,90%{opacity:0}92%,97%{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.lid{animation:none}}</style>")
open(os.path.join(ROOT, "assets", "mascot-loading.svg"), "w").write(
    svg(base, extra=f'<g class="lid">{rects(diff)}</g>{anim}'))

fav = favicon_grid()
tile = f'<rect width="16" height="16" rx="3.5" fill="{TILE}"/>'
open(os.path.join(ROOT, "favicon.svg"), "w").write(svg(fav, bg=tile))
png(fav, 2, 32, True).save(os.path.join(ROOT, "favicon-32.png"))
png(crop(fav), 10, 180, True).save(os.path.join(ROOT, "apple-touch-icon.png"))
print("done")
