import asyncio
import json
import math
import os
import subprocess
import wave
from pathlib import Path
import numpy as np
import edge_tts

BASE_DIR = Path(r"c:\Projects\Repuestos\paint-explainer-sesgos")
SCRIPT_PATH = BASE_DIR / "script.json"
AUDIO_DIR = BASE_DIR / "assets" / "audio"
OUTPUT_DIR = BASE_DIR / "output"
SR = 44100


def write_wav(path: Path, samples: np.ndarray, sr: int = SR):
    """Write float32/float64 stereo or mono array (-1..1) to 16-bit PCM WAV."""
    samples = np.clip(samples, -1.0, 1.0)
    if samples.ndim == 1:
        samples = np.stack([samples, samples], axis=1)
    pcm = (samples * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def read_wav_stereo(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        n_channels = wf.getnchannels()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_channels == 1:
        data = np.stack([data, data], axis=1)
    else:
        data = data.reshape(-1, n_channels)[:, :2]
    return data


def make_sfx_pop() -> np.ndarray:
    dur = 0.14
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq = 280.0 + 620.0 * (1.0 - np.exp(-t * 32.0))
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 28.0) * np.minimum(1.0, t / 0.006)
    sig = 0.45 * np.sin(phase) * env
    return np.stack([sig, sig], axis=1)


def make_sfx_whoosh() -> np.ndarray:
    dur = 0.28
    n = int(SR * dur)
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 1, n).astype(np.float32)
    # Simple moving-average lowpass sweep for soft air whoosh
    kernel = np.hanning(35)
    kernel /= kernel.sum()
    smooth = np.convolve(noise, kernel, mode="same")
    t = np.linspace(0, 1, n, endpoint=False)
    env = np.sin(np.pi * t) ** 1.8
    sig = 0.25 * smooth * env
    return np.stack([sig, sig], axis=1)


def make_sfx_ding() -> np.ndarray:
    dur = 0.35
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    env = np.exp(-t * 11.0) * np.minimum(1.0, t / 0.005)
    sig = 0.28 * (0.7 * np.sin(2 * np.pi * 880 * t) + 0.3 * np.sin(2 * np.pi * 1318.5 * t)) * env
    return np.stack([sig, sig], axis=1)


def make_bg_music(total_seconds: float) -> np.ndarray:
    """Warm minimalist lo-fi electric piano chord progression for Paint Explainer vibe."""
    n_total = int(SR * total_seconds)
    out = np.zeros((n_total, 2), dtype=np.float32)

    # Chord progression in Hz (Cmaj7 -> Am7 -> Fmaj7 -> G6), each chord = 2.0s (8s loop)
    chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
    ]
    bass_notes = [130.81, 110.00, 87.31, 98.00]
    chord_dur = 2.0
    beat_dur = 0.5  # 120 BPM gentle pulse

    n_chords = int(math.ceil(total_seconds / chord_dur))
    for i in range(n_chords):
        start_s = i * chord_dur
        start_idx = int(start_s * SR)
        seg_len = min(int(chord_dur * SR), n_total - start_idx)
        if seg_len <= 0:
            break
        t = np.linspace(0, seg_len / SR, seg_len, endpoint=False)
        chord = chords[i % len(chords)]
        bass = bass_notes[i % len(bass_notes)]

        # Soft warm Rhodes-like tone (fundamental + gentle 2nd harmonic)
        env = np.minimum(1.0, t / 0.04) * np.exp(-t * 1.15)
        sig_l = np.zeros(seg_len, dtype=np.float32)
        sig_r = np.zeros(seg_len, dtype=np.float32)
        for j, f in enumerate(chord):
            tone = (0.75 * np.sin(2 * np.pi * f * t) + 0.18 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3.0))
            pan = 0.35 + 0.1 * j
            sig_l += tone * env * (1.0 - pan * 0.3)
            sig_r += tone * env * (0.7 + pan * 0.3)

        # Gentle bass root note
        b_env = np.minimum(1.0, t / 0.03) * np.exp(-t * 1.4)
        bass_sig = 0.55 * np.sin(2 * np.pi * bass * t) * b_env
        sig_l = (sig_l * 0.14 + bass_sig * 0.18)
        sig_r = (sig_r * 0.14 + bass_sig * 0.18)

        # Subtle soft marimba/pluck on off-beats
        for b in range(4):
            b_idx = int(b * beat_dur * SR)
            p_len = min(int(0.18 * SR), seg_len - b_idx)
            if p_len > 0 and b in (1, 3):
                pt = np.linspace(0, p_len / SR, p_len, endpoint=False)
                pf = chord[(b + i) % len(chord)] * 2.0
                p_env = np.minimum(1.0, pt / 0.008) * np.exp(-pt * 14.0)
                pluck = 0.06 * np.sin(2 * np.pi * pf * pt) * p_env
                sig_l[b_idx:b_idx + p_len] += pluck * 0.85
                sig_r[b_idx:b_idx + p_len] += pluck * 1.15

        out[start_idx:start_idx + seg_len, 0] += sig_l
        out[start_idx:start_idx + seg_len, 1] += sig_r

    # Fade in 1.5s, fade out 2.5s
    fade_in = min(int(1.5 * SR), n_total)
    fade_out = min(int(2.5 * SR), n_total)
    out[:fade_in] *= np.linspace(0.0, 1.0, fade_in)[:, None]
    out[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)[:, None]
    return out


