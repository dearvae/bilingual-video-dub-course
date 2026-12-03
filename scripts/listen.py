"""Transcribe locally with a multilingual faster-whisper model and choose the opposite language."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--start", type=float, default=0)
    p.add_argument("--wechat-trial", action="store_true")
    p.add_argument("--model", default="small")
    a = p.parse_args()
    if a.output.exists() or a.start < 0:
        p.error("Choose a new output and a nonnegative start.")
    from faster_whisper import WhisperModel
    model = WhisperModel(a.model, device="cpu", compute_type="int8")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "speech.wav"
        cut = ["-t", "60"] if a.wechat_trial else []
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.start), "-i", str(a.video),
                        *cut, "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
        segments, info = model.transcribe(str(wav), vad_filter=True, task="transcribe")
        lines = [dict(start=s.start, end=s.end, text=s.text.strip()) for s in segments if s.text.strip()]
    target = {"zh": "en", "en": "zh"}.get(info.language)
    if not lines or info.language_probability < 0.65:
        target = None
    result = dict(source=info.language, target=target, confidence=info.language_probability,
                  source_offset=a.start, max_seconds=60 if a.wechat_trial else None, segments=lines)
    with a.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"Detected {info.language}. Suggested target: {target or 'ask'}. Check speech across the clip.")


if __name__ == "__main__":
    main()
