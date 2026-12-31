"""Prepare multi-speaker & emotion-matched mono 24kHz reference WAVs + faster-whisper transcripts.

Sources in work/:
  - source_story.mp3  -> narrator (calm), narrator_sad, narrator_excited, girl (sweet), girl_playful
  - boy2_source.mp3   -> boy2 (extra boy extracted from My Best Friend Loves My Crush video!)
"""
import os
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

ROOT = Path(".").resolve()


def to_mono_24k(src: Path, dst: Path, start: float | None = None, end: float | None = None) -> None:
    cmd = ["ffmpeg", "-y", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(src)]
    if end is not None and start is not None:
        cmd += ["-t", f"{max(0.5, end - start):.3f}"]
    elif end is not None:
        cmd += ["-t", f"{end:.3f}"]
    cmd += [
        "-ac", "1", "-ar", "24000",
        "-af", "highpass=f=70,loudnorm=I=-18:TP=-1.5:LRA=11",
        "-c:a", "pcm_s16le", str(dst),
    ]
    subprocess.check_call(cmd)


def load_audio_16k(wav_path: Path) -> np.ndarray:
    tmp16 = ROOT / "_tmp_16k.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(tmp16),
    ])
    y, _ = sf.read(str(tmp16), dtype="float32")
    tmp16.unlink(missing_ok=True)
    return y.mean(axis=1) if y.ndim > 1 else y


def estimate_f0_median(wav_path: Path) -> float:
    y, sr = sf.read(str(wav_path))
    if y.ndim > 1:
        y = y.mean(axis=1)
    y = y.astype(np.float32)
    win, hop = int(sr * 0.04), int(sr * 0.02)
    min_lag, max_lag = int(sr / 380), int(sr / 75)
    f0s = []
    rms_all = np.sqrt(np.mean(y * y)) + 1e-8
    for i in range(0, len(y) - win, hop):
        frame = y[i:i + win]
        if np.sqrt(np.mean(frame * frame)) < rms_all * 0.45:
            continue
        frame = frame - frame.mean()
        ac = np.correlate(frame, frame, mode="full")[win - 1:]
        if ac[0] <= 1e-8:
            continue
        seg = ac[min_lag:max_lag]
        if len(seg) == 0:
            continue
        peak_idx = int(np.argmax(seg))
        if seg[peak_idx] / ac[0] > 0.35:
            f0s.append(sr / float(peak_idx + min_lag))
    return float(np.median(f0s)) if f0s else 0.0


def transcribe_file(model: WhisperModel, wav_path: Path) -> str:
    segs, _ = model.transcribe(load_audio_16k(wav_path), beam_size=5, vad_filter=True)
    return " ".join(s.text.strip() for s in segs if s.text.strip()).strip()


def extract_boy2_from_source(model: WhisperModel, src_mp3: Path, out_wav: Path, transcript_out: Path):
    combo_wav = ROOT / "_boy2_24k.wav"
    to_mono_24k(src_mp3, combo_wav)
    segs, _ = model.transcribe(load_audio_16k(combo_wav), beam_size=5, vad_filter=True)
    y, sr = sf.read(str(combo_wav))
    seg_list, lines = [], []
    tmp = ROOT / "_tmp_seg2.wav"
    for s in segs:
        txt = s.text.strip()
        if not txt:
            continue
        dur = s.end - s.start
        a, b = max(0, int(s.start * sr)), min(len(y), int(s.end * sr))
        if b - a < int(0.8 * sr):
            continue
        sf.write(str(tmp), y[a:b], sr)
        f0 = estimate_f0_median(tmp)
        seg_list.append({"start": s.start, "end": s.end, "dur": dur, "f0": f0, "text": txt})
        lines.append(f"[{s.start:6.2f}s - {s.end:6.2f}s | {f0:5.1f} Hz] {txt}")
    tmp.unlink(missing_ok=True)
    transcript_out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    b_env = os.environ.get("BOY2_RANGE", "").strip()
    if b_env and "," in b_env:
        st, en = [float(x.strip()) for x in b_env.split(",", 1)]
    else:
        # Pick the cleanest 2.8-8.0s male/boy line (95-190 Hz preferred, well-separated from girl!)
        candidates = [s for s in seg_list if 95 <= s["f0"] <= 190 and 2.8 <= s["dur"] <= 8.5]
        if not candidates:
            candidates = [s for s in seg_list if s["f0"] >= 75 and s["dur"] >= 2.0]
        # Prefer the lowest clear voice near bottom 25% (cleanest male dialogue, avoiding intro noise)
        candidates.sort(key=lambda s: (s["f0"], -s["dur"]))
        pick = candidates[max(0, len(candidates) // 5)]
        st, en = pick["start"], min(pick["end"], pick["start"] + 7.5)
    print(f"Slicing boy2 ref: {st:.2f}s -> {en:.2f}s")
    to_mono_24k(src_mp3, out_wav, st, en)
    combo_wav.unlink(missing_ok=True)


def main() -> None:
    model_name = os.environ.get("WHISPER_MODEL", "base.en")
    print(f"Loading faster-whisper model: {model_name}")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")

    src1 = ROOT / "source_story.mp3"
    # Hand-verified clean emotional clips from source_story.mp3 full_transcript.txt
    clips = {
        "narrator":         (src1, 20.16, 23.60),  # 173.9 Hz calm boy narrator
        "narrator_sad":     (src1, 59.44, 63.28),  # 169.0 Hz soft emotional/sad
        "narrator_excited": (src1, 36.72, 40.16),  # 235.3 Hz shocked/excited
        "girl":             (src1, 69.36, 72.48),  # 227.5 Hz sweet/warm girl
        "girl_playful":     (src1, 82.59, 84.51),  # 266.7 Hz playful/teasing girl
    }
    for spk, (src, st, en) in clips.items():
        if src.exists():
            wav_p = ROOT / f"clean_{spk}.wav"
            to_mono_24k(src, wav_p, st, en)
            txt = transcribe_file(model, wav_p)
            (ROOT / f"{spk}_ref.txt").write_text(txt + "\n", encoding="utf-8")
            print(f"{spk:17s}: {estimate_f0_median(wav_p):5.1f} Hz | '{txt}'")

    src2 = ROOT / "boy2_source.mp3"
    if src2.exists():
        wav_p = ROOT / "clean_boy2.wav"
        extract_boy2_from_source(model, src2, wav_p, ROOT / "boy2_full_transcript.txt")
        txt = transcribe_file(model, wav_p)
        (ROOT / "boy2_ref.txt").write_text(txt + "\n", encoding="utf-8")
        print(f"{'boy2':17s}: {estimate_f0_median(wav_p):5.1f} Hz | '{txt}'")


if __name__ == "__main__":
    main()
