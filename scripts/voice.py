"""Run from one job directory per speaker. Python 3.9+, requests; keyring for setup."""
import argparse
import getpass
import hashlib
import json
import os
import re
import uuid
from pathlib import Path

import requests

ENDPOINT = os.getenv("MINIMAX_ENDPOINT", "https://api.minimax.io").rstrip("/")
RECEIPT = Path("voice-job.json")


def key():
    secret = os.getenv("MINIMAX_API_KEY")
    if not secret:
        import keyring
        secret = keyring.get_password("bilingual-video-dub", ENDPOINT)
    if not secret:
        raise SystemExit("Run setup in your own terminal first.")
    return secret


def api(method, **kwargs):
    response = requests.post(ENDPOINT + "/v1/" + method,
                             headers={"Authorization": "Bearer " + key()},
                             timeout=90, allow_redirects=False, **kwargs)
    response.raise_for_status()
    data = response.json()
    status = data["base_resp"]
    if status["status_code"] != 0:
        raise SystemExit(f"MiniMax {status['status_code']}: {status['status_msg']}")
    return data


def voices():
    result = api("get_voice", json={"voice_type": "voice_cloning"})
    return {v["voice_id"] for v in result["voice_cloning"] or []}


def save(state):
    pending = RECEIPT.with_suffix(".tmp")
    pending.write_text(json.dumps(state), encoding="utf-8")
    pending.replace(RECEIPT)


def account_tag():
    return hashlib.sha256((ENDPOINT + "/" + key()).encode()).hexdigest()


def receipt():
    state = json.loads(RECEIPT.read_text(encoding="utf-8"))
    if state["account"] != account_tag():
        raise SystemExit("This job belongs to a different key or endpoint.")
    if not re.fullmatch(r"bvd-temp-[a-f0-9]{32}", state["id"]) or state["id"] in state["existing"]:
        raise SystemExit("The job has no verified temporary voice.")
    return state


def clone(path):
    if RECEIPT.exists():
        raise SystemExit("This job already has a receipt. Check it before retrying.")
    if not path.is_file() or not (0 < path.stat().st_size <= 20 * 1024 * 1024):
        raise SystemExit("Choose an existing audio sample no larger than 20 MB.")
    existing = sorted(voices())
    voice_id = "bvd-temp-" + uuid.uuid4().hex
    if voice_id in existing:
        raise SystemExit("Voice ID collision.")
    state = dict(id=voice_id, existing=existing, account=account_tag(), status="pending")
    with path.open("rb") as f:
        upload = api("files/upload", data={"purpose": "voice_clone"}, files={"file": (path.name, f)})
    with RECEIPT.open("x", encoding="utf-8") as f:
        json.dump(state, f)
    api("voice_clone", json={"file_id": upload["file"]["file_id"], "voice_id": voice_id,
                             "need_noise_reduction": True})
    state["status"] = "created"
    save(state)
    print("Temporary voice created. Keep this job directory through delivery.")


def finish():
    state = receipt()
    if state["status"] == "deleted":
        print("Already released.")
        return
    if state["status"] != "created":
        raise SystemExit("Creation was not confirmed. Review this job without deleting any voice.")
    before = voices()
    target = state["id"]
    if target not in before:
        raise SystemExit("Temporary voice is not listed. No deletion performed.")
    api("delete_voice", json={"voice_type": "voice_cloning", "voice_id": target})
    after = voices()
    if target in after or not (before - {target}) <= after:
        raise SystemExit("Post-deletion verification inconclusive. Do not repeat the deletion.")
    state["status"] = "deleted"
    save(state)
    print("Only this job's temporary voice was released.")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("setup", "check", "finish"):
        sub.add_parser(name)
    sub.add_parser("clone").add_argument("sample", type=Path)
    speak = sub.add_parser("speak")
    speak.add_argument("language", choices=("zh", "en"))
    speak.add_argument("text", type=Path)
    speak.add_argument("output", type=Path)
    speak.add_argument("--voice", help="Use an existing voice; never enrolled for cleanup.")
    a = parser.parse_args()
    if ENDPOINT not in {"https://api.minimax.io", "https://api.minimaxi.com"}:
        raise SystemExit("Choose the official endpoint for this account.")
    if a.action == "setup":
        import keyring
        secret = getpass.getpass("MiniMax API key (hidden): ").strip()
        if not secret:
            raise SystemExit("Empty key.")
        keyring.set_password("bilingual-video-dub", ENDPOINT, secret)
        print("Saved. Run check.")
    elif a.action == "check":
        voices()
        print("MiniMax connected. No synthesis requested.")
    elif a.action == "clone":
        clone(a.sample)
    elif a.action == "finish":
        finish()
    else:
        if a.output.exists():
            raise SystemExit("Output exists; choose a new path.")
        voice = a.voice
        if not voice:
            state = receipt()
            if state["status"] != "created":
                raise SystemExit("This job has no active confirmed voice.")
            voice = state["id"]
        result = api("t2a_v2", json={"model": "speech-2.8-hd", "text": a.text.read_text(encoding="utf-8"),
                     "language_boost": {"en": "English", "zh": "Chinese"}[a.language],
                     "voice_setting": {"voice_id": voice}, "stream": False,
                     "audio_setting": {"format": "mp3", "sample_rate": 32000, "bitrate": 128000, "channel": 1}})
        audio = bytes.fromhex(result["data"]["audio"])
        if not audio:
            raise SystemExit("No audio returned.")
        with a.output.open("xb") as f:
            f.write(audio)


if __name__ == "__main__":
    main()
