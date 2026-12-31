"""High-fidelity zero-shot F5-TTS generator (nfe_step=64, cfg_strength=2.2, natural speed=0.80)."""
import os
import re
from pathlib import Path
from pydub import AudioSegment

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

ROOT = Path(".").resolve()
SCRIPT_PATH = ROOT / "script.txt"
OUT_DIR = ROOT / "generated_lines"
FINAL_OUT = ROOT / "final_story.wav"
PAUSE_MS = int(os.environ.get("SPEAKER_PAUSE_MS", "450"))
SPEED = float(os.environ.get("F5_SPEED", "0.80"))
NFE_STEP = int(os.environ.get("F5_NFE_STEP", "64"))
CFG_STRENGTH = float(os.environ.get("F5_CFG", "2.2"))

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
        items.append((m.group(1).lower(), m.group(2).strip()))
    return items


def main() -> None:
    lines = load_script(SCRIPT_PATH)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    from f5_tts.api import F5TTS
    print(f"Loading F5TTS_v1_Base (speed={SPEED}, nfe_step={NFE_STEP}, cfg={CFG_STRENGTH})...")
    tts = F5TTS(model="F5TTS_v1_Base")

    combined = AudioSegment.empty()
    pause = AudioSegment.silent(duration=PAUSE_MS, frame_rate=24000)

    for idx, (spk, text) in enumerate(lines):
        ref_wav = ROOT / f"clean_{spk}.wav"
        ref_txt_p = ROOT / f"{spk}_ref.txt"
        if not ref_wav.exists() or not ref_txt_p.exists():
            print(f"SKIP [{spk}] (missing ref)")
            continue
        ref_text = ref_txt_p.read_text(encoding="utf-8").strip()
        out_wav = OUT_DIR / f"hd_{idx:02d}_{spk}.wav"
        print(f"[{idx + 1}/{len(lines)}] ({spk}) -> {text}")
        tts.infer(
            ref_file=str(ref_wav),
            ref_text=ref_text,
            gen_text=text,
            file_wave=str(out_wav),
            speed=SPEED,
            nfe_step=NFE_STEP,
            cfg_strength=CFG_STRENGTH,
            remove_silence=False,
        )
        seg = AudioSegment.from_wav(str(out_wav)).set_frame_rate(24000).set_channels(1)
        if len(combined) > 0:
            combined += pause
        combined += seg

    combined.export(str(FINAL_OUT), format="wav")
    print(f"Exported {FINAL_OUT.name} ({len(combined)/1000.0:.2f}s, 24kHz mono, {PAUSE_MS}ms pause)")


if __name__ == "__main__":
    main()
