#!/usr/bin/env python3
"""Renderiza un storyboard local como vídeos animados 16:9 y 4:3."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

try:
    from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps, __version__ as pillow_version
except ImportError:
    sys.exit("Falta Pillow. Instala requirements.txt en un entorno virtual.")

from verify_video import probe, verify

COLORS = {
    "background": "#0c1728", "panel": "#172840", "foreground": "#f5f1e8",
    "muted": "#afc1d6", "accent": "#53ddbe",
}
SAFE_NAME = re.compile(r"[A-Za-z0-9_-]+\Z")


def number(value, label, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} debe ser un número.")
    if not math.isfinite(value) or value < minimum:
        raise ValueError(f"{label} debe ser finito y >= {minimum}.")
    return value


def string(value, label, empty=False):
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise ValueError(f"{label} debe ser texto {'opcional' if empty else 'no vacío'}.")
    return value


def local_file(base, value):
    path = (base / value).resolve()
    if not path.is_file():
        raise ValueError(f"No existe el recurso local: {path}")
    return path


def size_for(fmt, height):
    numerator, denominator = (16, 9) if fmt == "16x9" else (4, 3)
    if height < 240 or height % 2 or height * numerator % denominator:
        raise ValueError(f"Altura {height} incompatible con {fmt}; usa 1080 o 360.")
    width = height * numerator // denominator
    if width % 2:
        raise ValueError("H.264 yuv420p necesita dimensiones pares.")
    return width, height


def load_storyboard(path):
    story = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(story, dict) or story.get("version") != 1:
        raise ValueError("El storyboard debe ser un objeto con version: 1.")
    string(story.get("project"), "project")
    fps = story.setdefault("fps", 30)
    if type(fps) is not int or not 12 <= fps <= 60:
        raise ValueError("fps debe ser un entero entre 12 y 60.")
    scenes = story.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("scenes debe contener al menos una escena.")
    seen = set()
    for scene in scenes:
        if not isinstance(scene, dict):
            raise ValueError("Cada escena debe ser un objeto.")
        name = string(scene.get("id"), "id")
        if not SAFE_NAME.fullmatch(name) or name in seen:
            raise ValueError(f"id inválido o repetido: {name}")
        seen.add(name)
        string(scene.get("title"), f"{name}.title")
        for key in ("eyebrow", "text", "narration", "label"):
            if key in scene:
                string(scene[key], f"{name}.{key}", empty=True)
        duration = number(scene.get("duration"), f"{name}.duration", 1)
        scene["_frames"] = round(duration * fps)
        scene["_duration"] = scene["_frames"] / fps
        kind = scene.get("kind")
        if kind not in ("title", "cards", "steps", "terminal", "image"):
            raise ValueError(f"Tipo de escena desconocido: {kind}")
        if kind in ("cards", "steps"):
            items = scene.get("items")
            low, high = (1, 3) if kind == "cards" else (2, 4)
            if not isinstance(items, list) or not low <= len(items) <= high:
                raise ValueError(f"{name}: items necesita {low}–{high} elementos.")
            for item in items:
                string(item, f"{name}.items")
        if kind == "terminal":
            string(scene.get("code"), f"{name}.code")
        if kind == "image":
            scene["_image"] = str(local_file(path.parent, string(scene.get("image"), "image")))
        if scene.get("audio"):
            audio = local_file(path.parent, string(scene["audio"], "audio"))
            metadata = probe(audio)
            if not any(s["codec_type"] == "audio" for s in metadata["streams"]):
                raise ValueError(f"{name}: el recurso no contiene audio.")
            length = float(metadata["format"]["duration"])
            if length > scene["_duration"] + 1 / fps:
                raise ValueError(f"{name}: audio de {length:.2f}s excede la escena de {duration}s.")
            scene["_audio"] = str(audio)
        captions = scene.get("captions")
        if captions is not None:
            if not isinstance(captions, list):
                raise ValueError(f"{name}.captions debe ser una lista.")
            end = 0
            for cue in captions:
                if not isinstance(cue, dict):
                    raise ValueError(f"{name}: subtítulo inválido.")
                start = number(cue.get("start"), "caption.start")
                stop = number(cue.get("end"), "caption.end")
                string(cue.get("text"), "caption.text")
                if start < end or stop <= start or stop > scene["_duration"]:
                    raise ValueError(f"{name}: subtítulos solapados o fuera de la escena.")
                end = stop
            scene["_captions"] = captions
        else:
            chunks, current = [], ""
            for word in scene.get("narration", "").split():
                if current and len(current) + len(word) + 1 > 76:
                    chunks.append(current)
                    current = ""
                current = f"{current} {word}".strip()
            if current:
                chunks.append(current)
            # Evita un último subtítulo de una sola palabra y unas décimas.
            if len(chunks) > 1 and len(chunks[-1]) < 24:
                words = (chunks[-2] + " " + chunks[-1]).split()
                split = min(range(1, len(words)), key=lambda i: abs(
                    len(" ".join(words[:i])) - len(" ".join(words[i:]))))
                chunks[-2:] = [" ".join(words[:split]), " ".join(words[split:])]
            total = sum(map(len, chunks)) or 1
            elapsed, cues = 0, []
            for chunk in chunks:
                stop = elapsed + scene["_duration"] * len(chunk) / total
                cues.append({"start": elapsed, "end": stop, "text": chunk})
                elapsed = stop
            scene["_captions"] = cues
    return story


def ease(value):
    value = max(0, min(1, value))
    return 1 - (1 - value) ** 3


class Canvas:
    def __init__(self, story, base, width, height, burn_captions=False):
        self.story, self.width, self.height = story, width, height
        self.scale = height / 1080
        self.narrow = width / height < 1.5
        self.margin = round(width * 0.075)
        self.content_width = width - 2 * self.margin
        self.colors = {k: ImageColor.getrgb(story.get("theme", {}).get(k, v)) for k, v in COLORS.items()}
        if any(len(color) != 3 for color in self.colors.values()):
            raise ValueError("theme necesita colores RGB sin transparencia.")
        self.burn = burn_captions
        self.font_paths = {}
        defaults = {"regular": "DejaVuSans.ttf", "bold": "DejaVuSans-Bold.ttf",
                    "mono": "DejaVuSansMono.ttf"}
        for key, fallback in defaults.items():
            custom = story.get("fonts", {}).get(key)
            self.font_paths[key] = str(local_file(base, custom)) if custom else fallback
        self.background = Image.new("RGB", (width, height), self.colors["background"])
        draw = ImageDraw.Draw(self.background)
        for offset in range(-height, width, self.px(100)):
            draw.line((offset, height, offset + height, 0), fill=self.mix("panel", 0.34), width=1)
        self.images = {}

    def px(self, value):
        return max(1, round(value * self.scale))

    def mix(self, color, amount):
        base, target = self.colors["background"], self.colors[color]
        return tuple(round(a + (b - a) * amount) for a, b in zip(base, target))

    @lru_cache(maxsize=24)
    def font(self, size, kind="regular"):
        try:
            return ImageFont.truetype(self.font_paths[kind], self.px(size))
        except OSError as error:
            raise ValueError(f"No se encuentra fuente {kind}; especifica fonts.{kind}.") from error

    @lru_cache(maxsize=512)
    def wrap(self, text, width, size, kind="regular", verbatim=False):
        font = self.font(size, kind)
        lines = []
        for paragraph in text.split("\n"):
            if verbatim:
                if font.getlength(paragraph) > width:
                    raise ValueError("Comando demasiado ancho; divídelo explícitamente o en varias escenas.")
                lines.append(paragraph)
                continue
            current = ""
            for word in paragraph.split():
                if font.getlength(word) > width:
                    raise ValueError(f"Palabra demasiado ancha: {word[:40]}")
                candidate = f"{current} {word}".strip()
                if current and font.getlength(candidate) > width:
                    lines.append(current)
                    current = word
                else:
                    current = candidate
            lines.append(current)
        return tuple(lines)

    def block(self, draw, text, x, y, width, height, size, kind="regular",
              color=None, alpha=1, verbatim=False, visible=None):
        lines = self.wrap(text, width, size, kind, verbatim)
        line_height = self.px(size * 1.35)
        if len(lines) * line_height > height:
            raise ValueError(f"Texto desborda ({len(lines)} líneas): {text[:65]}")
        ink = self.mix(color or "foreground", alpha)
        remaining = visible
        for line in lines:
            shown = line if remaining is None else line[:max(0, remaining)]
            draw.text((x, y), shown, font=self.font(size, kind), fill=ink, anchor="lt")
            if remaining is not None:
                remaining -= len(line) + 1
            y += line_height
        return y

    def frame(self, scene, index, time, progress=0, validate=False):
        frame = self.background.copy()
        draw = ImageDraw.Draw(frame)
        m, w, s = self.margin, self.content_width, self.scale
        intro = ease(time / 0.55)
        self.block(draw, self.story["project"], m, self.px(60), w - self.px(130),
                   self.px(45), 25, color="muted")
        draw.text((self.width - m, self.px(60)), f"{index + 1:02d} / {len(self.story['scenes']):02d}",
                  font=self.font(23, "mono"), fill=self.colors["muted"], anchor="rt")
        draw.line((m, self.px(118), self.width - m, self.px(118)),
                  fill=self.colors["panel"], width=self.px(2))
        self.block(draw, scene.get("eyebrow", scene["kind"].upper()), m, self.px(159),
                   w, self.px(42), 24, "bold", "accent", intro)
        title_size = 68 if self.narrow else 78
        self.block(draw, scene["title"], m, self.px(229 + 20 * (1 - intro)),
                   w, self.px(215), title_size, "bold", alpha=intro)
        top, bottom = self.px(470), self.px(858)
        body_h = bottom - top
        kind = scene["kind"]
        if kind == "title":
            draw.rounded_rectangle((m, top, m + max(1, round(w * 0.24 * intro)), top + self.px(7)),
                                   radius=self.px(3), fill=self.colors["accent"])
            self.block(draw, scene.get("text", ""), m, top + self.px(55), w * 0.93,
                       body_h - self.px(55), 43, color="muted", alpha=intro)
        elif kind == "cards":
            items = scene["items"]
            gap = self.px(22)
            for i, item in enumerate(items):
                entry = ease((time - 0.18 * i) / 0.5)
                if self.narrow:
                    bw, bh = w, (body_h - gap * (len(items) - 1)) / len(items)
                    x, y = m, top + i * (bh + gap)
                    tx, ty, tw = x + self.px(98), y + self.px(22), bw - self.px(132)
                    text_height, text_size = bh - self.px(36), 34
                else:
                    bw, bh = (w - gap * (len(items) - 1)) / len(items), body_h
                    x, y = m + i * (bw + gap), top
                    tx, ty, tw = x + self.px(30), y + self.px(155), bw - self.px(60)
                    text_height, text_size = bh - self.px(175), 38
                shift = self.px(18 * (1 - entry))
                draw.rounded_rectangle((x, y + shift, x + bw, y + bh + shift),
                                       radius=self.px(20), fill=self.mix("panel", entry))
                draw.text((x + self.px(28), y + self.px(26) + shift), f"{i + 1:02d}",
                          font=self.font(32, "bold"), fill=self.mix("accent", entry), anchor="lt")
                self.block(draw, item, tx, ty + shift, tw, text_height, text_size,
                           "bold", alpha=entry)
        elif kind == "steps":
            items = scene["items"]
            reveal = (len(items) - 1) * min(1, time / max(1, scene["_duration"] * 0.5))
            for i, item in enumerate(items):
                if self.narrow:
                    row = body_h / len(items)
                    x, y = m + self.px(28), top + row * i + self.px(30)
                    tx, ty, tw, th = x + self.px(70), y - self.px(14), w - self.px(110), row - self.px(6)
                    following = (x, y + row)
                else:
                    col = w / len(items)
                    x, y = m + col * i + self.px(30), top + self.px(55)
                    tx, ty, tw, th = x - self.px(25), y + self.px(80), col - self.px(28), body_h - self.px(150)
                    following = (x + col, y)
                if i < len(items) - 1:
                    draw.line((x, y, *following), fill=self.colors["panel"], width=self.px(6))
                    fraction = max(0, min(1, reveal - i))
                    dest = (x + (following[0] - x) * fraction, y + (following[1] - y) * fraction)
                    draw.line((x, y, *dest), fill=self.colors["accent"], width=self.px(6))
                active = reveal >= i
                radius = self.px(28)
                draw.ellipse((x - radius, y - radius, x + radius, y + radius),
                             fill=self.colors["accent" if active else "panel"])
                draw.text((x, y), str(i + 1), font=self.font(24, "bold"), anchor="mm",
                          fill=self.colors["background" if active else "muted"])
                self.block(draw, item, tx, ty, tw, th, 34, "bold",
                           color="foreground" if active else "muted")
        elif kind == "terminal":
            draw.rounded_rectangle((m, top, m + w, bottom), radius=self.px(18), fill=self.colors["panel"])
            for i, color in enumerate(("#ed7c7c", "#e4bf73", "#6ecda7")):
                x, y = m + self.px(28 + 26 * i), top + self.px(27)
                draw.ellipse((x, y, x + self.px(12), y + self.px(12)), fill=color)
            self.block(draw, scene.get("label", "Comandos documentados"), m + self.px(130),
                       top + self.px(24), w - self.px(155), self.px(35), 22, color="muted")
            count = round(len(scene["code"]) * min(1, time / (scene["_duration"] * 0.52)))
            self.block(draw, scene["code"], m + self.px(32), top + self.px(95),
                       w - self.px(64), body_h - self.px(155), 32, "mono", "accent",
                       verbatim=True, visible=count)
            if int(time * 2) % 2 == 0:
                draw.rectangle((m + self.px(32), bottom - self.px(40),
                                m + self.px(47), bottom - self.px(15)), fill=self.colors["accent"])
        elif kind == "image":
            max_h = body_h - (self.px(68) if scene.get("text") else 0)
            key = (scene["_image"], int(w), int(max_h))
            if key not in self.images:
                with Image.open(scene["_image"]) as source:
                    rgba = ImageOps.exif_transpose(source).convert("RGBA")
                    self.images[key] = ImageOps.contain(rgba, (int(w), int(max_h)), Image.Resampling.LANCZOS)
            picture = self.images[key]
            x, y = m + (w - picture.width) // 2, top
            alpha = picture.getchannel("A").point(lambda a: round(a * intro))
            frame.paste(picture, (int(x), int(y)), alpha)
            if scene.get("text"):
                self.block(draw, scene["text"], m, bottom - self.px(52), w, self.px(52), 30, color="muted")
        if self.burn or validate:
            for cue in scene["_captions"]:
                if validate or cue["start"] <= time < cue["end"]:
                    self.block(draw, cue["text"], m, self.px(912), w, self.px(96), 30, color="foreground")
                    if not validate:
                        break
        draw.rectangle((m, self.px(1040), m + max(1, w * progress), self.px(1044)),
                       fill=self.colors["accent"])
        # Un breve fundido al fondo evita saltos bruscos entre escenas.
        fade = min(1, time / 0.16, max(0, (scene["_duration"] - time) / 0.16))
        return Image.blend(self.background, frame, fade) if fade < 1 and not validate else frame


def timestamp(seconds):
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3600000)
    minutes, milliseconds = divmod(milliseconds, 60000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"


def write_text_outputs(story, source, out):
    cues, script, elapsed = [], [], 0
    for scene in story["scenes"]:
        script.append(f"{timestamp(elapsed)} | {scene['title']}\n{scene.get('narration', '')}\n")
        for cue in scene["_captions"]:
            cues.append(f"{len(cues) + 1}\n{timestamp(elapsed + cue['start'])} --> "
                        f"{timestamp(elapsed + cue['end'])}\n{cue['text']}\n")
        elapsed += scene["_duration"]
    (out / "script.txt").write_text("\n".join(script), encoding="utf-8")
    (out / "subtitles.srt").write_text("\n".join(cues), encoding="utf-8")
    shutil.copyfile(source, out / "storyboard.json")


def make_audio(story, directory):
    if not any(scene.get("_audio") for scene in story["scenes"]):
        return None
    # Un WAV de duración exacta por escena evita desajustes al concatenar AAC.
    pieces = []
    for i, scene in enumerate(story["scenes"]):
        piece = directory / f"audio-{i:04d}.wav"
        inputs = (["-i", scene["_audio"]] if scene.get("_audio") else
                  ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"])
        command = ["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-map", "0:a:0",
                   "-af", f"apad,atrim=duration={scene['_duration']},asetpts=PTS-STARTPTS",
                   "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(piece)]
        subprocess.run(command, check=True, capture_output=True)
        pieces.append(piece)
    listing = directory / "audio-list.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in pieces), encoding="utf-8")
    audio = directory / "narration.wav"
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "1",
         "-i", str(listing), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
         "-ac", "2", "-c:a", "pcm_s16le", str(audio)], check=True, capture_output=True)
    return audio


def encode(story, canvas, output, audio, directory):
    fps = story["fps"]
    total = sum(s["_frames"] for s in story["scenes"])
    command = [
        "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{canvas.width}x{canvas.height}",
        "-r", str(fps), "-i", "pipe:0",
    ]
    if audio:
        command += ["-i", str(audio)]
    command += ["-map", "0:v:0"]
    if audio:
        command += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "192k"]
    command += [
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-threads", "2",
        "-r", str(fps), "-fps_mode", "cfr", "-t", str(total / fps),
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        "-color_range", "tv", "-movflags", "+faststart", str(output),
    ]
    with tempfile.TemporaryFile(mode="w+b", dir=directory) as errors:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=errors)
        completed = 0
        try:
            for index, scene in enumerate(story["scenes"]):
                print(f"{output.name}: {scene['id']}", flush=True)
                for n in range(scene["_frames"]):
                    frame = canvas.frame(scene, index, n / fps, (completed + n + 1) / total)
                    process.stdin.write(frame.tobytes())
                completed += scene["_frames"]
            process.stdin.close()
            if process.wait() != 0:
                errors.seek(0)
                raise ValueError(errors.read().decode(errors="replace"))
        except BaseException:
            if process.poll() is None:
                process.kill()
            process.wait()
            process.stdin.close()
            errors.seek(0)
            detail = errors.read().decode(errors="replace")
            if detail:
                print(detail[-2000:], file=sys.stderr)
            output.unlink(missing_ok=True)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("storyboard", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--formats", nargs="+", choices=["16x9", "4x3"], default=["16x9", "4x3"])
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--prefix", default="intro")
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--burn-captions", action="store_true")
    args = parser.parse_args()
    try:
        if not SAFE_NAME.fullmatch(args.prefix):
            raise ValueError("prefix admite letras ASCII, números, _ y -.")
        for tool in ("ffmpeg", "ffprobe"):
            if not shutil.which(tool):
                raise ValueError(f"Falta {tool} en PATH.")
        source, out = args.storyboard.resolve(), args.out.resolve()
        if out.exists() and (not out.is_dir() or any(out.iterdir())):
            raise ValueError("La carpeta de salida debe ser nueva o vacía.")
        story = load_storyboard(source)
        canvases = [(fmt, Canvas(story, source.parent, *size_for(fmt, args.height), args.burn_captions))
                    for fmt in dict.fromkeys(args.formats)]
        # Comprueba todo el contenido de ambos formatos antes de escribir entregas.
        for fmt, canvas in canvases:
            for i, scene in enumerate(story["scenes"]):
                try:
                    canvas.frame(scene, i, scene["_duration"] * 0.8, validate=True)
                except (ValueError, OSError) as error:
                    raise ValueError(f"{fmt}, escena {scene['id']}: {error}") from error
        out.mkdir(parents=True, exist_ok=True)
        write_text_outputs(story, source, out)
        report = {
            "status": "preview" if args.preview_only else "rendering",
            "source": str(source), "command": shlex.join([sys.executable, *sys.argv]),
            "python": platform.python_version(), "pillow": pillow_version,
            "ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, check=True).stdout.splitlines()[0],
            "duration": sum(s["_frames"] for s in story["scenes"]) / story["fps"],
            "captions": {s["id"]: "explicit" if "captions" in s else "estimated" for s in story["scenes"]},
            "scenes_without_audio": [s["id"] for s in story["scenes"] if not s.get("_audio")],
            "burn_captions": args.burn_captions, "outputs": [],
        }
        report_path = out / "render-report.json"
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        with tempfile.TemporaryDirectory(prefix="project-video-") as temporary:
            directory = Path(temporary)
            audio = None if args.preview_only else make_audio(story, directory)
            for fmt, canvas in canvases:
                preview_dir = out / f"preview-{fmt}"
                preview_dir.mkdir()
                thumbs = []
                for i, scene in enumerate(story["scenes"]):
                    frame = canvas.frame(scene, i, scene["_duration"] * 0.8)
                    frame.save(preview_dir / f"{i + 1:02}-{scene['id']}.png")
                    thumb = frame.resize((480, round(480 * canvas.height / canvas.width)), Image.Resampling.LANCZOS)
                    thumbs.append(thumb)
                sheet = Image.new("RGB", (960, thumbs[0].height * math.ceil(len(thumbs) / 2)), COLORS["background"])
                for i, thumb in enumerate(thumbs):
                    sheet.paste(thumb, ((i % 2) * 480, (i // 2) * thumb.height))
                sheet.save(out / f"contact-{fmt}.jpg", quality=92)
                if not args.preview_only:
                    output = out / f"{args.prefix}-{fmt}.mp4"
                    encode(story, canvas, output, audio, directory)
                    result = verify(output, fmt.replace("x", ":"), f"{canvas.width}x{canvas.height}",
                                    story["fps"], report["duration"], bool(audio))
                    report["outputs"].append(result)
                    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        report["status"] = "preview" if args.preview_only else "complete"
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Entregables: {out}")
        return 0
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        detail = error.stderr.decode(errors="replace") if isinstance(error, subprocess.CalledProcessError) and isinstance(error.stderr, bytes) else ""
        print(f"Error: {error}\n{detail[-1500:]}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
