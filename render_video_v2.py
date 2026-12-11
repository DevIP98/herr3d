import json
import math
import random
import subprocess
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(r"c:\Projects\Repuestos\paint-explainer-sesgos")
IMG_DIR = BASE_DIR / "assets" / "images"
AUDIO_DIR = BASE_DIR / "assets" / "audio"
OUTPUT_DIR = BASE_DIR / "output"
TIMELINE_PATH = OUTPUT_DIR / "timeline.json"
MASTER_AUDIO_V2 = OUTPUT_DIR / "master_audio_v2.wav"
FINAL_VIDEO_V2 = OUTPUT_DIR / "Todos_Los_Sesgos_Cognitivos_v2_Dinamico_16x9.mp4"

W, H = 1920, 1080
FPS = 30
SR = 44100

FONT_DIR = Path(r"C:\Windows\Fonts")


def load_font(candidates, size):
    for name in candidates:
        p = FONT_DIR / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


FONT_MEGA = load_font(["segoeuib.ttf", "arialbd.ttf"], 118)
FONT_HUGE = load_font(["segoeuib.ttf", "arialbd.ttf"], 84)
FONT_TITLE = load_font(["segoeuib.ttf", "arialbd.ttf"], 54)
FONT_CHAPTER = load_font(["segoeuib.ttf", "arialbd.ttf"], 34)
FONT_CALLOUT = load_font(["segoeuib.ttf", "arialbd.ttf"], 46)
FONT_CARD = load_font(["segoeuib.ttf", "arialbd.ttf"], 38)
FONT_MED = load_font(["segoeuib.ttf", "arialbd.ttf"], 32)
FONT_SUB = load_font(["segoeuib.ttf", "arialbd.ttf"], 38)


