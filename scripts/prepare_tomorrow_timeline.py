"""Prepare Kokoro TTS timeline for 'See You Tomorrow, Love' — default am_puck + seamless loop."""
import json, os, subprocess, wave
from pathlib import Path
from kokoro_onnx import Kokoro
import numpy as np

OUT_DIR = Path("storykit_build")
AUDIO_DIR = OUT_DIR / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
FPS, NUM_WORKERS = 24, 6

BEATS = [
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.07, "set": "house", "cam": "hook_loop_frame", "pad": 0.08,
     "text": "My girlfriend used to get genuinely angry whenever I said goodbye."},
    {"speaker": "rose", "voice": "af_bella", "speed": 1.06, "set": "house", "cam": "whip_rose_cu", "pad": 0.08,
     "text": "Just say see you tomorrow, idiot."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.06, "set": "house", "cam": "two_shot_porch", "pad": 0.08,
     "text": "Every evening I'd walk her home, and we'd spend twenty more minutes outside because neither of us wanted to leave."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.06, "set": "house", "cam": "dad_chair_cu", "pad": 0.08,
     "text": "Her dad eventually started bringing a chair outside just to wait for us."},
    {"speaker": "dad", "voice": "am_fenrir", "speed": 1.02, "set": "house", "cam": "dad_talk_cu", "pad": 0.08,
     "text": "Have you two finished yet?"},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.05, "set": "diner", "cam": "fly_diner", "pad": 0.08,
     "text": "Whenever we went out to eat, she'd say she wasn't hungry, then eat half my food."},
    {"speaker": "rose", "voice": "af_bella", "speed": 1.05, "set": "diner", "cam": "rose_diner_cu", "pad": 0.08,
     "text": "It tastes better when it's yours."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.05, "set": "house", "cam": "scarf_cu", "pad": 0.08,
     "text": "On my birthday she spent three weeks knitting me a scarf. One end was way longer than the other."},
    {"speaker": "rose", "voice": "af_bella", "speed": 1.04, "set": "house", "cam": "romantic_rose_cu", "pad": 0.08,
     "text": "You'll grow into it. Love you."},
    {"speaker": "aven", "voice": "am_puck", "speed": 1.02, "set": "house", "cam": "romantic_aven_cu", "pad": 0.14,
     "text": "Love you too. See you tomorrow."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 0.96, "set": "memorial", "cam": "memorial_push", "pad": 0.14,
     "text": "God, I miss her. At her funeral, her dad hugged me so tightly that I finally broke down."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 0.98, "set": "memorial", "cam": "loop_end_match", "pad": 0.00,
     "text": "It's been four years, and I'm still wearing that stupid scarf. See you tomorrow, love. I still remember how"},
]

kp = Path.home() / ".cache/kokoro"
kokoro = Kokoro(str(kp / "kokoro-v1.0.onnx"), str(kp / "voices-v1.0.bin"))
timeline, wav_parts, cur_frame, cur_t = [], [], 0, 0.0
for i, b in enumerate(BEATS):
    wav_path = AUDIO_DIR / f"beat_{i:02d}.wav"
    samples, sr = kokoro.create(b["text"], voice=b["voice"], speed=b["speed"], lang="en-us")
    samples = np.asarray(samples, dtype=np.float32)
    peak = float(np.max(np.abs(samples))) or 1.0
    samples = np.clip(samples / peak * 0.92, -1.0, 1.0)
    pad_s = float(b.get("pad", 0.08))
    full = np.concatenate([samples, np.zeros(int(sr * pad_s), dtype=np.float32)]) if pad_s > 0 else samples
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((full * 32767.0).astype(np.int16).tobytes())
    dur = len(full) / float(sr); n_frames = max(16, int(round(dur * FPS))); dur_a = n_frames / float(FPS)
    words = b["text"].split(); weights = [max(2, len(w.strip(".,!?—"))) for w in words]
    tot_w = float(sum(weights)); sp_d = len(samples) / float(sr); wt = cur_t; wlist = []
    for w, wl in zip(words, weights):
        wd = sp_d * (wl / tot_w); wlist.append({"w": w, "s": round(wt, 3), "e": round(wt + wd, 3)}); wt += wd
    e = dict(b)
    e.update({"index": i, "wav": str(wav_path), "start_frame": cur_frame, "end_frame": cur_frame + n_frames,
              "n_frames": n_frames, "start_t": round(cur_t, 3), "end_t": round(cur_t + dur_a, 3),
              "dur": round(dur_a, 3), "words": wlist})
    timeline.append(e); wav_parts.append(str(wav_path)); cur_frame += n_frames; cur_t += dur_a

cl = OUT_DIR / "wav_list.txt"
cl.write_text("\n".join(f"file '{os.path.abspath(p)}'" for p in wav_parts) + "\n")
subprocess.check_call(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(cl), "-c:a", "pcm_s16le", str(OUT_DIR / "voice_full.wav")])

def ass_ts(t): return f"{int(t//3600)}:{int((t%3600)//60):02d}:{t%60:05.2f}"
ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 720", "PlayResY: 1280", "WrapStyle: 0", "",
       "[V4+ Styles]", "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Main,DejaVu Sans,56,&H00FFFFFF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1",
       "Style: Hi,DejaVu Sans,60,&H00A8D8FF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1", "",
       "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for b in timeline:
    st = "Hi" if b["speaker"] in ("aven", "rose", "dad") else "Main"; ws = b["words"]
    for idx in range(0, len(ws), 2):
        ck = ws[idx:idx+2]
        ass.append(f"Dialogue: 0,{ass_ts(ck[0]['s'])},{ass_ts(ck[-1]['e'])},{st},,0,0,0,,{' '.join(x['w'] for x in ck).replace(',','').replace('—',' ')}")
(OUT_DIR / "captions.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
(OUT_DIR / "timeline.json").write_text(json.dumps({"fps": FPS, "width": 720, "height": 1280, "total_frames": cur_frame,
                                                     "total_dur": round(cur_t, 3), "num_workers": NUM_WORKERS, "beats": timeline}, indent=2), encoding="utf-8")
print(f"Prepared 'See You Tomorrow, Love': {len(timeline)} beats | {cur_frame} frames | {cur_t:.2f}s")
