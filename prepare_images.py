import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

ARTIFACT_DIR = Path(r"C:\Users\ia.pineda\.gemini\antigravity\brain\0b97b9d9-4a8d-4ce5-b676-e851087506ae")
IMG_DIR = Path(r"c:\Projects\Repuestos\paint-explainer-sesgos\assets\images")
IMG_DIR.mkdir(parents=True, exist_ok=True)

MAPPING = {
    "00_intro.png": "00_intro_1796964533800.jpg",
    "01_confirmacion.png": "01_confirmacion_1796964545155.jpg",
    "02_dunning_kruger.png": "02_dunning_kruger_1796964561959.jpg",
    "03_costo_hundido.png": "03_costo_hundido_1796964577193.jpg",
    "04_efecto_halo.png": "04_efecto_halo_1796964535325.jpg",
    "05_anclaje.png": "05_anclaje_1796964545950.jpg",
    "06_aversion_perdida.png": "06_aversion_perdida_1796964556480.jpg",
    "07_superviviente.png": "07_superviviente_1796964565344.jpg",
    "08_baader_meinhof.png": "08_baader_meinhof_1796964533150.jpg",
    "09_espectador.png": "09_espectador_1796964553609.jpg",
    "10_retrospectiva.png": "10_retrospectiva_1796964567717.jpg",
    "12_efecto_ikea.png": "12_efecto_ikea_1796964536825.jpg",
    "13_efecto_arrastre.png": "13_efecto_arrastre_1796964548977.jpg",
    "14_punto_ciego.png": "14_punto_ciego_1796964564808.jpg",
}

for dst_name, src_name in MAPPING.items():
    src = ARTIFACT_DIR / src_name
    dst = IMG_DIR / dst_name
    im = Image.open(src).convert("RGB")
    im.save(dst, "PNG")
    print(f"Copied {src_name} -> {dst_name} ({im.size})")


def wobbly_line(draw, p1, p2, width=14, fill=(18, 18, 18), seed=1, wobble=4):
    rng = random.Random(seed)
    x1, y1 = p1
    x2, y2 = p2
    steps = max(4, int(math.hypot(x2 - x1, y2 - y1) / 35))
    pts = []
    for i in range(steps + 1):
        t = i / steps
        wx = rng.uniform(-wobble, wobble) if 0 < i < steps else 0
        wy = rng.uniform(-wobble, wobble) if 0 < i < steps else 0
        pts.append((x1 + (x2 - x1) * t + wx, y1 + (y2 - y1) * t + wy))
    draw.line(pts, fill=fill, width=width, joint="curve")


