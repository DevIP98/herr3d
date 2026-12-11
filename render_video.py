import json
import math
import subprocess
import sys
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(r"c:\Projects\Repuestos\paint-explainer-sesgos")
IMG_DIR = BASE_DIR / "assets" / "images"
OUTPUT_DIR = BASE_DIR / "output"
TIMELINE_PATH = OUTPUT_DIR / "timeline.json"
MASTER_AUDIO = OUTPUT_DIR / "master_audio.wav"
FINAL_VIDEO = OUTPUT_DIR / "Todos_Los_Sesgos_Cognitivos_16x9.mp4"

W, H = 1920, 1080
FPS = 30

# Windows font paths
FONT_DIR = Path(r"C:\Windows\Fonts")


def load_font(candidates, size):
    for name in candidates:
        p = FONT_DIR / name
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


FONT_TITLE = load_font(["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"], 58)
FONT_CHAPTER = load_font(["segoeuib.ttf", "arialbd.ttf"], 34)
FONT_BADGE = load_font(["segoeuib.ttf", "arialbd.ttf"], 30)
FONT_EXAMPLE = load_font(["segoeuib.ttf", "arialbd.ttf"], 27)
FONT_SUB = load_font(["segoeuib.ttf", "arialbd.ttf"], 38)
FONT_SMALL = load_font(["segoeui.ttf", "arial.ttf"], 24)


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


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_width: int):
    words = text.split()
    lines = []
    cur = []
    for w in words:
        test = " ".join(cur + [w])
        bbox = draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def draw_comic_box(img: Image.Image, xy, fill_rgb, outline_rgb=(20, 20, 20), radius=18, shadow_offset=6, border=4):
    """Draw a crisp Paint-Explainer style rounded box with solid black comic offset shadow."""
    draw = ImageDraw.Draw(img)
    x0, y0, x1, y1 = xy
    # Offset shadow
    draw.rounded_rectangle(
        [x0 + shadow_offset, y0 + shadow_offset, x1 + shadow_offset, y1 + shadow_offset],
        radius=radius,
        fill=(25, 25, 25, 255),
    )
    # Main box
    draw.rounded_rectangle(
        [x0, y0, x1, y1],
        radius=radius,
        fill=fill_rgb + (255,) if len(fill_rgb) == 3 else fill_rgb,
        outline=outline_rgb + (255,) if len(outline_rgb) == 3 else outline_rgb,
        width=border,
    )


def prepare_artwork(path: Path, target_w: int = 1220, target_h: int = 640) -> Image.Image:
    """Load illustration, whiten near-white background, auto-crop margins, and fit cleanly."""
    im = Image.open(path).convert("RGB")
    arr = np.array(im)

    # Whiten near-white pixels (>242 across RGB) so it blends seamlessly onto #FFFFFF canvas
    near_white = (arr[:, :, 0] > 240) & (arr[:, :, 1] > 240) & (arr[:, :, 2] > 240)
    arr[near_white] = 255

    # Auto-crop empty white margin around artwork
    non_white = np.any(arr < 245, axis=2)
    ys, xs = np.where(non_white)
    if len(xs) > 100 and len(ys) > 100:
        pad = 24
        x0 = max(0, int(xs.min()) - pad)
        y0 = max(0, int(ys.min()) - pad)
        x1 = min(arr.shape[1], int(xs.max()) + pad)
        y1 = min(arr.shape[0], int(ys.max()) + pad)
        arr = arr[y0:y1, x0:x1]

    clean = Image.fromarray(arr, mode="RGB")
    scale = min(target_w / clean.width, target_h / clean.height)
    new_w = max(1, int(clean.width * scale))
    new_h = max(1, int(clean.height * scale))
    return clean.resize((new_w, new_h), Image.Resampling.LANCZOS)


def make_badge_card(text: str, accent_rgb) -> Image.Image:
    dummy = Image.new("RGBA", (10, 10))
    dd = ImageDraw.Draw(dummy)
    lines = wrap_text(dd, text, FONT_BADGE, 470)
    line_h = 38
    text_w = max(dd.textbbox((0, 0), ln, font=FONT_BADGE)[2] for ln in lines)
    box_w = min(530, text_w + 56)
    box_h = len(lines) * line_h + 36

    card = Image.new("RGBA", (box_w + 16, box_h + 16), (0, 0, 0, 0))
    # Bright warm yellow sticky-note feel with accent stripe
    draw_comic_box(card, (4, 4, box_w + 4, box_h + 4), (255, 243, 176), radius=16, shadow_offset=6, border=4)
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle([4, 4, 20, box_h + 4], radius=8, fill=accent_rgb + (255,))
    draw.line([(20, 6), (20, box_h + 2)], fill=(20, 20, 20, 255), width=3)

    y = 20
    for ln in lines:
        draw.text((34, y), ln, font=FONT_BADGE, fill=(20, 20, 20, 255))
        y += line_h
    return card


