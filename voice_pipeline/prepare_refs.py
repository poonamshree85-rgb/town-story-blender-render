"""High-fidelity multi-segment mono 24kHz reference builder + faster-whisper transcriber."""
import os
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
from pydub import AudioSegment

ROOT = Path(".").resolve()


def slice_to_24k(src: Path, start: float, end: float, dst: Path) -> None:
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{start:.3f}", "-i", str(src),
        "-t", f"{max(0.5, end - start):.3f}",
        "-ac", "1", "-ar", "24000",
        "-af", "highpass=f=70,loudnorm=I=-18:TP=-1.5:LRA=11",
        "-c:a", "pcm_s16le", str(dst),
    ])


def build_combined_ref(src: Path, ranges: list[tuple[float, float]], out_wav: Path, gap_ms: int = 180) -> None:
    combined = AudioSegment.empty()
    gap = AudioSegment.silent(duration=gap_ms, frame_rate=24000)
    tmp = ROOT / "_slice_tmp.wav"
    for i, (st, en) in enumerate(ranges):
        slice_to_24k(src, st, en, tmp)
        seg = AudioSegment.from_wav(str(tmp)).set_frame_rate(24000).set_channels(1)
        if i > 0:
            combined += gap
        combined += seg
    tmp.unlink(missing_ok=True)
    combined.export(str(out_wav), format="wav")


def load_audio_16k(wav_path: Path) -> np.ndarray:
    tmp16 = ROOT / "_tmp_16k.wav"
    subprocess.check_call([
        "ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(tmp16),
    ])
    y, _ = sf.read(str(tmp16), dtype="float32")
    tmp16.unlink(missing_ok=True)
    return y.mean(axis=1) if y.ndim > 1 else y


def transcribe_file(model: WhisperModel, wav_path: Path) -> str:
    segs, _ = model.transcribe(load_audio_16k(wav_path), beam_size=5, vad_filter=True)
    return " ".join(s.text.strip() for s in segs if s.text.strip()).strip()


def main() -> None:
    model_name = os.environ.get("WHISPER_MODEL", "base.en")
    print(f"Loading faster-whisper model: {model_name}")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")

    src1 = ROOT / "source_story.mp3"
    src2 = ROOT / "boy2_source.mp3"

    # High-fidelity 5-7s pure single-speaker refs (no rushed tiny clips, no wrong narrator slice!)
    refs = {
        "narrator":     (src1, [(17.20, 23.60)]),                     # 6.4s pure calm boy narrator
        "narrator_sad": (src1, [(59.44, 65.92)]),                     # 6.5s pure emotional/sad narrator
        "girl":         (src1, [(69.36, 72.48), (50.64, 52.72)]),     # 5.2s pure girl (sweet + expressive)
        "boy2":         (src2, [(6.80, 8.96), (12.56, 15.60)]),       # 5.2s TRUE best-friend boy2!
    }

    for spk, (src, ranges) in refs.items():
        if not src.exists():
            print(f"SKIP {spk}: missing {src.name}")
            continue
        wav_p = ROOT / f"clean_{spk}.wav"
        build_combined_ref(src, ranges, wav_p)
        dur = len(AudioSegment.from_wav(str(wav_p))) / 1000.0
        txt = transcribe_file(model, wav_p)
        (ROOT / f"{spk}_ref.txt").write_text(txt + "\n", encoding="utf-8")
        print(f"{spk:14s} ({dur:.2f}s): '{txt}'")


if __name__ == "__main__":
    main()