def draw_stick_person(draw, cx, cy, scale=1.0, shirt_color=None, mood="neutral", blush=False, phone=False, stain=False):
    s = scale
    lw = int(14 * s)
    head_r = int(68 * s)
    head_cy = int(cy - 175 * s)

    # Legs
    wobbly_line(draw, (cx, cy), (cx - 48 * s, cy + 140 * s), lw, seed=11)
    wobbly_line(draw, (cx, cy), (cx + 48 * s, cy + 140 * s), lw, seed=12)

    # Body / optional shirt
    if shirt_color:
        pts = [
            (cx - 46 * s, cy - 108 * s),
            (cx + 46 * s, cy - 108 * s),
            (cx + 56 * s, cy + 8 * s),
            (cx - 56 * s, cy + 8 * s),
        ]
        draw.polygon(pts, fill=shirt_color, outline=(18, 18, 18), width=lw)
        if stain:
            # Tiny brown coffee stain on shirt
            draw.ellipse([cx + 4 * s, cy - 58 * s, cx + 24 * s, cy - 36 * s], fill=(120, 72, 34))
            draw.ellipse([cx + 18 * s, cy - 44 * s, cx + 29 * s, cy - 31 * s], fill=(120, 72, 34))
    else:
        wobbly_line(draw, (cx, cy - 108 * s), (cx, cy), lw, seed=13)

    # Arms
    if phone:
        # Holding smartphone and looking down at it
        wobbly_line(draw, (cx - 32 * s, cy - 86 * s), (cx - 58 * s, cy - 26 * s), lw, seed=14)
        wobbly_line(draw, (cx + 32 * s, cy - 86 * s), (cx + 68 * s, cy - 42 * s), lw, seed=15)
        px, py = cx + 70 * s, cy - 70 * s
        draw.rounded_rectangle([px - 18 * s, py - 30 * s, px + 18 * s, py + 30 * s], radius=int(6 * s), fill=(60, 170, 255), outline=(18, 18, 18), width=int(8 * s))
    elif mood == "panic":
        wobbly_line(draw, (cx - 42 * s, cy - 88 * s), (cx - 108 * s, cy - 145 * s), lw, seed=14)
        wobbly_line(draw, (cx + 42 * s, cy - 88 * s), (cx + 108 * s, cy - 145 * s), lw, seed=15)
    elif mood == "highfive_left":
        wobbly_line(draw, (cx - 34 * s, cy - 88 * s), (cx - 88 * s, cy - 30 * s), lw, seed=14)
        wobbly_line(draw, (cx + 34 * s, cy - 88 * s), (cx + 148 * s, cy - 165 * s), lw, seed=15)
    else:
        wobbly_line(draw, (cx - 34 * s, cy - 88 * s), (cx - 82 * s, cy - 22 * s), lw, seed=14)
        wobbly_line(draw, (cx + 34 * s, cy - 88 * s), (cx + 82 * s, cy - 22 * s), lw, seed=15)

    # Head
    draw.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r], fill=(255, 255, 255), outline=(18, 18, 18), width=lw)

    if blush:
        draw.ellipse([cx - 52 * s, head_cy + 4 * s, cx - 22 * s, head_cy + 24 * s], fill=(255, 130, 150))
        draw.ellipse([cx + 22 * s, head_cy + 4 * s, cx + 52 * s, head_cy + 24 * s], fill=(255, 130, 150))

    # Eyes & mouth
    if mood == "panic":
        draw.ellipse([cx - 34 * s, head_cy - 28 * s, cx - 10 * s, head_cy - 4 * s], fill=(255, 255, 255), outline=(18, 18, 18), width=int(6 * s))
        draw.ellipse([cx + 10 * s, head_cy - 28 * s, cx + 34 * s, head_cy - 4 * s], fill=(255, 255, 255), outline=(18, 18, 18), width=int(6 * s))
        draw.ellipse([cx - 25 * s, head_cy - 19 * s, cx - 17 * s, head_cy - 11 * s], fill=(18, 18, 18))
        draw.ellipse([cx + 17 * s, head_cy - 19 * s, cx + 25 * s, head_cy - 11 * s], fill=(18, 18, 18))
        # Wavy scared mouth
        draw.arc([cx - 26 * s, head_cy + 14 * s, cx + 26 * s, head_cy + 44 * s], start=190, end=350, fill=(18, 18, 18), width=int(8 * s))
        # Sweat drops
        draw.ellipse([cx + 68 * s, head_cy - 48 * s, cx + 84 * s, head_cy - 20 * s], fill=(80, 190, 255), outline=(18, 18, 18), width=int(5 * s))
        draw.ellipse([cx - 86 * s, head_cy - 30 * s, cx - 72 * s, head_cy - 6 * s], fill=(80, 190, 255), outline=(18, 18, 18), width=int(5 * s))
    elif phone:
        # Looking slightly down/right at phone
        draw.ellipse([cx - 18 * s, head_cy - 10 * s, cx - 6 * s, head_cy + 2 * s], fill=(18, 18, 18))
        draw.ellipse([cx + 14 * s, head_cy - 10 * s, cx + 26 * s, head_cy + 2 * s], fill=(18, 18, 18))
        draw.line([(cx - 10 * s, head_cy + 22 * s), (cx + 18 * s, head_cy + 22 * s)], fill=(18, 18, 18), width=int(7 * s))
    else:
        # Happy smiling face
        draw.ellipse([cx - 28 * s, head_cy - 22 * s, cx - 14 * s, head_cy - 8 * s], fill=(18, 18, 18))
        draw.ellipse([cx + 14 * s, head_cy - 22 * s, cx + 28 * s, head_cy - 8 * s], fill=(18, 18, 18))
        draw.arc([cx - 32 * s, head_cy - 2 * s, cx + 32 * s, head_cy + 40 * s], start=15, end=165, fill=(18, 18, 18), width=int(9 * s))


