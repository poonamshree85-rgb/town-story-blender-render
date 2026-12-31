"""Prepare clean mono 24kHz reference WAVs and faster-whisper transcripts for multi-speaker F5-TTS cloning.

Modes:
1. If narrator.(wav|mp3) and girl.(wav|mp3) exist in the workspace root, convert both to
   clean_narrator.wav and clean_girl.wav (mono 24kHz) and transcribe with faster-whisper.
2. Otherwise, if source_story.(mp3|wav) exists, transcribe the full file with faster-whisper
   and automatically pick the cleanest ~6-10s segment for [narrator] (lower median F0 pitch)
   and the cleanest ~5-9s segment for [girl] (higher median F0 pitch). Optional explicit
   timestamps can be passed via NARRATOR_RANGE="start,end" and GIRL_RANGE="start,end".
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
        "-ac", "1",
        "-ar", "24000",
        "-af", "highpass=f=70,loudnorm=I=-18:TP=-1.5:LRA=11",
        "-c:a", "pcm_s16le",
        str(dst),
    ]
    subprocess.check_call(cmd)


def estimate_f0_median(wav_path: Path) -> float:
    """Simple autocorrelation pitch estimate (Hz) over voiced frames — zero extra deps."""
    y, sr = sf.read(str(wav_path))
    if y.ndim > 1:
        y = y.mean(axis=1)
    y = y.astype(np.float32)
    win = int(sr * 0.04)
    hop = int(sr * 0.02)
    min_lag = int(sr / 380)  # ~380 Hz max
    max_lag = int(sr / 75)   # ~75 Hz min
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


def find_speaker_file(stem: str) -> Path | None:
    for ext in (".wav", ".mp3", ".m4a", ".flac"):
        p = ROOT / f"{stem}{ext}"
        if p.exists():
            return p
    return None


def parse_range(env_val: str | None):
    if not env_val:
        return None
    parts = [p.strip() for p in env_val.split(",")]
    if len(parts) == 2:
        return (float(parts[0]), float(parts[1]))
    return None



def load_audio_16k(wav_path: Path) -> np.ndarray:
    """Load WAV via ffmpeg/soundfile as 16kHz mono float32 numpy array (bypasses PyAV mismatch)."""
    tmp16 = ROOT / "_tmp_16k.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(tmp16),
    ])
    y, _ = sf.read(str(tmp16), dtype="float32")
    tmp16.unlink(missing_ok=True)
    if y.ndim > 1:
        y = y.mean(axis=1)
    return y


def transcribe_file(model: WhisperModel, wav_path: Path) -> str:
    segments, _ = model.transcribe(load_audio_16k(wav_path), beam_size=5, vad_filter=True)
    return " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()


def main() -> None:
    model_name = os.environ.get("WHISPER_MODEL", "base.en")
    print(f"Loading faster-whisper model: {model_name}")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")

    narr_src = find_speaker_file("narrator")
    girl_src = find_speaker_file("girl")

    if narr_src and girl_src:
        print(f"Found direct speaker files: {narr_src.name}, {girl_src.name}")
        to_mono_24k(narr_src, ROOT / "clean_narrator.wav")
        to_mono_24k(girl_src, ROOT / "clean_girl.wav")
    else:
        combo = find_speaker_file("source_story")
        if not combo:
            raise FileNotFoundError("Expected narrator.(wav|mp3) & girl.(wav|mp3), or source_story.(mp3|wav)")
        print(f"No separate speaker files; analyzing combined source: {combo.name}")
        combo_wav = ROOT / "_source_24k.wav"
        to_mono_24k(combo, combo_wav)

        # Full timestamped transcription
        segs, _ = model.transcribe(load_audio_16k(combo_wav), beam_size=5, vad_filter=True)
        seg_list = []
        y, sr = sf.read(str(combo_wav))
        lines = []
        for s in segs:
            txt = s.text.strip()
            if not txt:
                continue
            dur = s.end - s.start
            seg_wav = ROOT / "_tmp_seg.wav"
            a, b = max(0, int(s.start * sr)), min(len(y), int(s.end * sr))
            if b - a < int(0.8 * sr):
                continue
            sf.write(str(seg_wav), y[a:b], sr)
            f0 = estimate_f0_median(seg_wav)
            seg_list.append({"start": s.start, "end": s.end, "dur": dur, "f0": f0, "text": txt})
            lines.append(f"[{s.start:6.2f}s - {s.end:6.2f}s | {f0:5.1f} Hz] {txt}")
        if (ROOT / "_tmp_seg.wav").exists():
            (ROOT / "_tmp_seg.wav").unlink()
        (ROOT / "full_transcript.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Saved full_transcript.txt ({len(seg_list)} segments)")

        n_rng = parse_range(os.environ.get("NARRATOR_RANGE"))
        g_rng = parse_range(os.environ.get("GIRL_RANGE"))

        if not n_rng or not g_rng:
            # Prefer clean 3.5-9.5s segments with valid pitch estimates
            candidates = [s for s in seg_list if s["f0"] >= 75 and 3.0 <= s["dur"] <= 10.5]
            if len(candidates) < 2:
                candidates = [s for s in seg_list if s["f0"] >= 75 and s["dur"] >= 1.8]
            candidates.sort(key=lambda s: s["f0"])
            if not n_rng:
                # Pick a low-F0 narrator clip near the bottom quartile (avoid extreme glitches)
                narr_pick = candidates[max(0, len(candidates) // 8)]
                n_rng = (narr_pick["start"], min(narr_pick["end"], narr_pick["start"] + 9.0))
            if not g_rng:
                # Pick a high-F0 girl clip near the upper quartile
                girl_pick = candidates[min(len(candidates) - 1, (len(candidates) * 7) // 8)]
                g_rng = (girl_pick["start"], min(girl_pick["end"], girl_pick["start"] + 9.0))

        print(f"Slicing narrator ref: {n_rng[0]:.2f}s -> {n_rng[1]:.2f}s")
        print(f"Slicing girl ref:     {g_rng[0]:.2f}s -> {g_rng[1]:.2f}s")
        to_mono_24k(combo, ROOT / "clean_narrator.wav", n_rng[0], n_rng[1])
        to_mono_24k(combo, ROOT / "clean_girl.wav", g_rng[0], g_rng[1])
        combo_wav.unlink(missing_ok=True)

    for speaker in ("narrator", "girl"):
        wav_p = ROOT / f"clean_{speaker}.wav"
        txt_p = ROOT / f"{speaker}_ref.txt"
        transcript = transcribe_file(model, wav_p)
        txt_p.write_text(transcript + "\n", encoding="utf-8")
        f0 = estimate_f0_median(wav_p)
        print(f"{speaker}: {wav_p.name} ({f0:.1f} Hz median F0) -> '{transcript}'")


if __name__ == "__main__":
    main()