# Per-scene kinetic keyword + custom animated diagram spec (Beat 4 = brand-new visual!)
SCENE_BEATS = {
    "00_intro": {
        "keyword": "¡ATAJOS MENTALES!",
        "diagram": "meter",
        "d_title": "ENERGÍA QUE USA TU CEREBRO",
        "d_left": "Pensar lento",
        "d_right": "Usar atajos",
        "d_vals": (15, 92),
    },
    "01_confirmacion": {
        "keyword": "¡SOLO TU OPINIÓN!",
        "diagram": "checklist",
        "d_title": "FILTRO DE TU CEREBRO",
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
            ("Vio 1 TikTok", 95, "#E63946"),
            ("Leyó 1 libro", 55, "#F77F00"),
            ("Estudió 3 años", 35, "#457B9D"),
            ("Experto 10 años", 72, "#2A9D8F"),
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
            ("Buena apariencia / carisma", True),
            ("Seguro es súper inteligente", True),
            ("Seguro es 100% honesto", True),
            ("¿Lo comprobaste? NUNCA", False),
        ],
    },
    "05_anclaje": {
        "keyword": "¡GANGA FICTICIA!",
        "diagram": "price_anchor",
        "d_title": "EL TRUCO DEL PRIMER PRECIO",
        "old_price": "$200",
        "new_price": "$99",
        "note": "¡El mismo producto, distinto ancla!",
    },
    "06_aversion_perdida": {
        "keyword": "¡DUELE EL DOBLE!",
        "diagram": "bars",
        "d_title": "IMPACTO EMOCIONAL EN TU MENTE",
        "bars": [
            ("Ganar $20", 45, "#2A9D8F"),
            ("Perder $20", 96, "#D62828"),
        ],
    },
    "07_superviviente": {
        "keyword": "¡FALTA LA OTRA MITAD!",
        "diagram": "bars",
        "d_title": "LO QUE VES EN INTERNET VS REALIDAD",
        "bars": [
            ("Millonarios famosos", 8, "#FFB703"),
            ("Los que quebraron (invisibles)", 96, "#457B9D"),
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
            ("1 persona sola", 88, "#2A9D8F"),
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
            ("Precio real", 32, "#457B9D"),
            ("Valor porque TÚ lo armaste", 95, "#0096C7"),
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


def tint_rgb(rgb, factor=0.90):
    return tuple(int(c + (255 - c) * factor) for c in rgb)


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


def draw_comic_box(draw, xy, fill_rgb, outline_rgb=(20, 20, 20), radius=20, shadow=8, border=5):
    x0, y0, x1, y1 = xy
    draw.rounded_rectangle([x0 + shadow, y0 + shadow, x1 + shadow, y1 + shadow], radius=radius, fill=(22, 22, 26))
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill_rgb, outline=outline_rgb, width=border)


def prepare_clean_art(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGB")
    arr = np.array(im)
    near_white = (arr[:, :, 0] > 238) & (arr[:, :, 1] > 238) & (arr[:, :, 2] > 238)
    arr[near_white] = 255
    non_white = np.any(arr < 245, axis=2)
    ys, xs = np.where(non_white)
    if len(xs) > 100 and len(ys) > 100:
        pad = 24
        arr = arr[max(0, ys.min() - pad):min(arr.shape[0], ys.max() + pad),
                  max(0, xs.min() - pad):min(arr.shape[1], xs.max() + pad)]
    return Image.fromarray(arr, mode="RGB")


def fit_image(im: Image.Image, max_w: int, max_h: int) -> Image.Image:
    sc = min(max_w / im.width, max_h / im.height)
    return im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.Resampling.LANCZOS)


def crop_focal(im: Image.Image, side: str = "left") -> Image.Image:
    """Create a punchy close-up crop on the left or right half of the illustration."""
    w, h = im.size
    if side == "left":
        crop = im.crop((0, 0, int(w * 0.62), h))
    else:
        crop = im.crop((int(w * 0.38), 0, w, h))
    # Auto-trim white inside the crop so the zoomed character fills the frame
    arr = np.array(crop)
    non_white = np.any(arr < 245, axis=2)
    ys, xs = np.where(non_white)
    if len(xs) > 80 and len(ys) > 80:
        pad = 20
        arr = arr[max(0, ys.min() - pad):min(arr.shape[0], ys.max() + pad),
                  max(0, xs.min() - pad):min(arr.shape[1], xs.max() + pad)]
        crop = Image.fromarray(arr, mode="RGB")
    return crop


def make_subtitle_pill(text: str) -> Image.Image:
    dummy = Image.new("RGBA", (10, 10))
    dd = ImageDraw.Draw(dummy)
    lines = wrap_text(dd, text, FONT_SUB, 1520)
    line_h = 48
    text_w = max(dd.textbbox((0, 0), ln, font=FONT_SUB)[2] for ln in lines)
    box_w = text_w + 60
    box_h = len(lines) * line_h + 24

    pill = Image.new("RGBA", (box_w + 8, box_h + 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(pill)
    draw.rounded_rectangle([4, 4, box_w + 4, box_h + 4], radius=18, fill=(20, 20, 24, 232), outline=(255, 255, 255, 60), width=2)
    y = 13
    for ln in lines:
        lw = draw.textbbox((0, 0), ln, font=FONT_SUB)[2]
        draw.text(((box_w - lw) // 2 + 4, y), ln, font=FONT_SUB, fill=(255, 255, 255, 255))
        y += line_h
    return pill


def draw_top_bar(frame: Image.Image, chapter: str, title: str, accent_rgb, global_prog: float):
    draw = ImageDraw.Draw(frame)
    # Full-width progress bar on top
    pw = int(W * min(1.0, max(0.0, global_prog)))
    if pw > 0:
        draw.rectangle([0, 0, pw, 10], fill=accent_rgb)
    # Compact chapter pill top-left
    cb = draw.textbbox((0, 0), chapter, font=FONT_CHAPTER)
    cw = (cb[2] - cb[0]) + 36
    draw_comic_box(draw, (48, 28, 48 + cw, 82), accent_rgb, radius=14, shadow=5, border=4)
    draw.text((66, 34), chapter, font=FONT_CHAPTER, fill=(255, 255, 255))
    draw.text((48 + cw + 24, 30), title, font=FONT_TITLE, fill=(22, 22, 26))


def draw_diagram_beat(frame: Image.Image, spec: dict, accent_rgb, p: float):
    """Beat 4: Brand-new animated Paint-Explainer diagram / comparison scene!"""
    draw = ImageDraw.Draw(frame)
    ep = ease_out_cubic(min(1.0, p * 2.2))

    # Centered diagram title banner
    dt = spec["d_title"]
    tb = draw.textbbox((0, 0), dt, font=FONT_CALLOUT)
    tw = tb[2] - tb[0]
    bx = (W - tw) // 2 - 36
    draw_comic_box(draw, (bx, 130, bx + tw + 72, 212), (255, 243, 176), radius=18, shadow=7, border=5)
    draw.text(((W - tw) // 2, 142), dt, font=FONT_CALLOUT, fill=(20, 20, 24))

    kind = spec["diagram"]

    if kind == "bars":
        bars = spec["bars"]
        n = len(bars)
        chart_x0, chart_x1 = 260, W - 260
        base_y = 830
        max_h = 460
        draw.line([(chart_x0 - 20, base_y), (chart_x1 + 20, base_y)], fill=(20, 20, 24), width=7)
        slot_w = (chart_x1 - chart_x0) // n
        bar_w = min(220, int(slot_w * 0.56))
        for i, (label, val, col_hex) in enumerate(bars):
            delay = i * 0.14
            bp = ease_out_back(max(0.0, min(1.0, (p - delay) / 0.35)))
            h = int(max_h * (val / 100.0) * max(0.0, bp))
            cx = chart_x0 + i * slot_w + slot_w // 2
            x0, x1 = cx - bar_w // 2, cx + bar_w // 2
            if h > 6:
                draw_comic_box(draw, (x0, base_y - h, x1, base_y), hex_to_rgb(col_hex), radius=14, shadow=7, border=5)
                pct_txt = f"{int(val * min(1.0, max(0.0, bp)))}%"
                pb = draw.textbbox((0, 0), pct_txt, font=FONT_CALLOUT)
                draw.text((cx - (pb[2] - pb[0]) // 2, base_y - h - 64), pct_txt, font=FONT_CALLOUT, fill=(20, 20, 24))
            lines = wrap_text(draw, label, FONT_MED, slot_w - 20)
            ly = base_y + 18
            for ln in lines:
                lb = draw.textbbox((0, 0), ln, font=FONT_MED)
                draw.text((cx - (lb[2] - lb[0]) // 2, ly), ln, font=FONT_MED, fill=(25, 25, 30))
                ly += 38

    elif kind == "checklist":
        items = spec["items"]
        start_y = 265
        row_h = 142
        for i, (txt, is_yes) in enumerate(items):
            delay = i * 0.16
            if p < delay:
                continue
            rp = ease_out_back(min(1.0, (p - delay) / 0.25))
            slide_x = int(120 * (1.0 - ease_out_cubic(min(1.0, (p - delay) / 0.22))))
            y0 = start_y + i * row_h
            bg = (232, 252, 238) if is_yes else (255, 234, 236)
            col = (34, 165, 89) if is_yes else (225, 45, 57)
            draw_comic_box(draw, (280 + slide_x, y0, W - 280 + slide_x, y0 + 110), bg, radius=18, shadow=7, border=5)
            # Icon circle
            icx, icy = 355 + slide_x, y0 + 55
            r = int(34 * min(1.15, rp))
            draw.ellipse([icx - r, icy - r, icx + r, icy + r], fill=col, outline=(20, 20, 24), width=4)
            if is_yes:
                draw.line([(icx - 14, icy + 2), (icx - 3, icy + 14), (icx + 16, icy - 12)], fill=(255, 255, 255), width=8)
            else:
                draw.line([(icx - 13, icy - 13), (icx + 13, icy + 13)], fill=(255, 255, 255), width=8)
                draw.line([(icx + 13, icy - 13), (icx - 13, icy + 13)], fill=(255, 255, 255), width=8)
            draw.text((425 + slide_x, y0 + 30), txt, font=FONT_CARD, fill=(20, 20, 24))

    elif kind == "vs":
        # Split-screen comic comparison
        lp = ease_out_cubic(min(1.0, p / 0.30))
        rp = ease_out_cubic(max(0.0, min(1.0, (p - 0.28) / 0.30)))
        lx = int(-240 * (1.0 - lp))
        rx = int(240 * (1.0 - rp))

        # Left card (red tint)
        draw_comic_box(draw, (140 + lx, 280, 880 + lx, 820), (255, 234, 236), radius=24, shadow=9, border=6)
        draw_comic_box(draw, (180 + lx, 310, 840 + lx, 405), (225, 45, 57), radius=16, shadow=5, border=4)
        hb = draw.textbbox((0, 0), spec["left_head"], font=FONT_CALLOUT)
        draw.text((510 + lx - (hb[2] - hb[0]) // 2, 326), spec["left_head"], font=FONT_CALLOUT, fill=(255, 255, 255))
        lines = wrap_text(draw, spec["left_body"], FONT_CARD, 600)
        yy = 470
        for ln in lines:
            lb = draw.textbbox((0, 0), ln, font=FONT_CARD)
            draw.text((510 + lx - (lb[2] - lb[0]) // 2, yy), ln, font=FONT_CARD, fill=(25, 25, 30))
            yy += 56

        # Center VS starburst
        if p > 0.15:
            vs_s = ease_out_back(min(1.0, (p - 0.15) / 0.25))
            vr = int(68 * vs_s)
            draw.ellipse([W // 2 - vr, 540 - vr, W // 2 + vr, 540 + vr], fill=(255, 212, 59), outline=(20, 20, 24), width=6)
            vb = draw.textbbox((0, 0), "VS", font=FONT_CALLOUT)
            draw.text((W // 2 - (vb[2] - vb[0]) // 2, 540 - 30), "VS", font=FONT_CALLOUT, fill=(20, 20, 24))

        # Right card (green tint)
        if p > 0.25:
            draw_comic_box(draw, (1040 + rx, 280, 1780 + rx, 820), (230, 252, 238), radius=24, shadow=9, border=6)
            draw_comic_box(draw, (1080 + rx, 310, 1740 + rx, 405), (34, 165, 89), radius=16, shadow=5, border=4)
            hb = draw.textbbox((0, 0), spec["right_head"], font=FONT_CALLOUT)
            draw.text((1410 + rx - (hb[2] - hb[0]) // 2, 326), spec["right_head"], font=FONT_CALLOUT, fill=(255, 255, 255))
            lines = wrap_text(draw, spec["right_body"], FONT_CARD, 600)
            yy = 470
            for ln in lines:
                lb = draw.textbbox((0, 0), ln, font=FONT_CARD)
                draw.text((1410 + rx - (lb[2] - lb[0]) // 2, yy), ln, font=FONT_CARD, fill=(25, 25, 30))
                yy += 56

    elif kind == "meter":
        # Dual horizontal progress meters filling dramatically
        v1, v2 = spec["d_vals"]
        rows = [
            (spec["d_left"], v1, (225, 45, 57), 340, 0.0),
            (spec["d_right"], v2, (34, 165, 89), 590, 0.26),
        ]
        for label, val, col, y0, delay in rows:
            mp = ease_out_cubic(max(0.0, min(1.0, (p - delay) / 0.45)))
            draw.text((250, y0 - 65), label, font=FONT_CALLOUT, fill=(20, 20, 24))
            draw_comic_box(draw, (250, y0, W - 250, y0 + 105), (242, 242, 246), radius=20, shadow=7, border=5)
            fill_w = int((W - 500 - 16) * (val / 100.0) * mp)
            if fill_w > 18:
                draw.rounded_rectangle([258, y0 + 8, 258 + fill_w, y0 + 97], radius=14, fill=col)
            ptxt = f"{int(val * mp)}%"
            draw.text((W - 220, y0 + 22), ptxt, font=FONT_CALLOUT, fill=col)

    elif kind == "price_anchor":
        # Giant price tag with animated red marker strike-through -> green new price pop!
        draw_comic_box(draw, (280, 290, 880, 760), (255, 240, 240), radius=26, shadow=9, border=6)
        ob = draw.textbbox((0, 0), spec["old_price"], font=FONT_MEGA)
        draw.text((580 - (ob[2] - ob[0]) // 2, 430), spec["old_price"], font=FONT_MEGA, fill=(130, 130, 138))
        # Animated red diagonal strike-through!
        if p > 0.22:
            sp = min(1.0, (p - 0.22) / 0.22)
            x1 = 360 + int(440 * sp)
            y1 = 640 - int(240 * sp)
            draw.line([(360, 640), (x1, y1)], fill=(230, 35, 50), width=18)

        # Right giant green sale price pops in!
        if p > 0.40:
            np_s = ease_out_back(min(1.0, (p - 0.40) / 0.28))
            cx, cy = 1340, 525
            bw, bh = int(300 * np_s), int(235 * np_s)
            draw_comic_box(draw, (cx - bw, cy - bh, cx + bw, cy + bh), (226, 252, 234), radius=26, shadow=9, border=6)
            nb = draw.textbbox((0, 0), spec["new_price"], font=FONT_MEGA)
            draw.text((cx - (nb[2] - nb[0]) // 2, cy - 85), spec["new_price"], font=FONT_MEGA, fill=(24, 150, 76))
            note_b = draw.textbbox((0, 0), "¡OFERTA!", font=FONT_CALLOUT)
            draw.text((cx - (note_b[2] - note_b[0]) // 2, cy + 85), "¡OFERTA!", font=FONT_CALLOUT, fill=(225, 45, 57))


def draw_mini_react_stick(draw, cx, cy, accent_rgb, frame_idx):
    """Cute lively Paint-style stick figure reacting on the Example flash card."""
    bob = int(math.sin(frame_idx * 0.25) * 6)
    cy += bob
    # Head
    draw.ellipse([cx - 56, cy - 165, cx + 56, cy - 53], fill=(255, 255, 255), outline=(20, 20, 24), width=8)
    # Expressive eyes + mouth
    draw.ellipse([cx - 24, cy - 126, cx - 10, cy - 112], fill=(20, 20, 24))
    draw.ellipse([cx + 10, cy - 126, cx + 24, cy - 112], fill=(20, 20, 24))
    draw.arc([cx - 24, cy - 102, cx + 24, cy - 72], start=15, end=165, fill=(20, 20, 24), width=7)
    # Shirt
    draw.polygon([(cx - 38, cy - 52), (cx + 38, cy - 52), (cx + 48, cy + 48), (cx - 48, cy + 48)], fill=accent_rgb, outline=(20, 20, 24), width=8)
    # Pointing arm toward text!
    draw.line([(cx + 38, cy - 26), (cx + 112, cy - 58)], fill=(20, 20, 24), width=9)
    draw.line([(cx - 38, cy - 26), (cx - 78, cy + 28)], fill=(20, 20, 24), width=9)
    # Legs
    draw.line([(cx - 18, cy + 48), (cx - 42, cy + 145)], fill=(20, 20, 24), width=9)
    draw.line([(cx + 18, cy + 48), (cx + 42, cy + 145)], fill=(20, 20, 24), width=9)


def build_dynamic_audio(timeline: dict):
    """Re-mix master audio with crisp SFX on EVERY 3-second visual cut!"""
    import wave

    def read_wav(p: Path) -> np.ndarray:
        with wave.open(str(p), "rb") as wf:
            nc = wf.getnchannels()
            raw = wf.readframes(wf.getnframes())
        d = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        return np.stack([d, d], axis=1) if nc == 1 else d.reshape(-1, nc)[:, :2]

    def write_wav(p: Path, s: np.ndarray):
        s = np.clip(s, -1.0, 1.0)
        pcm = (s * 32767.0).astype(np.int16)
        with wave.open(str(p), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.tobytes())

    def mix_into(master, clip, start_s, gain=1.0):
        idx = int(start_s * SR)
        if idx < 0 or idx >= len(master):
            return
        seg = min(len(clip), len(master) - idx)
        master[idx:idx + seg] += clip[:seg] * gain

    sfx_pop = read_wav(AUDIO_DIR / "sfx_pop.wav")
    sfx_whoosh = read_wav(AUDIO_DIR / "sfx_whoosh.wav")
    sfx_ding = read_wav(AUDIO_DIR / "sfx_ding.wav")
    bg = read_wav(AUDIO_DIR / "bg_music.wav")

    master = bg * 0.25
    for sc in timeline["scenes"]:
        s0 = float(sc["start"])
        sd = float(sc["duration"])
        vo = read_wav(Path(sc["wav_path"]))
        # Beat 1: Title slam
        mix_into(master, sfx_whoosh, s0 + 0.01, 0.70)
        mix_into(master, sfx_pop, s0 + 0.12, 0.60)
        # Voiceover
        mix_into(master, vo, s0 + float(sc["narration_offset"]), 1.08)
        # Beat 2 (13%): Sketch reveal
        mix_into(master, sfx_whoosh, s0 + sd * 0.13, 0.38)
        # Beat 3 (32%): Dramatic zoom punch-in
        mix_into(master, sfx_pop, s0 + sd * 0.32, 0.45)
        # Beat 4 (50%): Animated diagram cut
        mix_into(master, sfx_whoosh, s0 + sd * 0.50, 0.45)
        mix_into(master, sfx_pop, s0 + sd * 0.53, 0.35)
        # Beat 5 (72%): Second zoom + highlight
        mix_into(master, sfx_pop, s0 + sd * 0.72, 0.35)
        # Beat 6 (85%): Example comic card
        mix_into(master, sfx_ding, s0 + sd * 0.85, 0.42)

    peak = float(np.max(np.abs(master)))
    if peak > 0.86:
        master *= (0.86 / peak)
    write_wav(MASTER_AUDIO_V2, master)
    print(f"Built dynamic audio with per-cut SFX: {MASTER_AUDIO_V2}")


def render_v2():
    timeline = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    build_dynamic_audio(timeline)

    total_dur = float(timeline["total_duration"])
    scenes = timeline["scenes"]
    total_frames = int(round(total_dur * FPS))
    print(f"Rendering DYNAMIC v2 (6 beats/scene = ~96 visual cuts!) | {total_dur:.2f}s | {total_frames} frames")

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", str(MASTER_AUDIO_V2),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(FINAL_VIDEO_V2),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    # Clean dot-grid white canvas
    base_white = Image.new("RGB", (W, H), (255, 255, 255))
    bdraw = ImageDraw.Draw(base_white)
    for gx in range(60, W - 40, 56):
        for gy in range(110, H - 110, 56):
            bdraw.point((gx, gy), fill=(230, 230, 236))

    t0_wall = time.time()
    frames_written = 0

    for sc_idx, sc in enumerate(scenes):
        sid = sc["id"]
        s_start = float(sc["start"])
        s_dur = float(sc["duration"])
        n_offset = float(sc["narration_offset"])
        accent = hex_to_rgb(sc["accent_color"])
        tint = tint_rgb(accent, 0.88)
        spec = SCENE_BEATS[sid]

        next_start = float(scenes[sc_idx + 1]["start"]) if sc_idx + 1 < len(scenes) else total_dur
        start_f = int(round(s_start * FPS))
        end_f = int(round(next_start * FPS))
        n_frames = max(1, end_f - start_f)

        # Prepare wide art + left/right dramatic zoom crops!
        raw_art = prepare_clean_art(IMG_DIR / sc["image_file"])
        wide_art = fit_image(raw_art, 1460, 740)
        zoom_left = fit_image(crop_focal(raw_art, "left"), 1020, 720)
        zoom_right = fit_image(crop_focal(raw_art, "right"), 1020, 720)

        # Pre-render subtitle pills
        cue_pills = [{
            "start": n_offset + float(c["start"]),
            "end": n_offset + float(c["end"]) + 0.32,
            "img": make_subtitle_pill(c["text"]),
        } for c in sc["cues"]]

        # 6 fast beats (~2.5s - 3.8s each!)
        b2 = s_dur * 0.13   # Full-art sketch wipe reveal
        b3 = s_dur * 0.32   # Dramatic Left Zoom + Red Circle + Kinetic Keyword
        b4 = s_dur * 0.50   # BRAND-NEW Animated Diagram / VS / Chart Scene!
        b5 = s_dur * 0.72   # Dramatic Right Zoom + Highlighted Key Takeaway
        b6 = s_dur * 0.85   # Full-Screen Comic "EJEMPLO REAL" Card + Animated Stick-Figure

        for f in range(n_frames):
            lt = f / FPS
            gt = (start_f + f) / FPS
            gprog = gt / total_dur

            # Micro hand-drawn boiling bob (every 4 frames)
            bob_y = int(round(math.sin((f // 4) * 0.7) * 4.0))
            bob_x = int(round(math.cos((f // 4) * 0.5) * 3.0))

            if lt < b2:
                # ===== BEAT 1: FULL-SCREEN KINETIC TITLE SLAM =====
                frame = Image.new("RGB", (W, H), tint)
                draw = ImageDraw.Draw(frame)
                p = lt / max(0.01, b2)
                sc_pop = ease_out_back(min(1.0, p / 0.38))

                # Big decorative diagonal comic stripes in corners
                draw.polygon([(0, 0), (340, 0), (0, 260)], fill=accent)
                draw.polygon([(W, H), (W - 340, H), (W, H - 260)], fill=accent)

                # Giant chapter pill
                ch_txt = sc["chapter"]
                cb = draw.textbbox((0, 0), ch_txt, font=FONT_HUGE)
                cw = int((cb[2] - cb[0] + 100) * min(1.08, sc_pop))
                ch = int(128 * min(1.08, sc_pop))
                draw_comic_box(draw, (W // 2 - cw // 2, 260 - ch // 2, W // 2 + cw // 2, 260 + ch // 2), accent, radius=28, shadow=10, border=6)
                draw.text((W // 2 - (cb[2] - cb[0]) // 2, 212), ch_txt, font=FONT_HUGE, fill=(255, 255, 255))

                # Giant title slamming in
                lines = wrap_text(draw, sc["title"].upper(), FONT_MEGA, 1580)
                ty = 400 + int(45 * (1.0 - ease_out_cubic(min(1.0, p / 0.35))))
                for ln in lines:
                    lb = draw.textbbox((0, 0), ln, font=FONT_MEGA)
                    lw = lb[2] - lb[0]
                    draw.text(((W - lw) // 2 + 5, ty + 5), ln, font=FONT_MEGA, fill=(255, 255, 255))
                    draw.text(((W - lw) // 2, ty), ln, font=FONT_MEGA, fill=(20, 20, 24))
                    ty += 126

                # Animated hand-drawn accent underline sweeping across
                u_p = ease_out_cubic(max(0.0, min(1.0, (p - 0.18) / 0.35)))
                if u_p > 0:
                    ux0 = W // 2 - 420
                    ux1 = ux0 + int(840 * u_p)
                    draw.line([(ux0, ty + 18), (ux1, ty + 18)], fill=accent, width=14)

            elif lt < b3:
                # ===== BEAT 2: PROGRESSIVE SKETCH-WIPE REVEAL OF FULL ILLUSTRATION =====
                frame = base_white.copy()
                p = (lt - b2) / max(0.01, b3 - b2)
                zoom = 1.0 + 0.06 * p
                aw = max(1, int(wide_art.width * zoom))
                ah = max(1, int(wide_art.height * zoom))
                art_z = wide_art.resize((aw, ah), Image.Resampling.BILINEAR)

                # Progressive left-to-right sketch wipe over first 0.55s
                wipe_p = ease_out_cubic(min(1.0, (lt - b2) / 0.55))
                vis_w = max(1, int(aw * wipe_p))
                ax = (W - aw) // 2 + bob_x
                ay = 520 - ah // 2 + bob_y
                frame.paste(art_z.crop((0, 0, vis_w, ah)), (ax, ay))

                # Animated marker cursor drawing the wipe edge!
                if wipe_p < 0.98:
                    draw = ImageDraw.Draw(frame)
                    mx = ax + vis_w
                    my = ay + ah // 2 + int(math.sin(lt * 35) * 90)
                    draw.polygon([(mx, my), (mx + 22, my - 58), (mx + 46, my - 46), (mx + 14, my + 8)], fill=accent, outline=(20, 20, 24), width=4)
                    draw.ellipse([mx - 8, my - 8, mx + 8, my + 8], fill=(20, 20, 24))

                draw_top_bar(frame, sc["chapter"], sc["title"], accent, gprog)

            elif lt < b4:
                # ===== BEAT 3: DRAMATIC JUMP-CUT ZOOM (LEFT) + RED CIRCLE + KINETIC KEYWORD =====
                frame = base_white.copy()
                p = (lt - b3) / max(0.01, b4 - b3)
                pop = ease_out_back(min(1.0, (lt - b3) / 0.22))
                zoom = (1.0 + 0.07 * p) * min(1.03, pop)
                aw = max(1, int(zoom_left.width * zoom))
                ah = max(1, int(zoom_left.height * zoom))
                art_z = zoom_left.resize((aw, ah), Image.Resampling.BILINEAR)
                ax = 540 - aw // 2 + bob_x
                ay = 530 - ah // 2 + bob_y
                frame.paste(art_z, (ax, ay))

                draw = ImageDraw.Draw(frame)
                # Hand-drawn red highlight arc sketching around the zoomed gag
                arc_end = int(340 * ease_out_cubic(min(1.0, p / 0.35)))
                if arc_end > 5:
                    draw.arc([ax - 24, ay - 20, ax + aw + 24, ay + ah + 20], start=-10, end=-10 + arc_end, fill=accent, width=10)

                # Giant kinetic keyword stamp on the right!
                kw = spec["keyword"]
                kw_p = ease_out_back(min(1.0, max(0.0, (lt - b3 - 0.12) / 0.25)))
                if kw_p > 0.05:
                    kw_lines = wrap_text(draw, kw, FONT_HUGE, 720)
                    box_h = len(kw_lines) * 96 + 64
                    cy = 480
                    draw_comic_box(draw, (1120, cy - box_h // 2, 1850, cy + box_h // 2), (255, 243, 176), radius=24, shadow=10, border=6)
                    yy = cy - box_h // 2 + 28
                    for ln in kw_lines:
                        lb = draw.textbbox((0, 0), ln, font=FONT_HUGE)
                        draw.text((1485 - (lb[2] - lb[0]) // 2, yy), ln, font=FONT_HUGE, fill=accent)
                        yy += 96

                draw_top_bar(frame, sc["chapter"], sc["title"], accent, gprog)

            elif lt < b5:
                # ===== BEAT 4: BRAND-NEW ANIMATED DIAGRAM / CHART / VS SCENE =====
                frame = base_white.copy()
                p = (lt - b4) / max(0.01, b5 - b4)
                draw_diagram_beat(frame, spec, accent, p)
                draw_top_bar(frame, sc["chapter"], sc["title"], accent, gprog)

            elif lt < b6:
                # ===== BEAT 5: DRAMATIC JUMP-CUT ZOOM (RIGHT) + HIGHLIGHTED TAKEAWAY =====
                frame = base_white.copy()
                p = (lt - b5) / max(0.01, b6 - b5)
                zoom = 1.0 + 0.07 * p
                aw = max(1, int(zoom_right.width * zoom))
                ah = max(1, int(zoom_right.height * zoom))
                art_z = zoom_right.resize((aw, ah), Image.Resampling.BILINEAR)
                ax = 1360 - aw // 2 + bob_x
                ay = 530 - ah // 2 + bob_y
                frame.paste(art_z, (ax, ay))

                draw = ImageDraw.Draw(frame)
                # Left big sticky-note takeaway with animated yellow highlighter swipe!
                badge_lines = wrap_text(draw, sc["badge"], FONT_CALLOUT, 680)
                bh = len(badge_lines) * 62 + 80
                cy = 500
                draw_comic_box(draw, (80, cy - bh // 2, 820, cy + bh // 2), (255, 255, 255), radius=24, shadow=10, border=6)
                # Animated highlighter sweep behind text
                hl_p = ease_out_cubic(min(1.0, p / 0.35))
                yy = cy - bh // 2 + 40
                for ln in badge_lines:
                    lb = draw.textbbox((0, 0), ln, font=FONT_CALLOUT)
                    lw = lb[2] - lb[0]
                    hw = int((lw + 18) * hl_p)
                    if hw > 4:
                        draw.rectangle([118, yy + 10, 118 + hw, yy + 54], fill=(255, 240, 120))
                    draw.text((126, yy), ln, font=FONT_CALLOUT, fill=(20, 20, 24))
                    yy += 62

                draw_top_bar(frame, sc["chapter"], sc["title"], accent, gprog)

            else:
                # ===== BEAT 6: FULL-SCREEN COMIC "EJEMPLO REAL" CARD + ANIMATED STICK FIGURE =====
                frame = Image.new("RGB", (W, H), tint)
                draw = ImageDraw.Draw(frame)
                p = (lt - b6) / max(0.01, s_dur - b6)
                slide_y = int(50 * (1.0 - ease_out_cubic(min(1.0, p / 0.35))))

                # Big crisp white comic panel
                draw_comic_box(draw, (140, 210 + slide_y, W - 140, 810 + slide_y), (255, 255, 255), radius=28, shadow=12, border=6)
                # Animated stick-figure reacting on the left inside the panel
                draw_mini_react_stick(draw, 355, 550 + slide_y, accent, f)

                # Tag pill "EN LA VIDA REAL"
                draw_comic_box(draw, (540, 275 + slide_y, 980, 345 + slide_y), accent, radius=16, shadow=5, border=4)
                draw.text((572, 286 + slide_y), "EN LA VIDA REAL", font=FONT_CHAPTER, fill=(255, 255, 255))

                # Example text huge & punchy
                ex_clean = sc["example"].replace("Ejemplo: ", "")
                ex_lines = wrap_text(draw, ex_clean, FONT_TITLE, 1120)
                yy = 395 + slide_y
                for ln in ex_lines:
                    draw.text((540, yy), ln, font=FONT_TITLE, fill=(22, 22, 26))
                    yy += 72

                draw_top_bar(frame, sc["chapter"], sc["title"], accent, gprog)

            # Synced Spanish subtitle pill (shown on Beats 2-6, hidden during 2s title slam unless speaking)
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
    print(f"\nSUCCESS! Rendered {FINAL_VIDEO_V2} in {time.time() - t0_wall:.1f}s")


if __name__ == "__main__":
    render_v2()
