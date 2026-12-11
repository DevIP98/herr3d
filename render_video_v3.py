import json
import math
import subprocess
import time
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path(r"c:\Projects\Repuestos\paint-explainer-sesgos")
IMG_DIR = BASE_DIR / "assets" / "images"
OUTPUT_DIR = BASE_DIR / "output"
TIMELINE_PATH = OUTPUT_DIR / "timeline.json"
MASTER_AUDIO_V2 = OUTPUT_DIR / "master_audio_v2.wav"
FINAL_VIDEO_V3 = OUTPUT_DIR / "Todos_Los_Sesgos_Cognitivos_v3_Estudio_16x9.mp4"

W, H = 1920, 1080
FPS = 30

FONT_DIR = Path(r"C:\Windows\Fonts")


def load_font(candidates, size):
    for name in candidates:
        p = FONT_DIR / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


# Expressive, modern studio typography (avoiding sterile default look)
FONT_MEGA = load_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], 114)
FONT_HUGE = load_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], 80)
FONT_TITLE = load_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], 54)
FONT_CHAPTER = load_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], 34)
FONT_CALLOUT = load_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], 46)
FONT_CARD = load_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], 38)
FONT_MED = load_font(["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"], 31)
FONT_SUB = load_font(["segoeuib.ttf", "arialbd.ttf"], 37)

SCENE_BEATS = {
    "00_intro": {
        "keyword": "¡ATAJOS MENTALES!",
        "diagram": "meter",
        "d_title": "ENERGÍA QUE USA TU CEREBRO",
        "d_left": "Pensar lento y racional",
        "d_right": "Usar atajos automáticos",
        "d_vals": (15, 92),
    },
    "01_confirmacion": {
        "keyword": "¡SOLO TU OPINIÓN!",
        "diagram": "checklist",
        "d_title": "EL FILTRO DE TU CEREBRO",
        "items": [
            ("Pruebas a tu favor", True),
            ("Datos que te contradicen", False),
            ("Opiniones que te dan la razón", True),
            ("Hechos incómodos", False),
        ],
    },
    "02_dunning_kruger": {
        "keyword": "¡EXPERTO EN 5 MIN!",
        "diagram": "bars",
        "d_title": "CONFIANZA VS CONOCIMIENTO REAL",
        "bars": [
            ("Vio 1 video", 95, "#E63946"),
            ("Leyó 1 libro", 55, "#F77F00"),
            ("Estudió 3 años", 35, "#4CC9F0"),
            ("Experto 10 años", 74, "#2EC4B6"),
        ],
    },
    "03_costo_hundido": {
        "keyword": "¡YA INVERTÍ MUCHO!",
        "diagram": "vs",
        "d_title": "LO QUE PIENSAS VS LA REALIDAD",
        "left_head": "TU CEREBRO",
        "left_body": "Si renuncio ahora, perdí todo mi esfuerzo.",
        "right_head": "REALIDAD",
        "right_body": "El pasado ya se fue. Seguir solo te cuesta MÁS.",
    },
    "04_efecto_halo": {
        "keyword": "¡SE VE BIEN = ES GENIO!",
        "diagram": "checklist",
        "d_title": "UNA CUALIDAD → ASUMES TODO",
        "items": [
            ("Buena apariencia o carisma", True),
            ("Seguro es súper inteligente", True),
            ("Seguro es 100% honesto", True),
            ("¿Lo comprobaste? Nunca", False),
        ],
    },
    "05_anclaje": {
        "keyword": "¡GANGA FICTICIA!",
        "diagram": "price_anchor",
        "d_title": "EL TRUCO DEL PRIMER PRECIO",
        "old_price": "$200",
        "new_price": "$99",
    },
    "06_aversion_perdida": {
        "keyword": "¡DUELE EL DOBLE!",
        "diagram": "bars",
        "d_title": "IMPACTO EMOCIONAL EN TU MENTE",
        "bars": [
            ("Ganar $20", 45, "#2EC4B6"),
            ("Perder $20", 96, "#E63946"),
        ],
    },
    "07_superviviente": {
        "keyword": "¡FALTA LA OTRA MITAD!",
        "diagram": "bars",
        "d_title": "LO QUE VES EN INTERNET VS REALIDAD",
        "bars": [
            ("Millonarios famosos", 8, "#FFB703"),
            ("Los que quebraron (invisibles)", 96, "#4CC9F0"),
        ],
    },
    "08_baader_meinhof": {
        "keyword": "¡ESTÁ EN TODOS LADOS!",
        "diagram": "vs",
        "d_title": "¿EL UNIVERSO CAMBIÓ?",
        "left_head": "LO QUE SIENTES",
        "left_body": "¡De la nada todos compraron un auto rojo!",
        "right_head": "LA VERDAD",
        "right_body": "Siempre estuvieron ahí. Solo activaste el filtro.",
    },
    "09_espectador": {
        "keyword": "¡NADIE SE MUEVE!",
        "diagram": "bars",
        "d_title": "PROBABILIDAD DE QUE TE AYUDEN",
        "bars": [
            ("1 persona sola", 88, "#2EC4B6"),
            ("3 personas", 52, "#F77F00"),
            ("15+ personas", 18, "#E63946"),
        ],
    },
    "10_retrospectiva": {
        "keyword": "¡YO TE LO DIJE!",
        "diagram": "vs",
        "d_title": "ANTES VS DESPUÉS DEL RESULTADO",
        "left_head": "ANTES",
        "left_body": "Mmm... ni idea qué va a pasar.",
        "right_head": "DESPUÉS",
        "right_body": "¡Era OBVIO! Yo ya lo sabía desde el inicio.",
    },
    "11_spotlight": {
        "keyword": "¡NADIE TE MIRA!",
        "diagram": "meter",
        "d_title": "¿CUÁNTO NOTAN TU ERROR?",
        "d_left": "Lo que tú crees",
        "d_right": "Lo que realmente notan",
        "d_vals": (98, 9),
    },
    "12_efecto_ikea": {
        "keyword": "¡OBRA MAESTRA!",
        "diagram": "bars",
        "d_title": "VALOR DEL MISMO MUEBLE CHUECO",
        "bars": [
            ("Precio real de mercado", 32, "#4CC9F0"),
            ("Valor porque TÚ lo armaste", 95, "#FFB703"),
        ],
    },
    "13_efecto_arrastre": {
        "keyword": "¡MODO REBAÑO!",
        "diagram": "checklist",
        "d_title": "LÓGICA DEL CEREBRO EN GRUPO",
        "items": [
            ("Hay 40 personas haciendo fila", True),
            ("Seguro es increíble", True),
            ("¿Revisé si el de al lado es mejor?", False),
            ("Me formo sin preguntar", True),
        ],
    },
    "14_punto_ciego": {
        "keyword": "¡JEFE FINAL!",
        "diagram": "meter",
        "d_title": "¿QUIÉN TIENE SESGOS SEGÚN TÚ?",
        "d_left": "Los demás",
        "d_right": "Tú mismo",
        "d_vals": (96, 5),
    },
    "15_outro": {
        "keyword": "¡PAUSA 2 SEGUNDOS!",
        "diagram": "checklist",
        "d_title": "TU NUEVO SUPERPODER MENTAL",
        "items": [
            ("Duda 2 segundos antes de decidir", True),
            ("Busca al menos 1 dato en contra", True),
            ("Comenta cuál sesgo te atrapó hoy", True),
            ("¡Suscríbete para más!", True),
        ],
    },
}


def hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if draw.textbbox((0, 0), test, font=font)[2] <= max_width or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def make_textured_canvases(n_variants: int = 1):
    """Generate clean, subtle, natural warm paper & matte dark-slate studio backdrops."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2.0) / (W / 2.0)
    ny = (yy - H / 2.0) / (H / 2.0)
    dist2 = nx * nx + ny * ny

    # Gentle studio vignette (soft warm center, subtly shaded corners)
    vig_warm = np.clip(1.0 - 0.08 * dist2, 0.88, 1.0)
    vig_dark = np.clip(1.0 - 0.16 * dist2, 0.78, 1.0)

    # Very subtle paper fiber weave
    fibers = (
        np.sin(xx * 0.045 + yy * 0.02) * 0.55
        + np.cos(xx * 0.018 - yy * 0.055) * 0.45
    ).astype(np.float32)

    warm_variants = []
    dark_variants = []

    for seed in range(n_variants):
        rng = np.random.default_rng(100 + seed)
        # Subtle, natural paper grain (clean & smooth, zero sandy noise)
        fine = rng.normal(0.0, 1.35, (H, W)).astype(np.float32)
        coarse_small = rng.normal(0.0, 1.1, (H // 4, W // 4)).astype(np.float32)
        coarse = np.repeat(np.repeat(coarse_small, 4, axis=0), 4, axis=1)
        grain = fine + coarse + fibers

        # 1) Soft warm studio paper (#ECE5D6 center -> #DED5C3 edges)
        base_warm = np.zeros((H, W, 3), dtype=np.float32)
        base_warm[:, :, 0] = 238.0 * vig_warm + grain
        base_warm[:, :, 1] = 231.0 * vig_warm + grain * 0.95
        base_warm[:, :, 2] = 216.0 * vig_warm + grain * 0.88
        warm_variants.append(Image.fromarray(np.clip(base_warm, 0, 255).astype(np.uint8), mode="RGB"))

        # 2) Clean matte charcoal-slate backdrop (#222632 center -> #191C26 edges)
        base_dark = np.zeros((H, W, 3), dtype=np.float32)
        base_dark[:, :, 0] = 35.0 * vig_dark + grain * 0.30
        base_dark[:, :, 1] = 39.0 * vig_dark + grain * 0.30
        base_dark[:, :, 2] = 51.0 * vig_dark + grain * 0.35
        dark_variants.append(Image.fromarray(np.clip(base_dark, 0, 255).astype(np.uint8), mode="RGB"))

    return warm_variants, dark_variants


def prepare_transparent_art(path: Path) -> Image.Image:
    """
    Keep the ENTIRE illustration 100% intact (never crop characters!).
    Flood-fill ONLY the outer white background to transparent alpha so the ink & colors
    sit seamlessly on warm textured paper while interior white heads/shirts stay crisp ivory!
    """
    im = Image.open(path).convert("RGB")
    arr = np.array(im)
    h, w, _ = arr.shape

    # Detect near-white background pixels
    is_white = (arr[:, :, 0] > 232) & (arr[:, :, 1] > 232) & (arr[:, :, 2] > 232)

    # Flood-fill from all 4 borders so enclosed white areas (heads, shirts, eyes) are preserved!
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_white[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_white[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_white[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_white[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_white[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # Build RGBA with warm-toned interior whites (so white faces aren't harsh #FFFFFF on warm paper)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    # Soft warm-ivory tint on the artwork so it blends naturally with studio paper
    tinted = arr.astype(np.float32)
    tinted[:, :, 0] *= 0.98
    tinted[:, :, 1] *= 0.965
    tinted[:, :, 2] *= 0.93
    rgba[:, :, :3] = np.clip(tinted, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.where(visited, 0, 255).astype(np.uint8)

    # Auto-trim empty transparent border around the intact artwork
    ys, xs = np.where(~visited)
    if len(xs) > 100 and len(ys) > 100:
        pad = 20
        rgba = rgba[max(0, ys.min() - pad):min(h, ys.max() + pad),
                    max(0, xs.min() - pad):min(w, xs.max() + pad)]

    out = Image.fromarray(rgba, mode="RGBA")
    # Soft 1px alpha feather to remove any white fringe around black marker lines
    alpha = out.split()[3].filter(ImageFilter.GaussianBlur(radius=0.6))
    out.putalpha(alpha)
    return out


def fit_rgba(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    sc = min(max_w / im.width, max_h / im.height)
    return im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.Resampling.LANCZOS)


def make_polaroid_card(art_rgba: Image.Image, accent_rgb, tilt_deg: float = -2.2) -> Image.Image:
    """Wrap the FULL INTACT artwork inside a warm tactile studio card with masking tape!"""
    inner = fit_rgba(art_rgba, 860, 560)
    cw, ch = inner.width + 64, inner.height + 84
    card = Image.new("RGBA", (cw + 40, ch + 60), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)

    # Soft studio drop shadow
    draw.rounded_rectangle([28, 42, 28 + cw, 42 + ch], radius=16, fill=(20, 18, 16, 85))
    # Warm off-white photo-paper card
    draw.rounded_rectangle([18, 30, 18 + cw, 30 + ch], radius=16, fill=(244, 239, 228, 255), outline=(45, 42, 38, 255), width=5)
    # Subtle accent bottom stripe
    draw.rectangle([23, 30 + ch - 18, 18 + cw - 5, 30 + ch - 5], fill=accent_rgb + (230,))
    # Paste FULL INTACT artwork centered inside card
    card.paste(inner, (18 + (cw - inner.width) // 2, 30 + 28), inner)
    # Semi-transparent craft masking tape at top center!
    tx = 18 + cw // 2
    draw.rectangle([tx - 85, 8, tx + 85, 48], fill=(228, 210, 162, 215), outline=(170, 152, 110, 180), width=2)

    return card.rotate(tilt_deg, resample=Image.Resampling.BICUBIC, expand=True)


def draw_studio_card(draw, xy, fill_rgb, border_rgb=(36, 34, 32), radius=18, shadow_rgb=(28, 25, 22), shadow=9, border=4):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle([x0 + shadow, y0 + shadow, x1 + shadow, y1 + shadow], radius=radius, fill=shadow_rgb)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill_rgb, outline=border_rgb, width=border)


def make_subtitle_pill(text: str) -> Image.Image:
    dummy = Image.new("RGBA", (10, 10))
    dd = ImageDraw.Draw(dummy)
    lines = wrap_text(dd, text, FONT_SUB, 1520)
    line_h = 46
    text_w = max(dd.textbbox((0, 0), ln, font=FONT_SUB)[2] for ln in lines)
    box_w = text_w + 56
    box_h = len(lines) * line_h + 22

    pill = Image.new("RGBA", (box_w + 8, box_h + 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(pill)
    draw.rounded_rectangle([4, 4, box_w + 4, box_h + 4], radius=16, fill=(18, 19, 24, 228), outline=(255, 255, 255, 40), width=2)
    y = 12
    for ln in lines:
        lw = draw.textbbox((0, 0), ln, font=FONT_SUB)[2]
        draw.text(((box_w - lw) // 2 + 4, y), ln, font=FONT_SUB, fill=(246, 243, 236, 255))
        y += line_h
    return pill


def draw_top_hud(frame: Image.Image, chapter: str, title: str, accent_rgb, global_prog: float, dark_mode: bool = False):
    draw = ImageDraw.Draw(frame)
    # Sleek top progress track
    track_col = (52, 56, 68) if dark_mode else (200, 190, 172)
    draw.rectangle([0, 0, W, 8], fill=track_col)
    pw = int(W * min(1.0, max(0.0, global_prog)))
    if pw > 0:
        draw.rectangle([0, 0, pw, 8], fill=accent_rgb)

    cb = draw.textbbox((0, 0), chapter, font=FONT_CHAPTER)
    cw = (cb[2] - cb[0]) + 34
    shadow_col = (10, 11, 16) if dark_mode else (60, 54, 46)
    draw_studio_card(draw, (48, 26, 48 + cw, 78), accent_rgb, border_rgb=(25, 25, 28), radius=12, shadow_rgb=shadow_col, shadow=4, border=3)
    draw.text((65, 32), chapter, font=FONT_CHAPTER, fill=(252, 250, 245))

    t_col = (244, 240, 232) if dark_mode else (32, 30, 28)
    draw.text((48 + cw + 24, 28), title, font=FONT_TITLE, fill=t_col)


def draw_diagram_dark(frame: Image.Image, spec: dict, accent_rgb, p: float):
    """Beat 4: High-craft dark-slate studio motion graphics (zero notebook look!)."""
    draw = ImageDraw.Draw(frame)

    # Centered studio title pill
    dt = spec["d_title"]
    tb = draw.textbbox((0, 0), dt, font=FONT_CALLOUT)
    tw = tb[2] - tb[0]
    bx = (W - tw) // 2 - 38
    draw_studio_card(draw, (bx, 126, bx + tw + 76, 206), (36, 40, 52), border_rgb=accent_rgb, radius=16, shadow_rgb=(12, 13, 18), shadow=8, border=4)
    draw.text(((W - tw) // 2, 138), dt, font=FONT_CALLOUT, fill=(246, 242, 234))

    kind = spec["diagram"]

    if kind == "bars":
        bars = spec["bars"]
        n = len(bars)
        x0_all, x1_all = 240, W - 240
        base_y = 825
        max_h = 450
        # Subtle horizontal grid guides
        for g in (0.25, 0.5, 0.75, 1.0):
            gy = int(base_y - max_h * g)
            draw.line([(x0_all, gy), (x1_all, gy)], fill=(52, 56, 70), width=2)
        draw.line([(x0_all - 20, base_y), (x1_all + 20, base_y)], fill=(215, 210, 200), width=5)

        slot_w = (x1_all - x0_all) // n
        bar_w = min(210, int(slot_w * 0.54))
        for i, (label, val, col_hex) in enumerate(bars):
            delay = i * 0.14
            bp = ease_out_back(max(0.0, min(1.0, (p - delay) / 0.35)))
            h = int(max_h * (val / 100.0) * max(0.0, bp))
            cx = x0_all + i * slot_w + slot_w // 2
            bx0, bx1 = cx - bar_w // 2, cx + bar_w // 2
            col = hex_to_rgb(col_hex)
            if h > 8:
                draw_studio_card(draw, (bx0, base_y - h, bx1, base_y), col, border_rgb=(245, 240, 230), radius=14, shadow_rgb=(10, 12, 16), shadow=8, border=3)
                ptxt = f"{int(val * min(1.0, max(0.0, bp)))}%"
                pb = draw.textbbox((0, 0), ptxt, font=FONT_CALLOUT)
                draw.text((cx - (pb[2] - pb[0]) // 2, base_y - h - 62), ptxt, font=FONT_CALLOUT, fill=(246, 242, 234))
            lines = wrap_text(draw, label, FONT_MED, slot_w - 20)
            ly = base_y + 18
            for ln in lines:
                lb = draw.textbbox((0, 0), ln, font=FONT_MED)
                draw.text((cx - (lb[2] - lb[0]) // 2, ly), ln, font=FONT_MED, fill=(225, 220, 212))
                ly += 38

    elif kind == "checklist":
        items = spec["items"]
        start_y = 260
        row_h = 142
        for i, (txt, is_yes) in enumerate(items):
            delay = i * 0.16
            if p < delay:
                continue
            rp = ease_out_back(min(1.0, (p - delay) / 0.25))
            slide_x = int(110 * (1.0 - ease_out_cubic(min(1.0, (p - delay) / 0.22))))
            y0 = start_y + i * row_h
            col = (46, 196, 140) if is_yes else (235, 72, 82)
            bg = (34, 48, 46) if is_yes else (52, 34, 38)
            draw_studio_card(draw, (280 + slide_x, y0, W - 280 + slide_x, y0 + 108), bg, border_rgb=col, radius=16, shadow_rgb=(12, 13, 18), shadow=7, border=3)
            icx, icy = 355 + slide_x, y0 + 54
            r = int(32 * min(1.12, rp))
            draw.ellipse([icx - r, icy - r, icx + r, icy + r], fill=col)
            if is_yes:
                draw.line([(icx - 13, icy + 2), (icx - 3, icy + 13), (icx + 15, icy - 12)], fill=(18, 22, 24), width=7)
            else:
                draw.line([(icx - 12, icy - 12), (icx + 12, icy + 12)], fill=(255, 255, 255), width=7)
                draw.line([(icx + 12, icy - 12), (icx - 12, icy + 12)], fill=(255, 255, 255), width=7)
            draw.text((422 + slide_x, y0 + 30), txt, font=FONT_CARD, fill=(244, 240, 232))

    elif kind == "vs":
        lp = ease_out_cubic(min(1.0, p / 0.30))
        rp = ease_out_cubic(max(0.0, min(1.0, (p - 0.28) / 0.30)))
        lx = int(-220 * (1.0 - lp))
        rx = int(220 * (1.0 - rp))

        draw_studio_card(draw, (140 + lx, 275, 880 + lx, 815), (48, 34, 38), border_rgb=(235, 72, 82), radius=22, shadow_rgb=(10, 11, 16), shadow=10, border=4)
        draw_studio_card(draw, (180 + lx, 305, 840 + lx, 398), (225, 58, 68), border_rgb=(245, 240, 230), radius=14, shadow_rgb=(20, 14, 16), shadow=5, border=3)
        hb = draw.textbbox((0, 0), spec["left_head"], font=FONT_CALLOUT)
        draw.text((510 + lx - (hb[2] - hb[0]) // 2, 322), spec["left_head"], font=FONT_CALLOUT, fill=(255, 252, 248))
        yy = 470
        for ln in wrap_text(draw, spec["left_body"], FONT_CARD, 600):
            lb = draw.textbbox((0, 0), ln, font=FONT_CARD)
            draw.text((510 + lx - (lb[2] - lb[0]) // 2, yy), ln, font=FONT_CARD, fill=(242, 236, 230))
            yy += 56

        if p > 0.15:
            vs_s = ease_out_back(min(1.0, (p - 0.15) / 0.25))
            vr = int(66 * vs_s)
            draw.ellipse([W // 2 - vr, 540 - vr, W // 2 + vr, 540 + vr], fill=(245, 198, 66), outline=(20, 22, 28), width=6)
            vb = draw.textbbox((0, 0), "VS", font=FONT_CALLOUT)
            draw.text((W // 2 - (vb[2] - vb[0]) // 2, 512), "VS", font=FONT_CALLOUT, fill=(22, 22, 26))

        if p > 0.25:
            draw_studio_card(draw, (1040 + rx, 275, 1780 + rx, 815), (30, 48, 44), border_rgb=(46, 196, 140), radius=22, shadow_rgb=(10, 11, 16), shadow=10, border=4)
            draw_studio_card(draw, (1080 + rx, 305, 1740 + rx, 398), (38, 172, 120), border_rgb=(245, 240, 230), radius=14, shadow_rgb=(14, 24, 20), shadow=5, border=3)
            hb = draw.textbbox((0, 0), spec["right_head"], font=FONT_CALLOUT)
            draw.text((1410 + rx - (hb[2] - hb[0]) // 2, 322), spec["right_head"], font=FONT_CALLOUT, fill=(255, 252, 248))
            yy = 470
            for ln in wrap_text(draw, spec["right_body"], FONT_CARD, 600):
                lb = draw.textbbox((0, 0), ln, font=FONT_CARD)
                draw.text((1410 + rx - (lb[2] - lb[0]) // 2, yy), ln, font=FONT_CARD, fill=(242, 236, 230))
                yy += 56

    elif kind == "meter":
        v1, v2 = spec["d_vals"]
        rows = [
            (spec["d_left"], v1, (235, 72, 82), 345, 0.0),
            (spec["d_right"], v2, (46, 196, 140), 595, 0.26),
        ]
        for label, val, col, y0, delay in rows:
            mp = ease_out_cubic(max(0.0, min(1.0, (p - delay) / 0.45)))
            draw.text((250, y0 - 62), label, font=FONT_CALLOUT, fill=(242, 238, 230))
            draw_studio_card(draw, (250, y0, W - 250, y0 + 100), (44, 48, 62), border_rgb=(80, 86, 104), radius=18, shadow_rgb=(12, 13, 18), shadow=7, border=3)
            fill_w = int((W - 500 - 16) * (val / 100.0) * mp)
            if fill_w > 18:
                draw.rounded_rectangle([258, y0 + 8, 258 + fill_w, y0 + 92], radius=12, fill=col)
            draw.text((W - 215, y0 + 20), f"{int(val * mp)}%", font=FONT_CALLOUT, fill=col)

    elif kind == "price_anchor":
        draw_studio_card(draw, (260, 290, 860, 760), (48, 38, 42), border_rgb=(120, 110, 115), radius=24, shadow_rgb=(10, 11, 16), shadow=10, border=4)
        ob = draw.textbbox((0, 0), spec["old_price"], font=FONT_MEGA)
        draw.text((560 - (ob[2] - ob[0]) // 2, 435), spec["old_price"], font=FONT_MEGA, fill=(165, 160, 165))
        if p > 0.22:
            sp = min(1.0, (p - 0.22) / 0.22)
            draw.line([(340, 645), (340 + int(440 * sp), 645 - int(245 * sp))], fill=(240, 55, 68), width=18)
        if p > 0.40:
            np_s = ease_out_back(min(1.0, (p - 0.40) / 0.28))
            cx, cy = 1350, 525
            bw, bh = int(305 * np_s), int(235 * np_s)
            draw_studio_card(draw, (cx - bw, cy - bh, cx + bw, cy + bh), (30, 56, 48), border_rgb=(46, 196, 140), radius=24, shadow_rgb=(10, 11, 16), shadow=10, border=5)
            nb = draw.textbbox((0, 0), spec["new_price"], font=FONT_MEGA)
            draw.text((cx - (nb[2] - nb[0]) // 2, cy - 88), spec["new_price"], font=FONT_MEGA, fill=(76, 232, 158))
            note_b = draw.textbbox((0, 0), "¡OFERTA!", font=FONT_CALLOUT)
            draw.text((cx - (note_b[2] - note_b[0]) // 2, cy + 84), "¡OFERTA!", font=FONT_CALLOUT, fill=(255, 205, 65))


def draw_mini_react_stick(draw, cx, cy, accent_rgb, frame_idx):
    bob = int(math.sin(frame_idx * 0.25) * 6)
    cy += bob
    draw.ellipse([cx - 54, cy - 162, cx + 54, cy - 54], fill=(246, 242, 234), outline=(28, 26, 24), width=8)
    draw.ellipse([cx - 22, cy - 124, cx - 9, cy - 111], fill=(28, 26, 24))
    draw.ellipse([cx + 9, cy - 124, cx + 22, cy - 111], fill=(28, 26, 24))
    draw.arc([cx - 23, cy - 100, cx + 23, cy - 72], start=15, end=165, fill=(28, 26, 24), width=7)
    draw.polygon([(cx - 36, cy - 52), (cx + 36, cy - 52), (cx + 46, cy + 46), (cx - 46, cy + 46)], fill=accent_rgb, outline=(28, 26, 24), width=8)
    draw.line([(cx + 36, cy - 26), (cx + 112, cy - 58)], fill=(28, 26, 24), width=9)
    draw.line([(cx - 36, cy - 26), (cx - 76, cy + 28)], fill=(28, 26, 24), width=9)
    draw.line([(cx - 18, cy + 46), (cx - 40, cy + 142)], fill=(28, 26, 24), width=9)
    draw.line([(cx + 18, cy + 46), (cx + 40, cy + 142)], fill=(28, 26, 24), width=9)


def render_v3():
    timeline = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    total_dur = float(timeline["total_duration"])
    scenes = timeline["scenes"]
    total_frames = int(round(total_dur * FPS))

    print("Generating subtle natural warm-paper & dark-slate studio canvases...")
    warm_bgs, dark_bgs = make_textured_canvases(n_variants=1)

    print(f"Rendering STUDIO v3 (textured, eye-friendly, ZERO cropped characters!) | {total_dur:.2f}s | {total_frames} frames")

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(MASTER_AUDIO_V2),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(FINAL_VIDEO_V3),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    t0_wall = time.time()
    frames_written = 0

    for sc_idx, sc in enumerate(scenes):
        sid = sc["id"]
        s_start = float(sc["start"])
        s_dur = float(sc["duration"])
        n_offset = float(sc["narration_offset"])
        accent = hex_to_rgb(sc["accent_color"])
        spec = SCENE_BEATS[sid]

        next_start = float(scenes[sc_idx + 1]["start"]) if sc_idx + 1 < len(scenes) else total_dur
        start_f = int(round(s_start * FPS))
        end_f = int(round(next_start * FPS))
        n_frames = max(1, end_f - start_f)

        # Prepare FULL INTACT transparent artwork (outer white removed, interior preserved!)
        art_rgba = prepare_transparent_art(IMG_DIR / sc["image_file"])
        wide_art = fit_rgba(art_rgba, 1400, 720)
        polaroid_left = make_polaroid_card(art_rgba, accent, tilt_deg=-2.0)
        polaroid_right = make_polaroid_card(art_rgba, accent, tilt_deg=2.0)

        cue_pills = [{
            "start": n_offset + float(c["start"]),
            "end": n_offset + float(c["end"]) + 0.32,
            "img": make_subtitle_pill(c["text"]),
        } for c in sc["cues"]]

        b2 = s_dur * 0.13   # Beat 2: Full intact art ink-blended on warm textured paper (sketch wipe)
        b3 = s_dur * 0.32   # Beat 3: Intact Polaroid card (left) + Kinetic Keyword Stamp (right)
        b4 = s_dur * 0.50   # Beat 4: Dark-Slate Studio Animated Infographic / Chart / VS
        b5 = s_dur * 0.72   # Beat 5: Highlighted Takeaway (left) + Intact Polaroid card (right)
        b6 = s_dur * 0.85   # Beat 6: Dark-Slate "EN LA VIDA REAL" Studio Card

        for f in range(n_frames):
            lt = f / FPS
            gt = (start_f + f) / FPS
            gprog = gt / total_dur

            tex_idx = 0
            bob_y = int(round(math.sin((f // 4) * 0.65) * 3.5))
            bob_x = int(round(math.cos((f // 4) * 0.45) * 2.5))

            if lt < b2:
                # ===== BEAT 1: DARK-SLATE CINEMATIC TITLE SLAM =====
                frame = dark_bgs[tex_idx].copy()
                draw = ImageDraw.Draw(frame)
                p = lt / max(0.01, b2)
                sc_pop = ease_out_back(min(1.0, p / 0.38))

                # Subtle diagonal accent bars
                draw.polygon([(0, 0), (280, 0), (0, 210)], fill=accent)
                draw.polygon([(W, H), (W - 280, H), (W, H - 210)], fill=accent)

                # Chapter badge
                ch_txt = sc["chapter"]
                cb = draw.textbbox((0, 0), ch_txt, font=FONT_HUGE)
                cw = int((cb[2] - cb[0] + 96) * min(1.06, sc_pop))
                ch = int(118 * min(1.06, sc_pop))
                draw_studio_card(draw, (W // 2 - cw // 2, 260 - ch // 2, W // 2 + cw // 2, 260 + ch // 2), accent, border_rgb=(245, 240, 232), radius=24, shadow_rgb=(10, 11, 16), shadow=10, border=4)
                draw.text((W // 2 - (cb[2] - cb[0]) // 2, 214), ch_txt, font=FONT_HUGE, fill=(252, 250, 246))

                # Giant warm-ivory title
                lines = wrap_text(draw, sc["title"].upper(), FONT_MEGA, 1560)
                ty = 395 + int(42 * (1.0 - ease_out_cubic(min(1.0, p / 0.34))))
                for ln in lines:
                    lb = draw.textbbox((0, 0), ln, font=FONT_MEGA)
                    lw = lb[2] - lb[0]
                    draw.text(((W - lw) // 2 + 5, ty + 6), ln, font=FONT_MEGA, fill=(10, 12, 16))
                    draw.text(((W - lw) // 2, ty), ln, font=FONT_MEGA, fill=(246, 241, 232))
                    ty += 124

                # Sweeping accent brush underline
                u_p = ease_out_cubic(max(0.0, min(1.0, (p - 0.18) / 0.34)))
                if u_p > 0:
                    ux0 = W // 2 - 420
                    draw.rounded_rectangle([ux0, ty + 16, ux0 + int(840 * u_p), ty + 30], radius=7, fill=accent)

            elif lt < b3:
                # ===== BEAT 2: FULL INTACT ARTWORK ON WARM TEXTURED CRAFT PAPER =====
                frame = warm_bgs[tex_idx].copy()
                p = (lt - b2) / max(0.01, b3 - b2)
                zoom = 1.0 + 0.055 * p
                aw = max(1, int(wide_art.width * zoom))
                ah = max(1, int(wide_art.height * zoom))
                art_z = wide_art.resize((aw, ah), Image.Resampling.BILINEAR)

                wipe_p = ease_out_cubic(min(1.0, (lt - b2) / 0.55))
                vis_w = max(1, int(aw * wipe_p))
                ax = (W - aw) // 2 + bob_x
                ay = 525 - ah // 2 + bob_y
                cropped = art_z.crop((0, 0, vis_w, ah))
                frame.paste(cropped, (ax, ay), cropped)

                if wipe_p < 0.98:
                    draw = ImageDraw.Draw(frame)
                    mx = ax + vis_w
                    my = ay + ah // 2 + int(math.sin(lt * 34) * 85)
                    draw.polygon([(mx, my), (mx + 22, my - 58), (mx + 46, my - 46), (mx + 14, my + 8)], fill=accent, outline=(28, 26, 24), width=4)
                    draw.ellipse([mx - 7, my - 7, mx + 7, my + 7], fill=(28, 26, 24))

                draw_top_hud(frame, sc["chapter"], sc["title"], accent, gprog, dark_mode=False)

            elif lt < b4:
                # ===== BEAT 3: INTACT POLAROID CARD (LEFT) + KINETIC STAMP (RIGHT) =====
                frame = warm_bgs[tex_idx].copy()
                p = (lt - b3) / max(0.01, b4 - b3)
                pop = ease_out_back(min(1.0, (lt - b3) / 0.26))
                zoom = (1.0 + 0.04 * p) * min(1.02, pop)
                pw = max(1, int(polaroid_left.width * zoom))
                ph = max(1, int(polaroid_left.height * zoom))
                card_z = polaroid_left.resize((pw, ph), Image.Resampling.BILINEAR)
                frame.paste(card_z, (560 - pw // 2 + bob_x, 535 - ph // 2 + bob_y), card_z)

                # Right kinetic studio stamp (warm dark charcoal card with vibrant accent text)
                draw = ImageDraw.Draw(frame)
                kw_p = ease_out_back(min(1.0, max(0.0, (lt - b3 - 0.12) / 0.26)))
                if kw_p > 0.05:
                    kw_lines = wrap_text(draw, spec["keyword"], FONT_HUGE, 660)
                    bh = len(kw_lines) * 92 + 72
                    cy = 515
                    draw_studio_card(draw, (1125, cy - bh // 2, 1845, cy + bh // 2), (32, 35, 46), border_rgb=accent, radius=22, shadow_rgb=(65, 58, 48), shadow=11, border=5)
                    yy = cy - bh // 2 + 32
                    for ln in kw_lines:
                        lb = draw.textbbox((0, 0), ln, font=FONT_HUGE)
                        draw.text((1485 - (lb[2] - lb[0]) // 2, yy), ln, font=FONT_HUGE, fill=(255, 224, 112))
                        yy += 92

                draw_top_hud(frame, sc["chapter"], sc["title"], accent, gprog, dark_mode=False)

            elif lt < b5:
                # ===== BEAT 4: DARK-SLATE STUDIO ANIMATED INFOGRAPHIC =====
                frame = dark_bgs[tex_idx].copy()
                p = (lt - b4) / max(0.01, b5 - b4)
                draw_diagram_dark(frame, spec, accent, p)
                draw_top_hud(frame, sc["chapter"], sc["title"], accent, gprog, dark_mode=True)

            elif lt < b6:
                # ===== BEAT 5: HIGHLIGHTED KEY TAKEAWAY (LEFT) + INTACT POLAROID CARD (RIGHT) =====
                frame = warm_bgs[tex_idx].copy()
                p = (lt - b5) / max(0.01, b6 - b5)
                zoom = 1.0 + 0.045 * p
                pw = max(1, int(polaroid_right.width * zoom))
                ph = max(1, int(polaroid_right.height * zoom))
                card_z = polaroid_right.resize((pw, ph), Image.Resampling.BILINEAR)
                frame.paste(card_z, (1355 - pw // 2 + bob_x, 535 - ph // 2 + bob_y), card_z)

                # Left studio note card with animated warm highlighter swipe!
                draw = ImageDraw.Draw(frame)
                badge_lines = wrap_text(draw, sc["badge"], FONT_CALLOUT, 670)
                bh = len(badge_lines) * 62 + 88
                cy = 515
                draw_studio_card(draw, (78, cy - bh // 2, 815, cy + bh // 2), (246, 241, 230), border_rgb=(36, 34, 32), radius=22, shadow_rgb=(85, 76, 64), shadow=10, border=5)
                # Accent top tape bar
                draw.rounded_rectangle([78, cy - bh // 2, 815, cy - bh // 2 + 16], radius=8, fill=accent)

                hl_p = ease_out_cubic(min(1.0, p / 0.35))
                yy = cy - bh // 2 + 48
                for ln in badge_lines:
                    lb = draw.textbbox((0, 0), ln, font=FONT_CALLOUT)
                    lw = lb[2] - lb[0]
                    hw = int((lw + 18) * hl_p)
                    if hw > 4:
                        draw.rectangle([114, yy + 10, 114 + hw, yy + 52], fill=(248, 224, 112))
                    draw.text((122, yy), ln, font=FONT_CALLOUT, fill=(28, 26, 24))
                    yy += 62

                draw_top_hud(frame, sc["chapter"], sc["title"], accent, gprog, dark_mode=False)

            else:
                # ===== BEAT 6: DARK-SLATE STUDIO "EN LA VIDA REAL" CARD =====
                frame = dark_bgs[tex_idx].copy()
                draw = ImageDraw.Draw(frame)
                p = (lt - b6) / max(0.01, s_dur - b6)
                slide_y = int(45 * (1.0 - ease_out_cubic(min(1.0, p / 0.34))))

                # Warm textured paper card inset on dark studio background!
                draw_studio_card(draw, (140, 215 + slide_y, W - 140, 805 + slide_y), (236, 229, 214), border_rgb=accent, radius=26, shadow_rgb=(10, 11, 16), shadow=12, border=5)
                draw_mini_react_stick(draw, 355, 550 + slide_y, accent, f)

                draw_studio_card(draw, (535, 278 + slide_y, 955, 346 + slide_y), accent, border_rgb=(28, 26, 24), radius=14, shadow_rgb=(80, 72, 62), shadow=5, border=3)
                draw.text((568, 288 + slide_y), "EN LA VIDA REAL", font=FONT_CHAPTER, fill=(252, 250, 246))

                ex_clean = sc["example"].replace("Ejemplo: ", "")
                yy = 398 + slide_y
                for ln in wrap_text(draw, ex_clean, FONT_TITLE, 1120):
                    draw.text((535, yy), ln, font=FONT_TITLE, fill=(28, 26, 24))
                    yy += 72

                draw_top_hud(frame, sc["chapter"], sc["title"], accent, gprog, dark_mode=True)

            # Synced Spanish subtitles
            active_pill = None
            for cp in cue_pills:
                if cp["start"] <= lt <= cp["end"]:
                    active_pill = cp["img"]
                    break
            if active_pill is not None:
                px = (W - active_pill.width) // 2
                py = H - active_pill.height - 38
                frame.paste(active_pill, (px, py), active_pill)

            proc.stdin.write(frame.tobytes())
            frames_written += 1

        elapsed = time.time() - t0_wall
        print(f"  [{sc_idx+1:02d}/{len(scenes)}] {sid} done ({frames_written}/{total_frames} frames, {frames_written/max(0.01, elapsed):.1f} fps)")

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg exited with code {ret}")
    print(f"\nSUCCESS! Rendered {FINAL_VIDEO_V3} in {time.time() - t0_wall:.1f}s")


if __name__ == "__main__":
    render_v3()
