"""Speak the narration lines of post.py with the Piper neural TTS (offline) into renders/narration/.

    python3 make_narration.py --piper /path/to/piper/piper --model /path/to/en-us-ryan-high.onnx

Piper and the voice come from https://github.com/rhasspy/piper/releases (piper_linux_x86_64.tar.gz,
voice-en-us-ryan-high.tar.gz). Writes NN.wav per line and narration.json with each line's length.
"""
import os, sys, json, argparse, subprocess, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post


def spoken(text):
    # spell the brand as letters, and read "CNC" as letters
    return text.replace("KP Motors", "K.P. Motors").replace("CNC", "C.N.C.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--piper", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--length-scale", type=float, default=1.0)
    a = ap.parse_args()
    os.makedirs(post.NARR_DIR, exist_ok=True)
    info = []
    for i, (folder, f, text) in enumerate(post.NARRATION):
        out = os.path.join(post.NARR_DIR, f"{i:02d}.wav")
        subprocess.run([a.piper, "--model", a.model, "--output_file", out, "--length_scale", str(a.length_scale),
                        "--sentence_silence", "0.25"], input=spoken(text).encode(), check=True, capture_output=True)
        with wave.open(out) as w:
            dur = w.getnframes() / w.getframerate()
        start = post.m(f, folder) / post.FPS
        info.append({"i": i, "file": f"{i:02d}.wav", "start": start, "dur": dur, "text": text})
    for a_, b_ in zip(info, info[1:]):
        gap = b_["start"] - (a_["start"] + a_["dur"])
        flag = "  <-- OVERLAP" if gap < 0.15 else ""
        print(f"{a_['i']:02d} {a_['start']:6.2f}s {a_['dur']:5.2f}s gap {gap:5.2f}{flag}")
    json.dump(info, open(os.path.join(post.NARR_DIR, "narration.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
