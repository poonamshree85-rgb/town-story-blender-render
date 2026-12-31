"""Multi-speaker zero-shot voice cloning & stitching engine using F5-TTS + pydub."""
import os
import re
import subprocess
from pathlib import Path
from pydub import AudioSegment

ROOT = Path(".").resolve()
SCRIPT_PATH = ROOT / "script.txt"
OUT_DIR = ROOT / "generated_lines"
FINAL_OUT = ROOT / "final_story.wav"
PAUSE_MS = int(os.environ.get("SPEAKER_PAUSE_MS", "250"))

SPEAKERS = {
    "narrator": (ROOT / "clean_narrator.wav", ROOT / "narrator_ref.txt"),
    "girl": (ROOT / "clean_girl.wav", ROOT / "girl_ref.txt"),
}

LINE_RE = re.compile(r"^\s*\[([a-zA-Z0-9_]+)\]\s*(.+?)\s*$")


def load_script(path: Path) -> list[tuple[str, str]]:
    items = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE_RE.match(line)
        if not m:
            raise ValueError(f"Invalid line format (expected [speaker] text): {raw}")
        spk = m.group(1).lower()
        txt = m.group(2).strip()
        if spk not in SPEAKERS:
            raise ValueError(f"Unknown speaker tag '[{spk}]'. Expected one of: {list(SPEAKERS)}")
        items.append((spk, txt))
    return items


def main() -> None:
    for spk, (wav_p, txt_p) in SPEAKERS.items():
        if not wav_p.exists() or not txt_p.exists():
            raise FileNotFoundError(f"Missing reference files for [{spk}]: {wav_p}, {txt_p}")

    lines = load_script(SCRIPT_PATH)
    if not lines:
        raise ValueError("script.txt contains no tagged lines.")
    OUT_DIR.mkdir(parents=True, exist_ok=True)


    # Bypass torchaudio->torchcodec CUDA lib error on CPU runners by using soundfile directly
    import numpy as _np
    import soundfile as _sf
    import torch as _torch
    import torchaudio as _torchaudio


    def _sf_load(filepath, *args, **kwargs):
        data, sr = _sf.read(str(filepath), dtype="float32", always_2d=True)
        return _torch.from_numpy(data.T.copy()), int(sr)


    def _sf_save(filepath, src, sample_rate, *args, **kwargs):
        arr = src.detach().cpu().numpy() if hasattr(src, "detach") else _np.asarray(src)
        if arr.ndim == 2:
            arr = arr.T
        _sf.write(str(filepath), arr, int(sample_rate))


    _torchaudio.load = _sf_load
    _torchaudio.save = _sf_save

    # Load F5-TTS once in Python for fast multi-line synthesis
    tts_api = None
    try:
        from f5_tts.api import F5TTS
        print("Loading F5-TTS model via Python API...")
        tts_api = F5TTS(model="F5TTS_v1_Base")
    except Exception as e:
        print(f"Python API init fell back to CLI ({e})")

    combined = AudioSegment.empty()
    pause = AudioSegment.silent(duration=PAUSE_MS, frame_rate=24000)

    for idx, (spk, text) in enumerate(lines):
        ref_wav, ref_txt_p = SPEAKERS[spk]
        ref_text = ref_txt_p.read_text(encoding="utf-8").strip()
        out_wav = OUT_DIR / f"line_{idx:03d}_{spk}.wav"
        print(f"[{idx + 1}/{len(lines)}] ({spk}) -> {text}")

        if tts_api is not None:
            tts_api.infer(
                ref_file=str(ref_wav),
                ref_text=ref_text,
                gen_text=text,
                file_wave=str(out_wav),
                remove_silence=False,
            )
        else:
            subprocess.check_call([
                "f5-tts_infer-cli",
                "--model", "F5TTS_v1_Base",
                "--ref_audio", str(ref_wav),
                "--ref_text", ref_text,
                "--gen_text", text,
                "--output_dir", str(OUT_DIR),
                "--output_file", out_wav.name,
            ])

        seg = AudioSegment.from_wav(str(out_wav)).set_frame_rate(24000).set_channels(1)
        if idx > 0:
            combined += pause
        combined += seg

    combined.export(str(FINAL_OUT), format="wav")
    dur_s = len(combined) / 1000.0
    print(f"Exported {FINAL_OUT.name} ({dur_s:.2f}s, 24kHz mono, {len(lines)} lines, {PAUSE_MS}ms pause)")


if __name__ == "__main__":
    main()
