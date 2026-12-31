"""Prepare Kokoro TTS audio (default am_puck voice), exact 24fps beat timeline, and ASS captions."""
import json
import os
import subprocess
import wave
from pathlib import Path
from kokoro_onnx import Kokoro
import numpy as np

OUT_DIR = Path("storykit_build")
AUDIO_DIR = OUT_DIR / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

FPS = 24
NUM_WORKERS = 6

# Default native story voice: am_puck (speed 1.06) — exact match to story-45s-render.yml!
BEATS = [
    {
        "speaker": "narrator", "voice": "am_puck", "speed": 1.06,
        "set": "locker_corridor", "cam": "push_wide",
        "text": "One afternoon in the school locker corridor, I spotted a pink note taped right onto locker two-oh-three.",
    },
    {
        "speaker": "narrator", "voice": "am_puck", "speed": 1.04,
        "set": "locker_corridor", "cam": "note_reveal",
        "text": "It read: Meet me outside Suzukaze Tea after school today. I have something important to tell you. Signed, R.",
    },
    {
        "speaker": "ren", "voice": "am_puck", "speed": 1.06,
        "set": "locker_corridor", "cam": "ren_cu",
        "text": "I stared at it with a stupid smile. I'd had a crush on Rose all year.",
    },
    {
        "speaker": "aven", "voice": "am_fenrir", "speed": 1.06,
        "set": "locker_corridor", "cam": "whip_aven_cu",
        "text": "Yo Ren! Going to Suzukaze Tea too? Come on, I'll walk that way with you.",
    },
    {
        "speaker": "narrator", "voice": "am_puck", "speed": 1.06,
        "set": "locker_corridor", "cam": "ots_ren_cu",
        "text": "So both of us went. I never thought to ask why Aven looked so nervous.",
    },
    {
        "speaker": "narrator", "voice": "am_puck", "speed": 1.03,
        "set": "suzukaze_street", "cam": "tea_arrive_wide",
        "text": "When I reached Suzukaze Tea after school, my heart completely stopped.",
    },
    {
        "speaker": "narrator", "voice": "am_puck", "speed": 1.00,
        "set": "suzukaze_street", "cam": "couple_reveal",
        "text": "Aven and Rose were already there waiting for each other.",
    },
    {
        "speaker": "narrator", "voice": "am_puck", "speed": 0.98,
        "set": "suzukaze_street", "cam": "hands_flower_cu",
        "text": "Their hands were held together around a bouquet of white flowers.",
    },
    {
        "speaker": "rose", "voice": "af_bella", "speed": 1.02,
        "set": "suzukaze_street", "cam": "rose_happy_cu",
        "text": "Aven, thank you for coming! I was so scared you wouldn't read my note.",
    },
    {
        "speaker": "aven", "voice": "am_fenrir", "speed": 1.00,
        "set": "suzukaze_street", "cam": "aven_smile_cu",
        "text": "I'm just glad it was meant for me, Rose.",
    },
    {
        "speaker": "narrator", "voice": "am_puck", "speed": 0.96,
        "set": "suzukaze_street", "cam": "ren_cry_cu",
        "text": "The girl I loved had never written that note for me.",
    },
    {
        "speaker": "narrator", "voice": "am_puck", "speed": 0.95,
        "set": "suzukaze_street", "cam": "ending_walk_away",
        "text": "Before either of them could see me, I turned around and walked home crying.",
    },
]

kp = Path.home() / ".cache/kokoro"
kokoro = Kokoro(str(kp / "kokoro-v1.0.onnx"), str(kp / "voices-v1.0.bin"))

timeline = []
cur_frame = 0
cur_t = 0.0
wav_parts = []

for i, b in enumerate(BEATS):
    wav_path = AUDIO_DIR / f"beat_{i:02d}.wav"
    samples, sr = kokoro.create(b["text"], voice=b["voice"], speed=b["speed"], lang="en-us")
    samples = np.asarray(samples, dtype=np.float32)
    peak = float(np.max(np.abs(samples))) or 1.0
    samples = np.clip(samples / peak * 0.92, -1.0, 1.0)
    pad = np.zeros(int(sr * 0.22), dtype=np.float32)
    full = np.concatenate([samples, pad])
    pcm = (full * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    dur = len(full) / float(sr)
    n_frames = max(18, int(round(dur * FPS)))
    dur_aligned = n_frames / float(FPS)

    words = b["text"].split()
    weights = [max(2, len(w.strip(".,!?—"))) for w in words]
    tot_w = float(sum(weights))
    speech_dur = len(samples) / float(sr)
    wt = cur_t
    word_entries = []
    for w, wt_len in zip(words, weights):
        wd = speech_dur * (wt_len / tot_w)
        word_entries.append({"w": w, "s": round(wt, 3), "e": round(wt + wd, 3)})
        wt += wd

    entry = dict(b)
    entry.update({
        "index": i,
        "wav": str(wav_path),
        "start_frame": cur_frame,
        "end_frame": cur_frame + n_frames,
        "n_frames": n_frames,
        "start_t": round(cur_t, 3),
        "end_t": round(cur_t + dur_aligned, 3),
        "dur": round(dur_aligned, 3),
        "words": word_entries,
    })
    timeline.append(entry)
    wav_parts.append(str(wav_path))
    cur_frame += n_frames
    cur_t += dur_aligned
    print(f"Beat {i:02d} [{b['speaker']:8s}/{b['voice']}] {dur_aligned:.2f}s ({n_frames}f) | {b['cam']}")

concat_list = OUT_DIR / "wav_list.txt"
with open(concat_list, "w") as f:
    for p in wav_parts:
        f.write(f"file '{os.path.abspath(p)}'\n")
full_wav = OUT_DIR / "voice_full.wav"
subprocess.check_call([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
    "-c:a", "pcm_s16le", str(full_wav)
])

def ass_ts(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

ass_lines = [
    "[Script Info]",
    "ScriptType: v4.00+",
    "PlayResX: 720",
    "PlayResY: 1280",
    "WrapStyle: 0",
    "",
    "[V4+ Styles]",
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    "Style: Main,DejaVu Sans,58,&H00FFFFFF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1",
    "Style: Hi,DejaVu Sans,62,&H008CE6FF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1",
    "",
    "[Events]",
    "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
]

for b in timeline:
    style = "Hi" if b["speaker"] in ("aven", "rose", "ren") else "Main"
    words = b["words"]
    for idx in range(0, len(words), 2):
        chunk = words[idx:idx + 2]
        txt = " ".join(x["w"] for x in chunk).replace(",", "").replace("—", " ")
        ass_lines.append(f"Dialogue: 0,{ass_ts(chunk[0]['s'])},{ass_ts(chunk[-1]['e'])},{style},,0,0,0,,{txt}")

with open(OUT_DIR / "captions.ass", "w", encoding="utf-8") as f:
    f.write("\n".join(ass_lines) + "\n")

meta = {
    "fps": FPS,
    "width": 720,
    "height": 1280,
    "total_frames": cur_frame,
    "total_dur": round(cur_t, 3),
    "num_workers": NUM_WORKERS,
    "beats": timeline,
}
with open(OUT_DIR / "timeline.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2)
print(f"Prepared {len(timeline)} beats | {cur_frame} frames | {cur_t:.2f}s total")
