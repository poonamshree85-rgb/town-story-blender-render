"""Prepare Kokoro TTS audio, exact 24fps beat timeline, and word-timed captions."""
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

# Canonical "The Wrong Locker Note" — tight, crisp, romantic 12-beat script (~42–48s)
# Sets: locker_corridor (beats 0..8) -> suzukaze_street (beats 9..11)
# Camera styles directly mirror story-kit/bounce/camera/shots.py!
BEATS = [
    {
        "speaker": "narrator", "voice": "af_heart", "speed": 1.05,
        "set": "locker_corridor", "cam": "push_wide", "target": "locker_and_aven",
        "text": "Monday morning in the school locker corridor. Aven opened locker two-oh-three and froze.",
    },
    {
        "speaker": "narrator", "voice": "af_heart", "speed": 1.02,
        "set": "locker_corridor", "cam": "note_reveal", "target": "note",
        "text": "Taped right across the door was a pink note: Meet me outside Suzukaze Tea after school today. Signed, R.",
    },
    {
        "speaker": "aven", "voice": "am_fenrir", "speed": 1.02,
        "set": "locker_corridor", "cam": "speaker_cu", "target": "aven", "move": "punch",
        "text": "Wait... R? Did Rose actually tape a love note to my locker?",
    },
    {
        "speaker": "ren", "voice": "am_michael", "speed": 1.08,
        "set": "locker_corridor", "cam": "whip_cu", "target": "ren", "move": "push",
        "text": "Yo Aven! Why are you staring at locker two-oh-three like it just proposed?",
    },
    {
        "speaker": "aven", "voice": "am_fenrir", "speed": 1.06,
        "set": "locker_corridor", "cam": "ots_cu", "target": "aven", "over": "ren",
        "text": "Bro, keep your voice down! I think Rose asked me out after school!",
    },
    {
        "speaker": "ren", "voice": "am_michael", "speed": 1.05,
        "set": "locker_corridor", "cam": "whip_cu", "target": "ren", "move": "pull",
        "text": "Hold on... check the number. Locker two-oh-two is right next to yours.",
    },
    {
        "speaker": "rose", "voice": "af_bella", "speed": 1.04,
        "set": "locker_corridor", "cam": "embarrassed_cu", "target": "rose", "move": "shout",
        "text": "Wait—! I taped it in a rush before the bell rang! I got the wrong locker!",
    },
    {
        "speaker": "aven", "voice": "am_fenrir", "speed": 0.98,
        "set": "locker_corridor", "cam": "romantic_cu", "target": "aven", "move": "push",
        "text": "Oh... so it wasn't meant for me?",
    },
    {
        "speaker": "rose", "voice": "af_bella", "speed": 1.04,
        "set": "locker_corridor", "cam": "romantic_cu", "target": "rose", "move": "push",
        "text": "No, it WAS for you, Aven! I mixed up my locker with yours!",
    },
    {
        "speaker": "narrator", "voice": "af_heart", "speed": 1.04,
        "set": "suzukaze_street", "cam": "push_wide", "target": "two_shot",
        "text": "After school, Aven waited outside Suzukaze Tea, still holding the folded pink note.",
    },
    {
        "speaker": "rose", "voice": "af_bella", "speed": 1.00,
        "set": "suzukaze_street", "cam": "romantic_cu", "target": "rose", "move": "push",
        "text": "Next time I'll check the locker number... and just hand it to you directly.",
    },
    {
        "speaker": "aven", "voice": "am_fenrir", "speed": 1.00,
        "set": "suzukaze_street", "cam": "pull_two_shot", "target": "two_shot",
        "text": "The wrong locker brought me to the exact right place. Ready for tea, Rose?",
    },
]

# Override via STORY_BEATS_JSON env if provided
if os.environ.get("STORY_BEATS_JSON"):
    BEATS = json.loads(os.environ["STORY_BEATS_JSON"])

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
    # Trim leading/trailing silence lightly & add crisp 0.22s beat pause
    peak = float(np.max(np.abs(samples))) or 1.0
    samples = np.clip(samples / peak * 0.90, -1.0, 1.0)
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

    # Word-level timing (proportional by character length + pause)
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
    print(f"Beat {i:02d} [{b['speaker']:8s}] {dur_aligned:.2f}s ({n_frames}f) | {b['set']} | {b['cam']}")

# Concatenate full audio track with ffmpeg for exact sync
concat_list = OUT_DIR / "wav_list.txt"
with open(concat_list, "w") as f:
    for p in wav_parts:
        f.write(f"file '{os.path.abspath(p)}'\n")
full_wav = OUT_DIR / "voice_full.wav"
subprocess.check_call([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
    "-c:a", "pcm_s16le", str(full_wav)
])

# Build ASS subtitle file (crisp bold anime captions in lower-third — never blocking faces or the note!)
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
    # Group 2-word punchy captions with highlight on active speaker
    style = "Hi" if b["speaker"] in ("aven", "rose", "ren") else "Main"
    words = b["words"]
    for idx in range(0, len(words), 2):
        chunk = words[idx:idx + 2]
        st = chunk[0]["s"]
        en = chunk[-1]["e"]
        txt = " ".join(x["w"] for x in chunk).replace(",", "").replace("—", " ")
        ass_lines.append(f"Dialogue: 0,{ass_ts(st)},{ass_ts(en)},{style},,0,0,0,,{txt}")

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
