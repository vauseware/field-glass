#!/usr/bin/env python3
"""Make music/*.m4a from the source recordings that music/manifest.json names (ADR-0042).

    python3 tools/make_music.py SOURCE_DIR [names...]

Each entry's `download` is fetched into SOURCE_DIR once (keep the folder: the originals are the masters). The span in
`trim` is decoded to WAV, faded at the ends (`fade`, seconds in and out), then raised or lowered by one fixed gain to
the loudness target and encoded with macOS's AudioToolbox AAC encoder (aac_at). No dynamic loudnorm: one linear gain,
so the band's own dynamics stay. If the target would push the true peak over the ceiling, the gain stops at the
ceiling and the piece is quieter than the target. Writes `gainDb`, `seconds`, `lufs` and `truePeak` back to the
manifest. Run from the repo root on a Mac.
"""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request

MANIFEST = "music/manifest.json"
TARGET = -20.0  # LUFS, integrated: under the narration's -18 before the slider and the duck take it further down
CEILING = -1.5  # dBTP, measured on the encoded file
BITRATE = "96k"
UA = "audio-fetch/0.1 (python-urllib)"


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)


def measure(path):
    """Integrated loudness and true peak, from ffmpeg's ebur128 filter."""
    err = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    summary = err[err.rfind("Summary:"):]
    lufs = float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary).group(1))
    peak = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary).group(1))
    return lufs, peak


def fetch(url, dest):
    if os.path.exists(dest):
        return
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
            with open(dest, "wb") as f:
                f.write(data)
            return
        except Exception as e:  # Commons throttles: wait and try again
            print(f"  retry {os.path.basename(dest)}: {e}")
            time.sleep(60 * (attempt + 1))
    sys.exit(f"could not fetch {url}")


def encode(wav, gain, out):
    run("ffmpeg", "-y", "-v", "error", "-i", wav, "-af", f"volume={gain:.2f}dB", "-c:a", "aac_at", "-b:a", BITRATE, "-ar", "44100", "-movflags", "+faststart", out)


def make(e, src_dir, tmp):
    src = os.path.join(src_dir, urllib.parse.unquote(e["download"].rsplit("/", 1)[1]))
    fetch(e["download"], src)
    a, b = e["trim"]
    fin, fout = e.get("fade", [0.05, 0.05])
    wav = os.path.join(tmp, e["file"] + ".wav")
    run("ffmpeg", "-y", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", src, "-ac", "2",
        "-af", f"afade=t=in:d={fin},afade=t=out:st={max(0, b - a - fout):.3f}:d={fout}", "-c:a", "pcm_s24le", wav)
    lufs, _ = measure(wav)
    gain = TARGET - lufs
    out = os.path.join("music", e["file"])
    for _ in range(6):  # the encoder adds a little peak: measure the m4a, and back the gain off until it is under the ceiling
        encode(wav, gain, out)
        got, peak = measure(out)
        if peak <= CEILING:
            break
        gain -= peak - CEILING + 0.1
    secs = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out).stdout)
    e.update(gainDb=round(gain, 2), seconds=round(secs, 1), lufs=round(got, 1), truePeak=round(peak, 1))
    print(f"{e['file']}: {secs:.1f} s, {got:.1f} LUFS, {peak:.1f} dBTP, gain {gain:+.2f} dB, {os.path.getsize(out) // 1024} KB")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src_dir, names = sys.argv[1], set(sys.argv[2:])
    os.makedirs(src_dir, exist_ok=True)
    tmp = os.path.join(src_dir, "wav")
    os.makedirs(tmp, exist_ok=True)
    entries = json.load(open(MANIFEST))
    for e in entries:
        if not names or e["file"] in names:
            make(e, src_dir, tmp)
    with open(MANIFEST, "w") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in entries) + "\n]\n")


if __name__ == "__main__":
    main()
