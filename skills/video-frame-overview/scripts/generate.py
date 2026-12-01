import argparse
import io
import json
import math
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont


EXTENSIONS = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".ts", ".mts", ".m2ts", ".mpg", ".mpeg"}
FRAME_COUNT = 10
COLUMNS = 5
TILE_WIDTH, TILE_HEIGHT = 480, 270
TITLE_HEIGHT = 56


def parse_time(value):
    try:
        parts = [float(part) for part in value.split(":")]
        if len(parts) > 3 or any(not math.isfinite(part) or part < 0 for part in parts):
            raise ValueError
        if any(part >= 60 for part in parts[1:]):
            raise ValueError
        seconds = sum(part * 60**position for position, part in enumerate(reversed(parts)))
        if not math.isfinite(seconds):
            raise ValueError
        return seconds
    except ValueError:
        raise argparse.ArgumentTypeError("use seconds, MM:SS, or HH:MM:SS") from None


def format_time(seconds):
    total_ms = round(seconds * 1000)
    minutes, remaining_ms = divmod(total_ms, 60000)
    hours, minutes = divmod(minutes, 60)
    whole_seconds, milliseconds = divmod(remaining_ms, 1000)
    timestamp = f"{minutes:02d}:{whole_seconds:02d}.{milliseconds:03d}"
    return f"{hours}:{timestamp}" if hours else timestamp


def run(*command):
    result = subprocess.run(command, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip() or f"{command[0]} failed")
    return result.stdout


def video_duration(source):
    probe = run(
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(source),
    )
    duration = float(probe)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("video duration is unavailable")
    return duration


def frame_at(source, seconds):
    encoded = run(
        "ffmpeg", "-nostdin", "-v", "error", "-ss", f"{seconds:.6f}", "-i", str(source),
        "-map", "0:V:0", "-frames:v", "1", "-vf",
        f"scale={TILE_WIDTH}:{TILE_HEIGHT}:force_original_aspect_ratio=decrease",
        "-c:v", "mjpeg", "-q:v", "3", "-f", "image2pipe", "pipe:1",
    )
    if not encoded:
        raise ValueError(f"no video frame at {format_time(seconds)}")
    with Image.open(io.BytesIO(encoded)) as image:
        return image.convert("RGB")


def font(size):
    for filename in (
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(filename, size)
        except OSError:
            continue
    return ImageFont.load_default()


def generate(source, destination, start, end):
    duration = video_duration(source)
    stop = duration if end is None else end
    if not start < stop <= duration:
        raise ValueError(f"requested interval is outside video duration ({format_time(duration)})")
    interval = (stop - start) / FRAME_COUNT
    sheet = Image.new("RGB", (COLUMNS * TILE_WIDTH, TITLE_HEIGHT + 2 * TILE_HEIGHT), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    title_font, timestamp_font = font(24), font(20)
    draw.text((12, 12), source.name, font=title_font, fill="white")
    points = []
    for index in range(FRAME_COUNT):
        seconds = start + (index + 0.5) * interval
        image = frame_at(source, seconds)
        row, column = divmod(index, COLUMNS)
        left = column * TILE_WIDTH
        top = TITLE_HEIGHT + row * TILE_HEIGHT
        draw.rectangle((left, top, left + TILE_WIDTH - 1, top + TILE_HEIGHT - 1), fill="black")
        sheet.paste(image, (left + (TILE_WIDTH - image.width) // 2, top + (TILE_HEIGHT - image.height) // 2))
        label = format_time(seconds)
        label_origin = (left + 10, top + TILE_HEIGHT - 31)
        box = draw.textbbox(label_origin, label, font=timestamp_font)
        draw.rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), fill="black")
        draw.text(label_origin, label, font=timestamp_font, fill="yellow")
        points.append({"index": index + 1, "seconds": round(seconds, 6), "time": label})

    destination.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(destination, quality=88, optimize=True)
    return {"duration": duration, "start": start, "end": stop, "frames": points}


def main():
    parser = argparse.ArgumentParser(description="Generate timestamped video frame overviews.")
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--start", type=parse_time, default=0)
    parser.add_argument("--end", type=parse_time)
    args = parser.parse_args()

    for executable in ("ffmpeg", "ffprobe"):
        if not shutil.which(executable):
            parser.error(f"{executable} is required on PATH")
    source, output = args.source.resolve(), args.output.resolve()
    if source.is_file():
        root, sources = source.parent, [source]
    elif source.is_dir():
        root = source
        candidates = source.rglob("*") if args.recursive else source.iterdir()
        sources = sorted(
            path for path in candidates if path.is_file() and path.suffix.lower() in EXTENSIONS
        )
    else:
        parser.error(f"source does not exist: {source}")
    if not sources:
        parser.error(f"no supported videos found in {source}")
    if args.end is not None and args.end <= args.start:
        parser.error("--end must be later than --start")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error(f"output must be a new or empty directory: {output}")
    output.mkdir(parents=True, exist_ok=True)

    entries, errors = [], []
    for path in sources:
        relative = path.relative_to(root)
        image = relative.with_name(relative.name + ".jpg")
        try:
            overview = generate(path, output / image, args.start, args.end)
        except (OSError, ValueError) as error:
            errors.append({"file": relative.as_posix(), "error": str(error)})
            print(f"Failed: {relative}: {error}", flush=True)
        else:
            entries.append({"file": relative.as_posix(), "image": image.as_posix(), **overview})
            print(f"Created: {image}", flush=True)

    with (output / "manifest.json").open("w", encoding="utf-8") as manifest:
        json.dump({"videos": entries, "errors": errors}, manifest, ensure_ascii=False, indent=2)
    print(f"{len(entries)} generated, {len(errors)} failed")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