def make_example_card(text: str, accent_rgb) -> Image.Image:
    dummy = Image.new("RGBA", (10, 10))
    dd = ImageDraw.Draw(dummy)
    lines = wrap_text(dd, text, FONT_EXAMPLE, 480)
    line_h = 35
    text_w = max(dd.textbbox((0, 0), ln, font=FONT_EXAMPLE)[2] for ln in lines)
    box_w = min(540, text_w + 56)
    box_h = len(lines) * line_h + 34

    card = Image.new("RGBA", (box_w + 16, box_h + 16), (0, 0, 0, 0))
    draw_comic_box(card, (4, 4, box_w + 4, box_h + 4), (255, 255, 255), radius=16, shadow_offset=6, border=4)
    draw = ImageDraw.Draw(card)
    # Top accent strip
    draw.rounded_rectangle([4, 4, box_w + 4, 16], radius=6, fill=accent_rgb + (255,))

    y = 24
    for ln in lines:
        draw.text((26, y), ln, font=FONT_EXAMPLE, fill=(30, 30, 30, 255))
        y += line_h
    return card


def make_subtitle_pill(text: str) -> Image.Image:
    dummy = Image.new("RGBA", (10, 10))
    dd = ImageDraw.Draw(dummy)
    lines = wrap_text(dd, text, FONT_SUB, 1480)
    line_h = 48
    text_w = max(dd.textbbox((0, 0), ln, font=FONT_SUB)[2] for ln in lines)
    box_w = text_w + 64
    box_h = len(lines) * line_h + 26

    pill = Image.new("RGBA", (box_w + 8, box_h + 8), (0, 0, 0, 0))
    draw = ImageDraw.Draw(pill)
    draw.rounded_rectangle(
        [4, 4, box_w + 4, box_h + 4],
        radius=20,
        fill=(22, 22, 26, 228),
        outline=(255, 255, 255, 45),
        width=2,
    )
    y = 14
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=FONT_SUB)
        lw = bbox[2] - bbox[0]
        draw.text(((box_w - lw) // 2 + 4, y), ln, font=FONT_SUB, fill=(255, 255, 255, 255))
        y += line_h
    return pill


def make_header_layer(chapter: str, title: str, accent_rgb) -> Image.Image:
    layer = Image.new("RGBA", (W, 140), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    # Subtle bottom divider line like a clean whiteboard header
    draw.line([(60, 128), (W - 60, 128)], fill=(225, 225, 225, 255), width=3)

    # Chapter pill on left
    cb = draw.textbbox((0, 0), chapter, font=FONT_CHAPTER)
    cw = (cb[2] - cb[0]) + 44
    ch = 58
    draw_comic_box(layer, (64, 38, 64 + cw, 38 + ch), accent_rgb, radius=14, shadow_offset=5, border=4)
    draw = ImageDraw.Draw(layer)
    draw.text((64 + 22, 46), chapter, font=FONT_CHAPTER, fill=(255, 255, 255, 255))

    # Main title next to chapter pill
    tx = 64 + cw + 34
    draw.text((tx, 34), title, font=FONT_TITLE, fill=(20, 20, 24, 255))
    return layer


def paste_scaled_rgba(canvas: Image.Image, overlay: Image.Image, cx: int, cy: int, scale: float):
    if scale <= 0.02:
        return
    if abs(scale - 1.0) > 0.005:
        nw = max(1, int(overlay.width * scale))
        nh = max(1, int(overlay.height * scale))
        ov = overlay.resize((nw, nh), Image.Resampling.BILINEAR)
    else:
        ov = overlay
    x = int(cx - ov.width / 2)
    y = int(cy - ov.height / 2)
    canvas.paste(ov, (x, y), ov)


def render():
    timeline = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    total_dur = float(timeline["total_duration"])
    scenes = timeline["scenes"]
    total_frames = int(round(total_dur * FPS))

    print(f"Rendering {len(scenes)} scenes | {total_dur:.2f}s | {total_frames} frames @ {FPS}fps (1920x1080)")

    # Verify all images exist before starting
    for sc in scenes:
        p = IMG_DIR / sc["image_file"]
        if not p.exists():
            raise FileNotFoundError(f"Missing image: {p}")

    # Launch FFmpeg to receive raw RGB24 frames and mux with master_audio.wav
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(MASTER_AUDIO),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(FINAL_VIDEO),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    # Pre-create clean white base background with subtle dot-grid texture
    base_bg = Image.new("RGB", (W, H), (255, 255, 255))
    bg_draw = ImageDraw.Draw(base_bg)
    # Subtle light-gray notebook dots in the middle workspace
    for gx in range(80, W - 60, 48):
        for gy in range(160, H - 140, 48):
            bg_draw.point((gx, gy), fill=(232, 232, 236))

    t0_wall = time.time()
    frames_written = 0

    for sc_idx, sc in enumerate(scenes):
        s_start = float(sc["start"])
        s_dur = float(sc["duration"])
        n_offset = float(sc["narration_offset"])
        accent_rgb = hex_to_rgb(sc["accent_color"])

        # Determine exact frame count for this scene so audio/video stay locked to 0ms drift
        next_start = float(scenes[sc_idx + 1]["start"]) if sc_idx + 1 < len(scenes) else total_dur
        start_f = int(round(s_start * FPS))
        end_f = int(round(next_start * FPS))
        n_frames = max(1, end_f - start_f)

        # Pre-render static scene assets
        art_base = prepare_artwork(IMG_DIR / sc["image_file"], target_w=1180, target_h=660)
        header = make_header_layer(sc["chapter"], sc["title"], accent_rgb)
        badge = make_badge_card(sc["badge"], accent_rgb)
        example = make_example_card(sc["example"], accent_rgb)

        # Pre-render subtitle pills for each cue
        cue_pills = []
        for c in sc["cues"]:
            cue_pills.append({
                "start": n_offset + float(c["start"]),
                "end": n_offset + float(c["end"]) + 0.35,
                "img": make_subtitle_pill(c["text"]),
            })

        # Determine badge & example trigger times (matching audio SFX!)
        badge_t = s_dur * 0.32
        example_t = s_dur * 0.66

        for f in range(n_frames):
            local_t = f / FPS
            global_t = (start_f + f) / FPS

            frame = base_bg.copy()

            # 1. Center artwork with elastic pop-in + gentle continuous zoom + subtle 2D hand-drawn float
            art_in = ease_out_back(local_t / 0.42)
            zoom = 1.0 + 0.045 * (local_t / max(0.1, s_dur))
            # Subtle playful hand-drawn bob (changes softly every 4 frames)
            step_phase = (f // 4) * 0.55
            bob_y = int(round(math.sin(step_phase) * 3.0))
            bob_x = int(round(math.cos(step_phase * 0.7) * 2.0))

            art_scale = art_in * zoom
            aw = max(1, int(art_base.width * art_scale))
            ah = max(1, int(art_base.height * art_scale))
            art_resized = art_base.resize((aw, ah), Image.Resampling.BILINEAR)

            # Position artwork slightly left of center when cards appear on right, or centered cleanly
            ax = int(W * 0.43 - aw / 2) + bob_x
            ay = int(535 - ah / 2) + bob_y
            frame.paste(art_resized, (ax, ay))

            # 2. Header bar (slides down smoothly in first 0.25s)
            hdr_p = ease_out_cubic(local_t / 0.25)
            hdr_y = int(-40 * (1.0 - hdr_p))
            frame.paste(header, (0, hdr_y), header)

            # 3. Top progress bar across full video
            prog_w = int(W * min(1.0, global_t / total_dur))
            if prog_w > 0:
                fdraw = ImageDraw.Draw(frame)
                fdraw.rectangle([0, 0, prog_w, 8], fill=accent_rgb)

            # 4. Badge card on upper-right (pops in at badge_t)
            if local_t >= badge_t:
                bp = ease_out_back((local_t - badge_t) / 0.30)
                paste_scaled_rgba(frame, badge, cx=1590, cy=270, scale=bp)

            # 5. Example callout card on lower-right (slides/pops in at example_t)
            if local_t >= example_t:
                ep = ease_out_back((local_t - example_t) / 0.32)
                slide_y = int(35 * (1.0 - ease_out_cubic((local_t - example_t) / 0.32)))
                paste_scaled_rgba(frame, example, cx=1590, cy=520 + slide_y, scale=ep)

            # 6. Synced Spanish subtitle pill at bottom
            active_pill = None
            for cp in cue_pills:
                if cp["start"] <= local_t <= cp["end"]:
                    active_pill = cp["img"]
                    break
            if active_pill is not None:
                px = (W - active_pill.width) // 2
                py = H - active_pill.height - 46
                frame.paste(active_pill, (px, py), active_pill)

            # 7. Crisp fade-to-white micro-transition on last 0.14s of scene
            if local_t > s_dur - 0.14 and sc_idx + 1 < len(scenes):
                alpha = min(1.0, (local_t - (s_dur - 0.14)) / 0.14)
                arr = np.array(frame, dtype=np.float32)
                arr = arr * (1.0 - alpha) + 255.0 * alpha
                proc.stdin.write(arr.astype(np.uint8).tobytes())
            else:
                proc.stdin.write(frame.tobytes())

            frames_written += 1

        elapsed = time.time() - t0_wall
        fps_eff = frames_written / max(0.01, elapsed)
        print(f"  [{sc_idx+1:02d}/{len(scenes)}] {sc['id']} done ({frames_written}/{total_frames} frames, {fps_eff:.1f} fps)")

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg exited with code {ret}")
    print(f"\nSUCCESS! Rendered {FINAL_VIDEO} in {time.time() - t0_wall:.1f}s")


if __name__ == "__main__":
    render()
