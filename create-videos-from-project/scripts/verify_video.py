#!/usr/bin/env python3
"""Valida exportaciones MP4 mediante FFprobe y decodificación completa."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys


def probe(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def has_faststart(path):
    """Lee las cabeceras de átomos sin cargar el vídeo completo en memoria."""
    size = Path(path).stat().st_size
    atoms = []
    with open(path, "rb") as stream:
        while stream.tell() + 8 <= size:
            offset = stream.tell()
            length, kind = struct.unpack(">I4s", stream.read(8))
            header = 8
            if length == 1:
                extra = stream.read(8)
                if len(extra) != 8:
                    return False
                length = struct.unpack(">Q", extra)[0]
                header = 16
            if length == 0:
                length = size - offset
            if length < header or offset + length > size:
                return False
            atoms.append(kind)
            stream.seek(offset + length)
    return b"moov" in atoms and b"mdat" in atoms and atoms.index(b"moov") < atoms.index(b"mdat")


def verify(path, aspect=None, size=None, fps=None, duration=None, require_audio=False):
    info = probe(path)
    streams = info["streams"]
    videos = [s for s in streams if s["codec_type"] == "video"]
    audios = [s for s in streams if s["codec_type"] == "audio"]
    errors = []
    if len(videos) != 1:
        raise ValueError("Se esperaba exactamente una pista de vídeo.")
    video = videos[0]
    width, height = video["width"], video["height"]
    rate = float(Fraction(video["avg_frame_rate"]))
    actual_duration = float(info["format"]["duration"])
    checks = {
        "mp4": "mp4" in info["format"]["format_name"].split(","),
        "h264": video["codec_name"] == "h264",
        "yuv420p": video["pix_fmt"] == "yuv420p",
        "square_pixels": video.get("sample_aspect_ratio") == "1:1",
        "even_dimensions": width % 2 == 0 and height % 2 == 0,
        "nominal_fps": abs(float(Fraction(video["r_frame_rate"])) - rate) < 0.001,
        "aac_if_audio": all(a["codec_name"] == "aac" for a in audios),
        "faststart": has_faststart(path),
    }
    if aspect:
        checks["aspect"] = Fraction(width, height) == Fraction(aspect.replace(":", "/"))
    if size:
        checks["size"] = (width, height) == tuple(map(int, size.split("x")))
    if fps is not None:
        checks["fps"] = abs(rate - fps) < 0.001
    if duration is not None:
        checks["duration"] = abs(actual_duration - duration) <= max(0.06, 1.0 / rate)
    if require_audio:
        checks["audio_present"] = bool(audios)
    decoded = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
         "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"],
        capture_output=True, text=True)
    checks["full_decode"] = decoded.returncode == 0
    errors.extend(key for key, passed in checks.items() if not passed)
    if errors:
        raise ValueError(f"{path}: fallan {', '.join(errors)}. {decoded.stderr[-1500:]}")
    return {
        "file": str(Path(path).resolve()), "width": width, "height": height,
        "fps": rate, "duration": actual_duration, "audio": bool(audios),
        "checks": checks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--aspect", choices=["16:9", "4:3"])
    parser.add_argument("--size", help="Por ejemplo 1920x1080")
    parser.add_argument("--fps", type=float)
    parser.add_argument("--duration", type=float)
    parser.add_argument("--require-audio", action="store_true")
    args = parser.parse_args()
    try:
        for tool in ("ffmpeg", "ffprobe"):
            if not shutil.which(tool):
                raise ValueError(f"Falta {tool} en PATH.")
        print(json.dumps(verify(args.video, args.aspect, args.size, args.fps,
                                args.duration, args.require_audio), ensure_ascii=False, indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
