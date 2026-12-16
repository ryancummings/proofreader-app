"""Maintainer only: makes a README demo (docs/NAME.mp4 and docs/NAME.gif) from a raw screen recording
and the marks tests/vm_guest.py wrote while it played (see demo_helpers there).

    uv run --with pillow python tools/demo_video.py RAW.mp4 MARKS.tsv NAME --font Inter-SemiBold.ttf

The video is square, for phones: the camera eases between the zoom marks (never closer than
ZOOM_MAX), and each caption mark shows a large caption under the picture. Record at 150% display
scale (tools/vm_run.sh --scale 150), so that the zoomed text is drawn large, not enlarged. The magenta square of the sync mark lines the marks up with the video.
FFMPEG names the ffmpeg program (default: ffmpeg on the PATH)."""
import argparse
import math
import os
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = [0, 0, 1360, 700]        # the part of the recording that is the scene: its "scene" mark
OUT_W, OUT_H = 1080, 880        # the video's picture
FPS = 30
ZOOM_MAX = 3.0                  # the camera never shows less than 1/3 of the scene's width
ROOM = 1.2                      # each zoom shows this much more than its marked area, for context
EASE_S = 0.6                    # how long the camera takes to move to a new zoom
LEAD_S = 0.1                    # the video starts this long before the first caption (after the sync square)
CAPTION_H = 200                 # the caption band under the picture
BAND = (17, 24, 39)             # the colour of the caption band and of the bands around the whole scene
CAPTION_PX = 54                 # the caption's letters; a long caption takes two lines
SYNC_SHOWN_S = 0.4              # the sync mark is written this long after the square shows (Sync() in vm_guest.py)
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
ROOT = Path(__file__).resolve().parents[1]


def read_marks(path):
    marks = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            marks.append((int(parts[0]) / 1000.0, parts[1], parts[2:]))
    return marks