def generate_11_spotlight():
    W, H = 2752, 1536
    im = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(im)

    # Giant dramatic yellow stage spotlight beam from top-center onto middle character
    beam_pts = [(1260, 110), (1492, 110), (1760, 1280), (992, 1280)]
    draw.polygon(beam_pts, fill=(255, 244, 150))
    # Brighter yellow oval floor pool
    draw.ellipse([992, 1190, 1760, 1340], fill=(255, 224, 72), outline=(18, 18, 18), width=10)
    # Stage lamp at top
    draw.polygon([(1290, 60), (1462, 60), (1498, 138), (1254, 138)], fill=(55, 55, 65), outline=(18, 18, 18), width=12)

    # Center panicked stick-figure with tiny coffee stain on light blue shirt
    draw_stick_person(draw, 1376, 1080, scale=1.45, shirt_color=(140, 210, 255), mood="panic", blush=True, stain=True)

    # Red dramatic arrow pointing to the tiny coffee stain
    wobbly_line(draw, (1120, 910), (1355, 995), width=14, fill=(230, 45, 60), seed=99)
    draw.polygon([(1368, 1000), (1325, 965), (1314, 1010)], fill=(230, 45, 60))

    # 4 distracted people on left and right staring at their phones with little cloud thought bubbles
    others = [
        (420, 1100, (235, 235, 240)),
        (760, 1120, (255, 215, 180)),
        (1980, 1110, (200, 245, 210)),
        (2320, 1090, (230, 205, 255)),
    ]
    for idx, (ox, oy, col) in enumerate(others):
        draw_stick_person(draw, ox, oy, scale=1.1, shirt_color=col, phone=True)
        # Small distracted thought bubble above them
        bx, by = ox + 30, oy - 360
        draw.ellipse([bx - 75, by - 45, bx + 75, by + 45], fill=(245, 245, 250), outline=(18, 18, 18), width=9)
        draw.ellipse([bx - 18, by + 55, bx + 6, by + 79], fill=(245, 245, 250), outline=(18, 18, 18), width=7)
        # Tiny scribble inside bubble (their own worries)
        if idx % 2 == 0:
            draw.ellipse([bx - 22, by - 22, bx + 22, by + 22], fill=(255, 190, 50), outline=(18, 18, 18), width=6)
        else:
            draw.rectangle([bx - 30, by - 16, bx + 30, by + 16], fill=(120, 200, 255), outline=(18, 18, 18), width=6)

    out = im.resize((1376, 768), Image.Resampling.LANCZOS)
    out.save(IMG_DIR / "11_spotlight.png", "PNG")
    print("Generated custom Paint Explainer illustration: 11_spotlight.png")


