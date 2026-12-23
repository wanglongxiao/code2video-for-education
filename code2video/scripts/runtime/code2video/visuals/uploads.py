"""Local, bounded reference analysis and content-addressed production textures."""
import base64
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat

from ..runtime import cache_directory, digest


def asset_dir(root):
    folder = cache_directory(root) / "production-assets"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def store(root, data, suffix):
    key = hashlib.sha256(data).hexdigest()
    folder = asset_dir(root)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as temp:
        temp.write(data)
    Path(temp.name).replace(folder / (key + suffix))
    return key


def image_asset(root, source, *, presenter=False, mask=None):
    path = Path(source).resolve(strict=True)
    with Image.open(path, formats=("PNG", "JPEG", "WEBP")) as im:
        if im.width * im.height > 24_000_000 or getattr(im, "n_frames", 1) != 1:
            raise ValueError("Supply a single image of at most 24 megapixels.")
        image = ImageOps.exif_transpose(im).convert("RGBA")
        extra={}
        if presenter:
            from .matte import apply_matte
            # Masks are registered in original upright coordinates. Bound the
            # automatic flood fill to the same resolution as delivered textures.
            if mask is None:image.thumbnail((1600,1600),Image.Resampling.LANCZOS)
            image,extra["matte"]=apply_matte(image,mask)
        image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        image.info.clear()
        encoded = io.BytesIO()
        image.save(encoded, format="PNG")
    return {"texture": store(root, encoded.getvalue(), ".png"), "source_sha256": digest(path),
            "size": image.size, **extra}


def video_profile(root, source):
    path = Path(source).resolve(strict=True)
    args = ["-v", "error", "-protocol_whitelist", "file,pipe",
            "-format_whitelist", "mov,matroska,webm,avi"]
    meta = json.loads(subprocess.check_output(["ffprobe", *args, "-select_streams", "v:0",
        "-show_entries", "stream=width:format=duration", "-of", "json", str(path)], timeout=15))
    duration = float(meta.get("format", {}).get("duration", 0))
    if not meta.get("streams") or not math.isfinite(duration) or not .5 <= duration <= 300:
        raise ValueError("Supply a reference clip between 0.5 and 300 seconds.")
    rate = min(4, 180 / duration)
    w, h = 96, 64
    raw = subprocess.check_output(["ffmpeg", "-nostdin", *args, "-i", str(path), "-map", "0:v:0",
        "-vf", f"fps={rate}:start_time=0,scale={w}:{h}", "-frames:v", "180",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], timeout=90)
    stride = w * h * 3
    frames = [Image.frombytes("RGB", (w, h), raw[i:i+stride])
              for i in range(0, len(raw), stride)]
    if not frames:
        raise ValueError("Reference clip had no decodable samples.")
    bounds = [0]
    for i in range(1, len(frames)):
        delta = sum(ImageStat.Stat(ImageChops.difference(frames[i-1], frames[i])).mean) / 3
        if delta >= 24 and (i - bounds[-1]) / rate >= .65:
            bounds.append(i)
    # Keep dominant edits while bounding host review and camera switches.
    while len(bounds) > 12:
        ends = bounds[1:] + [len(frames)]
        del bounds[min(range(1, len(bounds)), key=lambda j: ends[j] - bounds[j])]
    sheet = Image.new("RGB", (w * len(bounds), h))
    beats = []
    for j, (start, end) in enumerate(zip(bounds, bounds[1:] + [len(frames)])):
        frame = frames[(start + end - 1) // 2]
        sheet.paste(frame, (w*j, 0))
        rgb = ImageStat.Stat(frame).mean
        edge = ImageStat.Stat(frame.convert("L").filter(ImageFilter.FIND_EDGES)).mean[0]
        beats.append({"start": round(start / len(frames), 5),
                      "color": "#" + "".join(f"{round(v):02x}" for v in rgb),
                      "contrast": round(ImageStat.Stat(frame.convert("L")).stddev[0], 2),
                      "shot": "detail" if edge >= 26 else "wide" if edge < 15 else "section"})
    encoded = io.BytesIO()
    sheet.save(encoded, "JPEG", quality=91)
    return {"sha256": digest(path), "duration": duration, "samples": len(frames), "beats": beats,
            "storyboard": store(root, encoded.getvalue(), ".jpg")}


def collect(root, characters, backgrounds, reference, *, presenters=False, masks=()):
    if max(len(characters), len(backgrounds)) > 8:
        raise ValueError("Supply at most eight images per role.")
    if masks and (not presenters or len(masks)!=len(characters)):
        raise ValueError("Provide one registered mask per presenter or omit all masks.")
    return {"characters": [image_asset(root,p,presenter=presenters,mask=masks[i] if masks else None)
                           for i,p in enumerate(characters)],
            "backgrounds": [image_asset(root, p) for p in backgrounds],
            "reference": video_profile(root, reference) if reference else None}


def render_media(root, media):
    def texture(record):
        key = record["texture"]
        if not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError("Invalid production texture identifier.")
        path = Path(record["path"]) if record.get("path") else asset_dir(root) / (key + ".png")
        if not path.exists() or digest(path) != key:
            raise ValueError("Production texture missing or changed; supply the source images again.")
        return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()
    return {role: [texture(record) for record in media[role]] for role in ("characters", "backgrounds")} | {
        "beats": (media.get("reference") or {}).get("beats", [])}


def apply_pacing(prepared, reference):
    """Map reference edit spans onto silent teaching beats without reordering facts."""
    if not reference or prepared["speech"]:
        return
    spans = [b["start"] for b in reference["beats"]] + [1.]
    scenes = prepared["timeline"]
    fps = prepared["options"]["fps"]
    total = round(scenes[-1]["end"] * fps)
    n, m = len(scenes), len(spans)-1
    def position(i):
        k = i*m/n
        j = min(m-1, int(k))
        return spans[j] + (k-j)*(spans[j+1]-spans[j])
    floor = min(round(2*fps), total//n)
    bounds = [i*floor + round(position(i)*(total-n*floor)) for i in range(n+1)]
    for scene, start, end in zip(scenes, bounds, bounds[1:]):
        scene.update(start=start/fps, end=end/fps,
                     speech_start=start/fps+.35, speech_end=start/fps+.35)