def frames(raw):
    """Every frame of the scene, as RGB bytes."""
    p = subprocess.Popen([FFMPEG, "-loglevel", "error", "-i", str(raw), "-vf",
                          f"crop={BASE[2]}:{BASE[3]}:{BASE[0]}:{BASE[1]},fps={FPS}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    size = BASE[2] * BASE[3] * 3
    while True:
        data = p.stdout.read(size)
        if len(data) < size:
            break
        try:
            yield data
        except GeneratorExit:
            p.kill()
            raise
    p.wait()


def sync_time(raw):
    """The video time at which the magenta sync square first shows (its middle is at 20, 20)."""
    for i, data in enumerate(frames(raw)):
        o = (20 * BASE[2] + 20) * 3
        r, g, b = data[o], data[o + 1], data[o + 2]
        if r > 220 and g < 40 and b > 220:
            return i / FPS
    raise SystemExit("no sync square in the recording")


def fit(rect):
    """rect grown to the picture's shape, at most ZOOM_MAX, and kept inside the scene. A rect as wide
    as the scene shows all of it, with bands above and below."""
    x, y, w, h = rect
    aspect = OUT_W / OUT_H
    cx, cy = x + w / 2, y + h / 2
    w = max(w, h * aspect) * ROOM
    w = max(w, BASE[2] / ZOOM_MAX)
    w = min(w, BASE[2])
    h = w / aspect
    x = min(max(cx - w / 2, BASE[0]), BASE[0] + BASE[2] - w)
    if h >= BASE[3]:
        y = BASE[1] + (BASE[3] - h) / 2
    else:
        y = min(max(cy - h / 2, BASE[1]), BASE[1] + BASE[3] - h)
    return (x, y, w, h)


def wrap(draw, words, font):
    """words on one line, or two lines of about equal length when one does not fit."""
    if draw.textlength(words, font=font) <= OUT_W - 80:
        return words
    parts = words.split(" ")
    best = min(range(1, len(parts)), key=lambda i: abs(draw.textlength(" ".join(parts[:i]), font=font)
                                                     - draw.textlength(" ".join(parts[i:]), font=font)))
    return " ".join(parts[:best]) + "\n" + " ".join(parts[best:])


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * u)


def camera(t, moves):
    """The camera's rect at video time t. moves: [(start time, rect)], in order."""
    rect = moves[0][1] if moves else fit(BASE)
    for start, target in moves:
        if t < start:
            break
        u = ease((t - start) / EASE_S)
        rect = tuple(a + (b - a) * u for a, b in zip(rect, target))
    return rect


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("marks")
    ap.add_argument("name")
    ap.add_argument("--font", required=True)
    ap.add_argument("--gif-width", type=int, default=600)
    ap.add_argument("--gif-fps", type=int, default=12)
    a = ap.parse_args()
    marks = read_marks(a.marks)
    sync_epoch = next(t for t, kind, _ in marks if kind == "sync")
    scene = next((v for _, kind, v in marks if kind == "scene"), None)
    if scene:
        BASE[:] = [int(n) - int(n) % 2 for n in scene[:4]]  # even: ffmpeg crops yuv420p to even sizes
    offset = sync_time(a.raw) + SYNC_SHOWN_S - sync_epoch   # video time = epoch + offset
    captions = [(t + offset, v[0]) for t, kind, v in marks if kind == "caption"]
    moves = [(t + offset, fit(tuple(float(n) for n in v[:4]))) for t, kind, v in marks if kind == "zoom"]
    start = captions[0][0] - LEAD_S
    end = next(t for t, kind, _ in marks if kind == "end") + offset
    font = ImageFont.truetype(a.font, CAPTION_PX)
    out_h = OUT_H + CAPTION_H
    mp4 = ROOT / "docs" / f"{a.name}.mp4"
    enc = subprocess.Popen([FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{OUT_W}x{out_h}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "22",
                            "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)],
                           stdin=subprocess.PIPE)
    for i, data in enumerate(frames(a.raw)):
        t = i / FPS
        if t < start:
            continue
        if t > end:
            break
        scene = Image.frombytes("RGB", (BASE[2], BASE[3]), data)
        x, y, w, h = camera(t, moves)
        if y < BASE[1] or y + h > BASE[1] + BASE[3]:  # bands above and below the whole scene
            m = math.ceil(max(BASE[1] - y, y + h - BASE[1] - BASE[3])) + 1
            padded = Image.new("RGB", (BASE[2], BASE[3] + 2 * m), BAND)
            padded.paste(scene, (0, m))
            top = y - BASE[1] + m
            picture = padded.resize((OUT_W, OUT_H), Image.LANCZOS, box=(x, top, x + w, top + h))
        else:
            picture = scene.resize((OUT_W, OUT_H), Image.LANCZOS, box=(x, y, x + w, y + h))
        frame = Image.new("RGB", (OUT_W, out_h), BAND)
        frame.paste(picture, (0, 0))
        shown = [(ct, words) for ct, words in captions if ct <= t]
        if shown:
            ct, words = shown[-1]
            fade = min(1.0, (t - ct) / 0.2)
            draw = ImageDraw.Draw(frame)
            colour = tuple(int(17 + (255 - 17) * fade) if k < 3 else 255 for k in range(3))
            draw.multiline_text((OUT_W / 2, OUT_H + CAPTION_H / 2), wrap(draw, words, font), font=font,
                                fill=colour, anchor="mm", align="center", spacing=12)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    enc.wait()
    gif = ROOT / "docs" / f"{a.name}.gif"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(mp4), "-vf",
                    f"fps={a.gif_fps},scale={a.gif_width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:"
                    "stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle", str(gif)],
                   check=True)
    print(f"{mp4.name} {mp4.stat().st_size} bytes, {gif.name} {gif.stat().st_size} bytes, {end - start:.1f} s")


if __name__ == "__main__":
    main()