def generate_15_outro():
    W, H = 2752, 1536
    im = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(im)

    # Left: Happy stick figure giving high-five
    draw_stick_person(draw, 940, 1070, scale=1.65, shirt_color=(65, 165, 245), mood="highfive_left")

    # Right: Cute pink cartoon brain with sunglasses & stick arms giving high-five!
    bcx, bcy = 1790, 960
    pink = (255, 158, 194)
    dark_pink = (232, 118, 162)

    # Brain legs
    wobbly_line(draw, (bcx - 55, bcy + 145), (bcx - 95, bcy + 335), width=20, seed=31)
    wobbly_line(draw, (bcx + 55, bcy + 145), (bcx + 95, bcy + 335), width=20, seed=32)
    # Brain arms (left arm reaching up for high-five!)
    wobbly_line(draw, (bcx - 170, bcy + 20), (1215, 790), width=20, seed=33)
    wobbly_line(draw, (bcx + 175, bcy + 30), (bcx + 265, bcy + 125), width=20, seed=34)

    # Brain bumpy cloud silhouette
    lobes = [
        (bcx - 140, bcy - 60, 120),
        (bcx - 40, bcy - 130, 130),
        (bcx + 90, bcy - 115, 125),
        (bcx + 165, bcy - 20, 115),
        (bcx + 120, bcy + 85, 115),
        (bcx - 15, bcy + 100, 125),
        (bcx - 135, bcy + 65, 110),
    ]
    # Thick black outline pass first
    for lx, ly, lr in lobes:
        draw.ellipse([lx - lr - 16, ly - lr - 16, lx + lr + 16, ly + lr + 16], fill=(18, 18, 18))
    # Pink fill pass
    for lx, ly, lr in lobes:
        draw.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=pink)
    # Cute brain squiggle folds
    draw.arc([bcx - 150, bcy - 120, bcx - 20, bcy - 10], start=180, end=340, fill=dark_pink, width=14)
    draw.arc([bcx + 10, bcy - 130, bcx + 150, bcy - 10], start=200, end=360, fill=dark_pink, width=14)
    draw.arc([bcx - 110, bcy + 30, bcx + 20, bcy + 120], start=10, end=160, fill=dark_pink, width=14)

    # Cool sunglasses on the brain
    draw.rounded_rectangle([bcx - 125, bcy - 40, bcx - 15, bcy + 30], radius=18, fill=(24, 24, 30), outline=(18, 18, 18), width=10)
    draw.rounded_rectangle([bcx + 15, bcy - 40, bcx + 125, bcy + 30], radius=18, fill=(24, 24, 30), outline=(18, 18, 18), width=10)
    draw.line([(bcx - 15, bcy - 10), (bcx + 15, bcy - 10)], fill=(18, 18, 18), width=14)
    # White reflection slashes on sunglasses
    draw.line([(bcx - 100, bcy - 22), (bcx - 70, bcy + 8)], fill=(255, 255, 255), width=8)
    draw.line([(bcx + 40, bcy - 22), (bcx + 70, bcy + 8)], fill=(255, 255, 255), width=8)
    # Big happy grin on brain
    draw.arc([bcx - 65, bcy + 28, bcx + 65, bcy + 105], start=15, end=165, fill=(18, 18, 18), width=14)

    # High-five yellow starburst spark between hands!
    sx, sy = 1205, 785
    star_pts = []
    for i in range(16):
        ang = i * math.pi / 8.0
        rad = 115 if i % 2 == 0 else 48
        star_pts.append((sx + math.cos(ang) * rad, sy + math.sin(ang) * rad))
    draw.polygon(star_pts, fill=(255, 224, 66), outline=(18, 18, 18), width=12)

    # Glowing yellow lightbulb floating above center
    lx, ly = 1365, 390
    # Light rays
    for ang_deg in range(-160, 20, 36):
        a = math.radians(ang_deg)
        p1 = (lx + math.cos(a) * 145, ly + math.sin(a) * 145)
        p2 = (lx + math.cos(a) * 205, ly + math.sin(a) * 205)
        wobbly_line(draw, p1, p2, width=14, fill=(255, 195, 20), seed=ang_deg + 200)
    draw.ellipse([lx - 105, ly - 105, lx + 105, ly + 105], fill=(255, 234, 88), outline=(18, 18, 18), width=14)
    draw.rounded_rectangle([lx - 52, ly + 88, lx + 52, ly + 165], radius=14, fill=(195, 200, 210), outline=(18, 18, 18), width=12)
    draw.line([(lx - 45, ly + 120), (lx + 45, ly + 120)], fill=(18, 18, 18), width=10)
    draw.line([(lx - 40, ly + 145), (lx + 40, ly + 145)], fill=(18, 18, 18), width=10)

    out = im.resize((1376, 768), Image.Resampling.LANCZOS)
    out.save(IMG_DIR / "15_outro.png", "PNG")
    print("Generated custom Paint Explainer illustration: 15_outro.png")


generate_11_spotlight()
generate_15_outro()
print("All 16 illustrations ready!")
