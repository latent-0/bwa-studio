"""Cut finished shorts into opening, middle and call to action, so the pieces can be recombined into new videos.
The cuts go at the longest pauses in the voice. Usage: python slice_shorts.py OUT_FOLDER short1.mp4 [short2.mp4 ...]
Music under the voice hides the pauses: use the version without music, or raise the level, e.g. SLICE_NOISE=-25dB."""
import os
import re
import subprocess
import sys
from pathlib import Path

import video

NOISE = os.environ.get("SLICE_NOISE", "-32dB")
PARTS = ("opening", "middle", "cta")


def pauses(src):
    p = subprocess.run([video.ffmpeg(), "-hide_banner", "-i", str(src), "-af", f"silencedetect=noise={NOISE}:d=0.18", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", p.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", p.stderr)]
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", p.stderr).groups()
    return list(zip(starts, ends)), int(h) * 3600 + int(m) * 60 + float(s)


def cuts(src):
    """Two cut times: the longest pause in the first half (10-50%) and in the last part (60-95%). None when a pause is missing."""
    ps, total = pauses(src)

    def best(lo, hi):
        c = [(b - a, (a + b) / 2) for a, b in ps if lo * total <= (a + b) / 2 <= hi * total]
        return max(c)[1] if c else None
    return best(.10, .50), best(.60, .95), total


def slice_file(src, out):
    a, b, total = cuts(src)
    if a is None or b is None:
        return None
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for name, s, e in zip(PARTS, (0, a, b), (a, b, total)):
        f = out / f"{Path(src).stem}-{name}.mp4"
        subprocess.run([video.ffmpeg(), "-y", "-loglevel", "error", "-ss", f"{s:.3f}", "-to", f"{e:.3f}", "-i", str(src), "-c:v", "libx264", "-crf", "20", "-c:a", "aac", str(f)], check=True)
        made.append((f.name, round(e - s, 2)))
    return made


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    for s in sys.argv[2:]:
        r = slice_file(s, Path(sys.argv[1]))
        print(Path(s).name, r or "no clear pauses: cut this one by hand")
