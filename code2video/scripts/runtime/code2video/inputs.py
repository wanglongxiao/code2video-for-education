"""Bounded topic, question, PDF and image normalization with immutable provenance."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
from pathlib import Path
import re
import time

import pymupdf
from PIL import Image, ImageOps, ImageDraw
from .runtime import cache_directory


@dataclass
class Source:
    kind: str
    sha256: str
    text: str = ""
    asset: str | None = None
    asset_sha256: str | None = None
    pages: list[int] | None = None
    query: str | None = None
    seconds: float = 0

    def payload(self):
        return asdict(self)


def bounded_text(text):
    text = text.strip()
    if not text or len(text) > 6000:
        raise ValueError("Supply readable input of 1–6000 characters; select a smaller problem.")
    return text


def selected_pages(selection, count):
    if not selection:
        return None
    pages = set()
    for part in selection.split(","):
        if not re.fullmatch(r"\d+(?:-\d+)?", part.strip()):
            raise ValueError("Pages must be one-based numbers or ranges, such as 2,4-5.")
        ends = list(map(int, part.strip().split("-")))
        first, last = ends[0], ends[-1]
        if not 1 <= first <= last <= count or last - first > 3:
            raise ValueError("Select at most four valid PDF pages.")
        pages.update(range(first, last + 1))
    if len(pages) > 4:
        raise ValueError("Select at most four PDF pages per problem.")
    return sorted(pages)


def normalize(root: Path, *, topic=None, question=None, path=None, pages=None, query=None):
    started = time.monotonic()
    if sum(item is not None for item in (topic, question, path)) != 1:
        raise ValueError("Choose exactly one topic, question or input file.")
    if not path:
        if pages or query:
            raise ValueError("Page selection and query require a PDF input.")
        text = bounded_text(topic if topic is not None else question)
        return Source("topic" if topic is not None else "question",
                      hashlib.sha256(text.encode()).hexdigest(), text=text,
                      seconds=time.monotonic() - started)
    path = Path(path).expanduser().resolve()
    if not path.is_file() or not 0 < path.stat().st_size <= 20 * 1024 * 1024:
        raise ValueError("Input must be an existing nonempty file of at most 20 MiB.")
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    suffix = path.suffix.lower()
    directory = cache_directory(root) / "code2video" / "inputs" / sha
    directory.mkdir(parents=True, exist_ok=True)
    original = directory / f"source{suffix}"
    original.write_bytes(raw)
    source = Source("file", sha, query=query)
    if suffix in {".txt", ".md"}:
        if pages or query:
            raise ValueError("Page selection and query require a PDF input.")
        source.kind, source.text = "question", bounded_text(raw.decode("utf-8"))
    elif suffix == ".pdf":
        try:
            document = pymupdf.open(original)
        except Exception as error:
            raise ValueError("The PDF cannot be opened; provide a readable document.") from error
        with document:
            if document.needs_pass or not document.page_count:
                raise ValueError("Supply an unlocked, nonempty PDF.")
            chosen = selected_pages(pages, document.page_count)
            if chosen is None and document.page_count > 4:
                if not query:
                    raise ValueError("Long PDFs require --pages or --query; no pages were discarded.")
                words = re.findall(r"\w+", query.casefold())
                if not words or document.page_count > 200:
                    raise ValueError("Select pages explicitly for this PDF.")
                scores = []
                for i, page in enumerate(document):
                    counts = [page.get_text().casefold().count(word) for word in words]
                    scores.append((sum(counts) if all(counts) else 0, i + 1))
                chosen = sorted(i for score, i in scores if score > 0)
                if not chosen or len(chosen) > 4:
                    raise ValueError("The query must identify 1–4 pages; use --pages to narrow it.")
            source.pages = chosen or list(range(1, document.page_count + 1))
            texts, images, vision = [], [], False
            for number in source.pages:
                page = document[number - 1]
                text = page.get_text().strip()
                texts.append(f"Page {number}:\n{text}")
                vision |= len(text) < 15 or bool(page.get_images()) or bool(page.get_drawings())
            source.text = bounded_text("\n\n".join(texts))
            source.kind = "pdf-text"
            if vision:
                for number in source.pages:
                    page = document[number - 1]
                    scale = min(2, 1600 / max(page.rect.width, page.rect.height))
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
                    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    image.thumbnail((1600, 1600))
                    images.append((number, image))
                source.kind = "pdf-vision"
                width = max(image.width for _, image in images)
                height = sum(image.height + 40 for _, image in images)
                if height > 5000:
                    raise ValueError("Selected scanned pages are too large; select fewer pages.")
                sheet = Image.new("RGB", (width, height), "white")
                y = 0
                for number, image in images:
                    ImageDraw.Draw(sheet).text((10, y + 8), f"Source page {number}", fill="black")
                    sheet.paste(image, (0, y + 40))
                    y += image.height + 40
                target = directory / ("vision-" + hashlib.sha256(
                    str(source.pages).encode()).hexdigest()[:16] + ".png")
                sheet.save(target)
                source.asset = str(target.resolve())
                source.asset_sha256 = hashlib.sha256(target.read_bytes()).hexdigest()
    elif suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        if pages or query:
            raise ValueError("Page selection and query require a PDF input.")
        try:
            with Image.open(original) as image:
                if image.width * image.height > 20_000_000:
                    raise ValueError("Image exceeds 20 million pixels; crop the problem first.")
                image = ImageOps.exif_transpose(image).convert("RGB")
                if max(image.size) > 2200:
                    raise ValueError("Image exceeds 2200 pixels; crop or resize it explicitly.")
                target = directory / "vision.png"
                image.save(target)
        except (OSError, Image.DecompressionBombError) as error:
            raise ValueError("Supply a readable image of the complete problem.") from error
        source.kind, source.asset = "image", str(target.resolve())
        source.asset_sha256 = hashlib.sha256(target.read_bytes()).hexdigest()
    else:
        raise ValueError("Supported files: UTF-8 TXT/MD, PDF, PNG, JPEG and WEBP.")
    source.seconds = time.monotonic() - started
    return source
