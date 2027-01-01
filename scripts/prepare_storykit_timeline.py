"""Prepare Kokoro TTS audio (am_michael voice for Itz_Apoorvv), 24fps timeline & ASS captions."""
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

# Sweet school crush love story — distinct am_michael voice for Itz_Apoorvv!
BEATS = [
    {
        "speaker": "narrator", "voice": "am_michael", "speed": 1.05,
        "set": "locker_corridor", "cam": "hook_crash_wide",
        "text": "My crush didn't even know I existed... until she accidentally taped a love note to my locker.",
    },
    {
        "speaker": "narrator", "voice": "am_michael", "speed": 1.03,
        "set": "locker_corridor", "cam": "note_crash_zoom",
        "text": "Meet me outside Suzukaze Tea after school today. I have something important to tell you. Signed, R.",
    },
    {
        "speaker": "ren", "voice": "am_fenrir", "speed": 1.08,
        "set": "locker_corridor", "cam": "whip_ren_tease",
        "text": "Bro, no way! Rose literally left her handwriting all over that pink paper!",
    },
    {
        "speaker": "aven", "voice": "am_michael", "speed": 1.04,
        "set": "locker_corridor", "cam": "ots_aven_blush",
        "text": "Stop yelling! What if she actually meant to put it on someone else's locker?",
    },
    {
        "speaker": "rose", "voice": "af_bella", "speed": 1.05,
        "set": "locker_corridor", "cam": "dutch_rose_peek",
        "text": "Hey... um... don't forget to actually read the whole note before after school, okay?",
    },
    {
        "speaker": "narrator", "voice": "am_michael", "speed": 1.02,
        "set": "suzukaze_street", "cam": "fly_arrive_tea",
        "text": "So at golden hour, I waited outside Suzukaze Tea holding a bouquet of white tulips.",
    },
    {
        "speaker": "rose", "voice": "af_bella", "speed": 1.02,
        "set": "suzukaze_street", "cam": "impact_rose_arrive",
        "text": "You actually brought flowers? I thought I was going to embarrass myself alone.",
    },
    {
        "speaker": "aven", "voice": "am_michael", "speed": 1.00,
        "set": "suzukaze_street", "cam": "romantic_aven_cu",
        "text": "White tulips are your favorite, right? Wait... how did I know you didn't mean someone else?",
    },
    {
        "speaker": "rose", "voice": "af_bella", "speed": 0.98,
        "set": "suzukaze_street", "cam": "romantic_rose_confess",
        "text": "Because I checked the locker number three times. I've had a crush on you all year.",
    },
    {
        "speaker": "narrator", "voice": "am_michael", "speed": 1.00,
        "set": "suzukaze_street", "cam": "hands_flower_punch",
        "text": "When her hand brushed mine around those flowers, I completely forgot how to speak.",
    },
    {
        "speaker": "ren", "voice": "am_fenrir", "speed": 1.08,
        "set": "suzukaze_street", "cam": "whip_ren_spy",
        "text": "Finally!! Took you two long enough! I'm buying the celebratory tea!",
    },
    {
        "speaker": "narrator", "voice": "am_michael", "speed": 0.98,
        "set": "suzukaze_street", "cam": "ending_high_pull",
        "text": "Best mistake that ever happened to me. Comment part two if you want our first date.",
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
    "Style: Hi,DejaVu Sans,62,&H00A8D8FF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1",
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
