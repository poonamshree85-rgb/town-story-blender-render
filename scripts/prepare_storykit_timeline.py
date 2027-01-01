"""Brand-new Aven Stories seamless-loop betrayal/twist story — default am_puck voice."""
import json, os, subprocess, wave
from pathlib import Path
from kokoro_onnx import Kokoro
import numpy as np

OUT_DIR = Path("storykit_build")
AUDIO_DIR = OUT_DIR / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

FPS = 24
NUM_WORKERS = 6

BEATS = [
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.10, "set": "locker_corridor", "cam": "hook_loop_frame", "pad": 0.08,
     "text": "my best friend begged me to ignore the note on locker two-oh-three."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.09, "set": "locker_corridor", "cam": "note_crash_zoom", "pad": 0.08,
     "text": "I didn't listen. Because it wasn't a love note. It just warned me not to trust Ren."},
    {"speaker": "ren", "voice": "am_fenrir", "speed": 1.10, "set": "locker_corridor", "cam": "whip_ren_sus", "pad": 0.08,
     "text": "Bro, tell me you didn't read what was taped to your locker."},
    {"speaker": "aven", "voice": "am_puck", "speed": 1.08, "set": "locker_corridor", "cam": "ots_aven_sus", "pad": 0.08,
     "text": "Why are you sweating, Ren? Who wrote that?"},
    {"speaker": "ren", "voice": "am_fenrir", "speed": 1.08, "set": "locker_corridor", "cam": "impact_ren_lie", "pad": 0.08,
     "text": "Nobody! Just some jealous kid. Throw it away and meet me outside Suzukaze Tea."},
    {"speaker": "rose", "voice": "af_bella", "speed": 1.07, "set": "locker_corridor", "cam": "dutch_rose_warn", "pad": 0.08,
     "text": "Wait, Aven! If you go there with him alone, you're walking right into his trap."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.07, "set": "suzukaze_street", "cam": "fly_arrive_tea", "pad": 0.08,
     "text": "I went anyway. And right outside Suzukaze Tea, Ren was holding white tulips waiting for Rose."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.06, "set": "suzukaze_street", "cam": "hands_flower_punch", "pad": 0.08,
     "text": "The exact flowers I told him I was buying for my crush."},
    {"speaker": "ren", "voice": "am_fenrir", "speed": 1.06, "set": "suzukaze_street", "cam": "whip_ren_smirk", "pad": 0.08,
     "text": "You never noticed? I wasn't helping you. I was keeping you out of my way."},
    {"speaker": "rose", "voice": "af_bella", "speed": 1.05, "set": "suzukaze_street", "cam": "dutch_rose_twist", "pad": 0.08,
     "text": "No! I'm the one who warned you. Ren swapped the real note before you woke up."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.05, "set": "suzukaze_street", "cam": "aven_realize_cu", "pad": 0.05,
     "text": "My stomach dropped. I finally realized the whole truth..."},
    # FINAL BEAT: 0.00s silence + match-cut camera straight back into Beat 0 Frame 1 for an INVISIBLE loop!
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.08, "set": "locker_corridor", "cam": "loop_end_match", "pad": 0.00,
     "text": "because I finally understood why"},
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
    dur = len(full) / float(sr)
    n_frames = max(14, int(round(dur * FPS)))
    dur_aligned = n_frames / float(FPS)
    words = b["text"].split()
    weights = [max(2, len(w.strip(".,!?—"))) for w in words]
    tot_w = float(sum(weights)); sp_d = len(samples) / float(sr); wt = cur_t; wlist = []
    for w, wl in zip(words, weights):
        wd = sp_d * (wl / tot_w)
        wlist.append({"w": w, "s": round(wt, 3), "e": round(wt + wd, 3)})
        wt += wd
    e = dict(b)
    e.update({"index": i, "wav": str(wav_path), "start_frame": cur_frame, "end_frame": cur_frame + n_frames,
              "n_frames": n_frames, "start_t": round(cur_t, 3), "end_t": round(cur_t + dur_aligned, 3),
              "dur": round(dur_aligned, 3), "words": wlist})
    timeline.append(e); wav_parts.append(str(wav_path))
    cur_frame += n_frames; cur_t += dur_aligned

cl = OUT_DIR / "wav_list.txt"
cl.write_text("\n".join(f"file '{os.path.abspath(p)}'" for p in wav_parts) + "\n")
subprocess.check_call(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(cl), "-c:a", "pcm_s16le", str(OUT_DIR / "voice_full.wav")])

def ass_ts(t):
    return f"{int(t//3600)}:{int((t%3600)//60):02d}:{t%60:05.2f}"

ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 720", "PlayResY: 1280", "WrapStyle: 0", "",
       "[V4+ Styles]", "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: Main,DejaVu Sans,58,&H00FFFFFF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1",
       "Style: Hi,DejaVu Sans,62,&H00A8D8FF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1", "",
       "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for b in timeline:
    st = "Hi" if b["speaker"] in ("aven", "rose", "ren") else "Main"
    ws = b["words"]
    for idx in range(0, len(ws), 2):
        ck = ws[idx:idx+2]
        ass.append(f"Dialogue: 0,{ass_ts(ck[0]['s'])},{ass_ts(ck[-1]['e'])},{st},,0,0,0,,{' '.join(x['w'] for x in ck).replace(',','').replace('—',' ')}")
(OUT_DIR / "captions.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
(OUT_DIR / "timeline.json").write_text(json.dumps({"fps": FPS, "width": 720, "height": 1280, "total_frames": cur_frame,
                                                     "total_dur": round(cur_t, 3), "num_workers": NUM_WORKERS, "beats": timeline}, indent=2), encoding="utf-8")
print(f"Prepared Seamless-Loop Story: {len(timeline)} beats | {cur_frame} frames | {cur_t:.2f}s")
