from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path(r"c:\Projects\Repuestos\paint-explainer-sesgos")
IMG_DIR = BASE_DIR / "assets" / "images"
OUT_DIR = BASE_DIR / "output"
FONT_DIR = Path(r"C:\Windows\Fonts")

W, H = 1280, 720


def load_font(candidates, size):
    for name in candidates:
        p = FONT_DIR / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


FONT_MEGA = load_font(["impact.ttf", "bahnschrift.ttf", "segoeuib.ttf"], 126)
FONT_BIG = load_font(["impact.ttf", "bahnschrift.ttf", "segoeuib.ttf"], 108)
FONT_TAG = load_font(["segoeuib.ttf", "arialbd.ttf"], 36)


def extract_sticker(path: Path, max_w: int, max_h: int, border_px: int = 8) -> Image.Image:
    """Flood-fill outer white to transparent and add a crisp white YouTube-thumbnail sticker outline."""
    im = Image.open(path).convert("RGB")
    arr = np.array(im)
    h, w, _ = arr.shape
    is_white = (arr[:, :, 0] > 232) & (arr[:, :, 1] > 232) & (arr[:, :, 2] > 232)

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

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, :3] = arr
    rgba[:, :, 3] = np.where(visited, 0, 255).astype(np.uint8)

    ys, xs = np.where(~visited)
    pad = 24
    rgba = rgba[max(0, ys.min() - pad):min(h, ys.max() + pad),
                max(0, xs.min() - pad):min(w, xs.max() + pad)]

    art = Image.fromarray(rgba, mode="RGBA")
    sc = min(max_w / art.width, max_h / art.height)
    art = art.resize((int(art.width * sc), int(art.height * sc)), Image.Resampling.LANCZOS)

    # Add crisp white sticker outline + soft dark drop shadow
    canvas = Image.new("RGBA", (art.width + 60, art.height + 60), (0, 0, 0, 0))
    alpha = art.split()[3]
    # Dilate alpha for white sticker border
    outline_a = alpha.filter(ImageFilter.MaxFilter(border_px * 2 + 1))
    white_outline = Image.new("RGBA", art.size, (252, 250, 245, 255))
    white_outline.putalpha(outline_a)

    shadow = Image.new("RGBA", art.size, (0, 0, 0, 150))
    shadow.putalpha(outline_a.filter(ImageFilter.GaussianBlur(10)))

    canvas.paste(shadow, (38, 40), shadow)
    canvas.paste(white_outline, (30, 30), white_outline)
    canvas.paste(art, (30, 30), art)
    return canvas


def make_radial_bg(center_rgb, edge_rgb, glow_cx, glow_cy, glow_rgb, glow_strength=0.45):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.5)
    ny = (yy - H * 0.5) / (H * 0.5)
    d = np.clip(np.sqrt(nx * nx + ny * ny) / 1.35, 0.0, 1.0)

    bg = np.zeros((H, W, 3), dtype=np.float32)
    for c in range(3):
        bg[:, :, c] = center_rgb[c] * (1.0 - d) + edge_rgb[c] * d

    # Radial spotlight glow behind subject
    gx = (xx - glow_cx) / (W * 0.36)
    gy = (yy - glow_cy) / (H * 0.48)
    gd = np.exp(-(gx * gx + gy * gy) * 1.4) * glow_strength
    for c in range(3):
        bg[:, :, c] = bg[:, :, c] * (1.0 - gd) + glow_rgb[c] * gd

    # Very subtle studio texture
    rng = np.random.default_rng(7)
    bg += rng.normal(0.0, 1.4, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), mode="RGB")


def draw_outlined_text(draw, pos, text, font, fill, stroke_fill=(12, 12, 16), stroke_width=8, shadow_offset=7):
    x, y = pos
    draw.text((x + shadow_offset, y + shadow_offset), text, font=font, fill=(0, 0, 0), stroke_width=stroke_width, stroke_fill=(0, 0, 0))
    draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)


def draw_pill_tag(draw, x, y, text, font, fill, text_fill, outline, pad_x=26, pad_y=12):
    bb = draw.textbbox((0, 0), text, font=font)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    draw.rounded_rectangle([x, y, x + tw + pad_x * 2, y + th + pad_y * 2 + 6], radius=14, fill=fill, outline=outline, width=4)
    draw.text((x + pad_x, y + pad_y - bb[1]), text, font=font, fill=text_fill)


def build_thumb_a():
    bg = make_radial_bg((34, 38, 52), (16, 18, 26), glow_cx=910, glow_cy=360, glow_rgb=(155, 93, 229), glow_strength=0.42)
    sticker = extract_sticker(IMG_DIR / "14_punto_ciego.png", max_w=650, max_h=620, border_px=7)
    bg.paste(sticker, (W - sticker.width - 10, (H - sticker.height) // 2 + 10), sticker)

    draw = ImageDraw.Draw(bg)
    draw_pill_tag(draw, 62, 122, "14 TRAMPAS MENTALES", FONT_TAG, fill=(230, 57, 70), text_fill=(255, 255, 255), outline=(255, 255, 255))
    draw_outlined_text(draw, (60, 225), "TU CEREBRO", FONT_BIG, fill=(255, 255, 255), stroke_width=9)
    draw_outlined_text(draw, (60, 355), "TE MIENTE", FONT_MEGA, fill=(255, 214, 10), stroke_width=10)
    draw_pill_tag(draw, 62, 535, "EXPLICADO EN 5 MIN", FONT_TAG, fill=(255, 255, 255), text_fill=(20, 20, 26), outline=(18, 18, 22))

    out_path = OUT_DIR / "Miniatura_A_Te_Miente_16x9.png"
    bg.save(out_path, "PNG")
    print(f"Saved {out_path}")


def build_thumb_b():
    bg2 = make_radial_bg((236, 227, 208), (204, 192, 168), glow_cx=900, glow_cy=370, glow_rgb=(255, 245, 220), glow_strength=0.55)
    sticker = extract_sticker(IMG_DIR / "00_intro.png", max_w=700, max_h=620, border_px=7)
    bg2.paste(sticker, (W - sticker.width - 4, (H - sticker.height) // 2 + 14), sticker)

    draw2 = ImageDraw.Draw(bg2)
    draw_pill_tag(draw2, 62, 122, "14 SESGOS COGNITIVOS", FONT_TAG, fill=(26, 28, 36), text_fill=(255, 214, 10), outline=(230, 57, 70))
    draw_outlined_text(draw2, (60, 220), "ASÍ TE", FONT_BIG, fill=(255, 255, 255), stroke_fill=(20, 20, 24), stroke_width=10)
    draw_outlined_text(draw2, (60, 345), "ENGAÑA", FONT_MEGA, fill=(230, 57, 70), stroke_fill=(255, 255, 255), stroke_width=10)
    draw_pill_tag(draw2, 62, 535, "EXPLICADO EN 5 MIN", FONT_TAG, fill=(26, 28, 36), text_fill=(255, 255, 255), outline=(255, 255, 255))

    out_path = OUT_DIR / "Miniatura_B_Cerebro_16x9.png"
    bg2.save(out_path, "PNG")
    print(f"Saved {out_path}")


build_thumb_a()
build_thumb_b()
