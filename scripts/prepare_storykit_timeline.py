"""Prepare 'He Paid Her to Make My Crush Jealous' — default am_puck + seamless loop."""
import json, os, subprocess, wave
from pathlib import Path
from kokoro_onnx import Kokoro
import numpy as np

OUT_DIR = Path("storykit_build")
AUDIO_DIR = OUT_DIR / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
FPS, NUM_WORKERS = 24, 6

BEATS = [
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.09, "set": "locker_corridor", "cam": "hook_loop_frame", "pad": 0.08,
     "text": "my best friend bet me fifty bucks that my crush would get jealous if I stopped talking to her."},
    {"speaker": "ren", "voice": "am_fenrir", "speed": 1.09, "set": "locker_corridor", "cam": "whip_ren_dare", "pad": 0.08,
     "text": "Bro, trust me! Walk past Rose like she's invisible. Watch her lose her mind."},
    {"speaker": "aven", "voice": "am_puck", "speed": 1.07, "set": "locker_corridor", "cam": "ots_aven_doubt", "pad": 0.08,
     "text": "That's the dumbest plan you've ever had, Ren. What if she just ignores me back?"},
    {"speaker": "ren", "voice": "am_fenrir", "speed": 1.08, "set": "locker_corridor", "cam": "impact_ren_bet", "pad": 0.08,
     "text": "Fifty bucks says she talks to you before lunch. Deal?"},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.07, "set": "locker_corridor", "cam": "aven_walk_push", "pad": 0.08,
     "text": "So the next morning, I kept my eyes glued to the floor and walked straight past her."},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.06, "set": "locker_corridor", "cam": "dutch_rose_silent", "pad": 0.08,
     "text": "For three whole seconds, the entire hallway went dead silent."},
    {"speaker": "rose", "voice": "af_bella", "speed": 1.06, "set": "locker_corridor", "cam": "shout_rose_stop", "pad": 0.08,
     "text": "Hey, Aven! Are you seriously going to walk past me without saying good morning?"},
    {"speaker": "aven", "voice": "am_puck", "speed": 1.06, "set": "locker_corridor", "cam": "punch_aven_freeze", "pad": 0.08,
     "text": "Uh... sorry, Rose. I'm just... kind of in a rush."},
    {"speaker": "rose", "voice": "af_bella", "speed": 1.05, "set": "locker_corridor", "cam": "rose_twist_push", "pad": 0.08,
     "text": "Stop acting. Here — take this fifty bucks back."},
    {"speaker": "rose", "voice": "af_bella", "speed": 1.04, "set": "locker_corridor", "cam": "impact_rose_truth", "pad": 0.08,
     "text": "Ren tried paying me to make you jealous too. I told him I already liked you."},
    {"speaker": "ren", "voice": "am_fenrir", "speed": 1.10, "set": "locker_corridor", "cam": "whip_ren_caught", "pad": 0.05,
     "text": "Wait — you weren't supposed to tell him! Hey, I'm still down fifty bucks!"},
    {"speaker": "narrator", "voice": "am_puck", "speed": 1.08, "set": "locker_corridor", "cam": "loop_end_match", "pad": 0.00,
     "text": "I stared at Ren laughing behind me, realizing how"},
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
    dur = len(full) / float(sr); n_frames = max(14, int(round(dur * FPS))); dur_a = n_frames / float(FPS)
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
       "Style: Main,DejaVu Sans,58,&H00FFFFFF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1",
       "Style: Hi,DejaVu Sans,62,&H00A8D8FF,&H0000FFFF,&H00141418,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,40,40,175,1", "",
       "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for b in timeline:
    st = "Hi" if b["speaker"] in ("aven", "rose", "ren") else "Main"; ws = b["words"]
    for idx in range(0, len(ws), 2):
        ck = ws[idx:idx+2]
        ass.append(f"Dialogue: 0,{ass_ts(ck[0]['s'])},{ass_ts(ck[-1]['e'])},{st},,0,0,0,,{' '.join(x['w'] for x in ck).replace(',','').replace('—',' ')}")
(OUT_DIR / "captions.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
(OUT_DIR / "timeline.json").write_text(json.dumps({"fps": FPS, "width": 720, "height": 1280, "total_frames": cur_frame,
                                                     "total_dur": round(cur_t, 3), "num_workers": NUM_WORKERS, "beats": timeline}, indent=2), encoding="utf-8")
print(f"Prepared Bet Story: {len(timeline)} beats | {cur_frame} frames | {cur_t:.2f}s")
