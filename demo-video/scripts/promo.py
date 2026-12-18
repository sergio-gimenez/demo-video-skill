"""Shared Skia output for product promos. All times are seconds from frame zero."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
import skia

FPS = 60


def timestamp(seconds):
    minutes, millis = divmod(round(seconds * 1000), 60000)
    hours, minutes = divmod(minutes, 60)
    seconds, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def subtitles(cues, duration):
    blocks = []
    previous = 0
    for index, (start, end, text) in enumerate(cues, 1):
        if not previous <= start < end <= duration or not text.strip():
            raise ValueError(f"Check caption {index} at {start}–{end}s")
        blocks.append(
            f"{index}\n{timestamp(start)} --> {timestamp(end)}\n{text.strip()}\n"
        )
        previous = end
    return "\n".join(blocks)


def proof(frame, times, path):
    """Review selected moments in four columns at quarter resolution."""
    for i, t in enumerate(times):
        image = frame(t)
        size = image.width(), image.height()
        if i == 0:
            w, h = size[0] // 4, size[1] // 4
            sheet = Image.new("RGB", (4 * w, ((len(times) + 3) // 4) * h))
        pixels = image.toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)
        thumb = (
            Image.fromarray(pixels)
            .convert("RGB")
            .resize((w, h), Image.Resampling.LANCZOS)
        )
        sheet.paste(thumb, (i % 4 * w, i // 4 * h))
    sheet.save(path, quality=93)


def render(frame, duration, audio, cues, output):
    """Encode an opaque Skia Image per frame and write its matching SRT."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    srt = subtitles(cues, duration)
    count = round(duration * FPS)
    first = frame(0)
    width, height = first.width(), first.height()
    formats = {
        skia.ColorType.kBGRA_8888_ColorType: "bgra",
        skia.ColorType.kRGBA_8888_ColorType: "rgba",
    }
    fmt = formats[first.colorType()]
    # Keep incomplete renders out of the delivery folder on error or interruption.
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "render.mp4"
        command = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            fmt,
            "-s",
            f"{width}x{height}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(audio),
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "5",
            "-crf",
            "15",
            "-g",
            str(2 * FPS),
            "-af",
            f"apad,atrim=duration={count / FPS}",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-movflags",
            "+faststart",
            str(movie),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for index in range(count):
                image = frame(index / FPS) if index else first
                if (
                    image.width() != width
                    or image.height() != height
                    or image.colorType() != first.colorType()
                ):
                    raise ValueError(f"Frame {index} changed size or pixel format")
                encoder.stdin.write(image.tobytes())
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, command)
        captions = Path(temp) / "render.srt"
        captions.write_text(srt, encoding="utf-8")
        movie.replace(output)
        captions.replace(output.with_suffix(".srt"))