async def synthesize_scene(scene: dict, voice: str, rate: str) -> dict:
    sid = scene["id"]
    mp3_path = AUDIO_DIR / f"{sid}.mp3"
    wav_path = AUDIO_DIR / f"{sid}.wav"

    communicate = edge_tts.Communicate(
        scene["narration"],
        voice=voice,
        rate=rate,
        boundary="WordBoundary",
    )

    words = []
    with open(mp3_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                words.append({
                    "text": chunk["text"],
                    "start": round(start_s, 3),
                    "end": round(start_s + dur_s, 3),
                })

    # Convert mp3 to 44.1kHz stereo WAV via ffmpeg
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(mp3_path),
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
            str(wav_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    samples = read_wav_stereo(wav_path)
    duration = len(samples) / SR

    # Group words into crisp 6-word subtitle chunks
    cues = []
    chunk_size = 7
    for idx in range(0, len(words), chunk_size):
        grp = words[idx:idx + chunk_size]
        if not grp:
            continue
        cues.append({
            "text": " ".join(w["text"] for w in grp),
            "start": grp[0]["start"],
            "end": grp[-1]["end"],
        })

    # Fallback if WordBoundary was empty
    if not cues:
        cues.append({"text": scene["narration"], "start": 0.0, "end": round(duration, 3)})

    return {
        "id": sid,
        "wav_path": str(wav_path),
        "narration_duration": round(duration, 3),
        "cues": cues,
    }


def mix_into(master: np.ndarray, clip: np.ndarray, start_s: float, gain: float = 1.0):
    idx = int(start_s * SR)
    if idx < 0:
        return
    end_idx = min(idx + len(clip), len(master))
    seg = end_idx - idx
    if seg > 0:
        master[idx:end_idx] += clip[:seg] * gain


async def main():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    data = json.loads(SCRIPT_PATH.read_text(encoding="utf-8"))
    voice = data["voice"]
    rate = data["rate"]

    print(f"Synthesizing {len(data['scenes'])} scenes with {voice} ({rate})...")
    results = []
    for scene in data["scenes"]:
        res = await synthesize_scene(scene, voice, rate)
        results.append(res)
        print(f"  {res['id']}: {res['narration_duration']:.2f}s ({len(res['cues'])} subtitle cues)")

    # Build timeline with crisp Paint Explainer pacing:
    # 0.55s title-pop lead-in before narration + 0.55s breath after narration
    lead_in = 0.55
    tail_pad = 0.55
    cursor = 0.0
    timeline = []

    for scene, res in zip(data["scenes"], results):
        scene_dur = round(lead_in + res["narration_duration"] + tail_pad, 3)
        timeline.append({
            "id": scene["id"],
            "chapter": scene["chapter"],
            "title": scene["title"],
            "badge": scene["badge"],
            "example": scene["example"],
            "accent_color": scene["accent_color"],
            "image_file": scene["image_file"],
            "start": round(cursor, 3),
            "duration": scene_dur,
            "narration_offset": lead_in,
            "narration_duration": res["narration_duration"],
            "wav_path": res["wav_path"],
            "cues": res["cues"],
        })
        cursor += scene_dur

    total_duration = round(cursor + 0.6, 3)
    print(f"\nTotal video duration: {total_duration:.2f}s ({total_duration/60:.2f} min)")

    # Generate SFX
    sfx_pop = make_sfx_pop()
    sfx_whoosh = make_sfx_whoosh()
    sfx_ding = make_sfx_ding()
    write_wav(AUDIO_DIR / "sfx_pop.wav", sfx_pop)
    write_wav(AUDIO_DIR / "sfx_whoosh.wav", sfx_whoosh)
    write_wav(AUDIO_DIR / "sfx_ding.wav", sfx_ding)

    # Generate background music bed
    print("Synthesizing background music bed...")
    bg_music = make_bg_music(total_duration)
    write_wav(AUDIO_DIR / "bg_music.wav", bg_music)

    # Master mix
    print("Mixing master audio track...")
    master = bg_music * 0.24  # Gentle background bed (~-18 to -21 dB relative to voice)

    for item in timeline:
        s_start = item["start"]
        s_dur = item["duration"]
        vo = read_wav_stereo(Path(item["wav_path"]))

        # Scene transition whoosh + title pop
        mix_into(master, sfx_whoosh, s_start + 0.02, gain=0.65)
        mix_into(master, sfx_pop, s_start + 0.14, gain=0.55)

        # Narration
        mix_into(master, vo, s_start + item["narration_offset"], gain=1.05)

        # Badge pop-in SFX at ~32% of scene
        mix_into(master, sfx_pop, s_start + s_dur * 0.32, gain=0.32)

        # Example callout ding at ~66% of scene
        mix_into(master, sfx_ding, s_start + s_dur * 0.66, gain=0.28)

    # Gentle soft limiter / peak normalization to -1.5 dBFS
    peak = float(np.max(np.abs(master)))
    if peak > 0.85:
        master = master * (0.85 / peak)

    master_wav = OUTPUT_DIR / "master_audio.wav"
    write_wav(master_wav, master)

    timeline_path = OUTPUT_DIR / "timeline.json"
    timeline_path.write_text(
        json.dumps(
            {
                "video_title": data["video_title"],
                "total_duration": total_duration,
                "scenes": timeline,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"Saved master audio: {master_wav}")
    print(f"Saved timeline: {timeline_path}")


if __name__ == "__main__":
    asyncio.run(main())
