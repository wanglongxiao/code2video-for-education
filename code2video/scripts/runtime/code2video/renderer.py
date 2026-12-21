"""Aspect-aware Pillow graphics, precise math, and gentle frame animation."""
from __future__ import annotations

from functools import lru_cache
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
from .contracts import Lesson, VideoOptions

PALETTES = {
    "warm": {"bg": "#FFF7EC", "ink": "#293548", "accent": "#D46D35", "soft": "#F3E4CE",
             "blue": "#3789A2", "coral": "#E48D5F", "green": "#448B70"},
    "neutral": {"bg": "#F2F5F8", "ink": "#23344D", "accent": "#536EC2", "soft": "#DFE6EF",
                "blue": "#387EBC", "coral": "#D67564", "green": "#438B76"},
    "cool": {"bg": "#EDF5FA", "ink": "#193448", "accent": "#237EA1", "soft": "#DCEAF3",
             "blue": "#2385A9", "coral": "#C87751", "green": "#398D83"},
}
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


@lru_cache(maxsize=150)
def font(size, bold=False, multilingual=False):
    configured = os.environ.get("CODE2VIDEO_FONT")
    if configured:
        return ImageFont.truetype(configured, max(8, round(size)))
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf" if multilingual else BOLD if bold else FONT,
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    ]
    for selected in candidates:
        try:
            return ImageFont.truetype(selected, max(8, round(size)))
        except OSError:
            continue
    raise ValueError("Install Arial/DejaVu/Liberation or set CODE2VIDEO_FONT to a matching font.")


def wrap(draw, text, face, width):
    # Preserve words; CJK or long words are split only when they cannot fit.
    words = text.split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=face) <= width:
            current = candidate
            continue
        if current:
            lines.append(current)
            current = ""
        for char in word:
            candidate = current + char
            if current and draw.textlength(candidate, font=face) > width:
                lines.append(current)
                current = char
            else:
                current = candidate
    if current:
        lines.append(current)
    return lines or [""]


@lru_cache(maxsize=2048)
def text_layout(text, width, height, size, bold, align, configured_font):
    """Cache exact line breaks and glyph positions, never animation state."""
    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    multilingual = any(ord(char) > 0x400 for char in text)
    for point in range(round(size), 7, -1):
        face = (ImageFont.truetype(configured_font, max(8, point)) if configured_font
                else font(point, bold, multilingual))
        lines = wrap(draw, text, face, width)
        line_height = round(point * 1.3)
        if len(lines) * line_height <= height:
            break
    else:
        raise ValueError("Text cannot fit in the available region.")
    positions = tuple((line, 0 if align == "left" else
                       (width - draw.textlength(line, font=face)) / 2,
                       index * line_height) for index, line in enumerate(lines))
    return face, positions


def fitted_text(draw, text, box, color, size=32, bold=False, align="left"):
    x, y, w, h = box
    face, positions = text_layout(text, w, h, size, bold, align,
                                  os.environ.get("CODE2VIDEO_FONT"))
    for line, left, top in positions:
        draw.text((x + left, y + top), line, font=face, fill=color)


class Renderer:
    def __init__(self, lesson: Lesson, options: VideoOptions, illustration: Path):
        self.lesson, self.options = lesson, options.resolved()
        self.output_size = self.options.dimensions()
        factor = 720 / min(self.output_size)
        self.w, self.h = [round(value * factor) for value in self.output_size]
        self.p = PALETTES[self.options.tone]
        self.illustration = Image.open(illustration).convert("RGB")
        self.bases = {}

    def layout(self):
        w, h = self.w, self.h
        margin = 32
        header = 140
        caption = min(180, max(110, h * .16))
        if w / h >= 1.3:
            side = min(310, w * .24)
            art = (margin, header + 20, side - margin, h - header - caption - 58)
            math_box = (side + 28, header, w - side - 2 * margin - 28, h - header - caption - 22)
        else:
            art_height = min(240, h * .2)
            art = (margin, header + 8, w - 2 * margin, art_height)
            math_box = (margin, header + art_height + 32, w - 2 * margin,
                        h - header - art_height - caption - 66)
        return art, math_box, (margin, h - caption - 12, w - 2 * margin, caption - 15)

    def base(self, index):
        if index in self.bases:
            return self.bases[index].copy()
        canvas = Image.new("RGB", (self.w, self.h), self.p["bg"])
        d = ImageDraw.Draw(canvas)
        p, w, h = self.p, self.w, self.h
        d.rounded_rectangle((32, 25, 245, 54), radius=14, fill=p["soft"])
        fitted_text(d, f"{self.lesson.level.upper()} MATH", (44, 29, 190, 22), p["accent"], 15, True)
        fitted_text(d, self.lesson.title, (32, 70, w - 64, 56), p["ink"], 36, True)
        art, math_box, caption = self.layout()
        x, y, aw, ah = [round(v) for v in art]
        crop = ImageOps.fit(self.illustration, (aw, ah), method=Image.Resampling.LANCZOS)
        mask = Image.new("L", (aw, ah))
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, aw, ah), radius=22, fill=255)
        canvas.paste(crop, (x, y), mask)
        x, y, mw, mh = math_box
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((x, y, x + mw, y + mh), radius=24, fill="white",
                            outline=p["soft"], width=2)
        scene = self.lesson.scenes[index]
        fitted_text(d, f"{index + 1:02d}   {scene.title}", (x + 22, y + 16, mw - 44, 56),
                    p["accent"], 27, True)
        cx, cy, cw, ch = caption
        d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=18, fill=p["soft"])
        fitted_text(d, scene.narration, (cx + 22, cy + 13, cw - 44, ch - 22), p["ink"], 24)
        self.bases[index] = canvas
        return canvas.copy()

    def frame(self, index, elapsed, scene_duration, t):
        canvas = self.base(index)
        d = ImageDraw.Draw(canvas)
        _, (x, y, w, h), _ = self.layout()
        scene = self.lesson.scenes[index]
        top = y + 82
        bottom = y + h - 92
        area = (x + 24, top, w - 48, max(40, bottom - top))
        progress = min(1, max(0, elapsed / 1.4))
        if scene.visual == "fractions":
            self.fractions(d, area, scene.stage, progress, scene.values)
        elif scene.visual == "triangle":
            self.triangle(d, area, scene.stage, progress, scene.values)
        elif scene.visual == "derivative":
            self.derivative(d, area, scene.stage, elapsed, scene.values)
        elif scene.visual in {"number_line", "bars"}:
            self.data_visual(d, area, scene)
        else:
            fitted_text(d, scene.narration, area, self.p["ink"], 30, align="center")
        fitted_text(d, scene.equation, (x + 24, y + h - 78, w - 48, 62),
                    self.p["ink"], 34, True, "center")
        bar_width = (self.w - 64) / len(self.lesson.scenes)
        for step in range(len(self.lesson.scenes)):
            left = 32 + step * bar_width
            d.rounded_rectangle((left, self.h - 8, left + bar_width - 5, self.h - 4), radius=2,
                                fill=self.p["accent"] if step <= index else self.p["soft"])
        if canvas.size != self.output_size:
            canvas = canvas.resize(self.output_size, Image.Resampling.LANCZOS)
        return canvas

    def fractions(self, d, area, stage, progress, values):
        x, y, w, h = area
        p = self.p
        left, right = values or [.5, .25]
        result = left + right
        vals = [left, right, result] if stage >= 3 else [left, right]
        if stage == 5:
            vals = [.25, .25, .5] if not values else [left, right, result]
        radius = min(h * .32, w / (len(vals) * 2.8), 95)
        cy = y + h * .43
        for i, value in enumerate(vals):
            cx = x + w * (i + .5) / len(vals)
            bounds = (cx - radius, cy - radius, cx + radius, cy + radius)
            d.ellipse(bounds, fill="#FFF3CF", outline=p["coral"], width=3)
            d.pieslice(bounds, -90, -90 + 360 * min(value, 1) * progress,
                       fill=p["coral"] if i < 2 else p["green"], outline=p["ink"], width=2)
            pieces = 4 if stage >= 2 or i == 1 else 2
            for segment in range(pieces):
                angle = 2 * math.pi * segment / pieces - math.pi / 2
                d.line((cx, cy, cx + radius * math.cos(angle), cy + radius * math.sin(angle)),
                       fill="white", width=3)
            label = (["1/2", "1/4", "3/4"][i] if stage < 2
                     else ["2/4", "1/4", "3/4"][i])
            if values:
                label = f"{value:g}"
            if stage == 5 and not values:
                label = ["1/4", "1/4", "2/4"][i]
            fitted_text(d, label, (cx - radius, cy + radius + 12, radius * 2, 44),
                        p["ink"], 32, True, "center")
            if i < len(vals) - 1:
                sign = "=" if i == 1 else "+"
                fitted_text(d, sign, (cx + w / len(vals) / 2 - 15, cy - 20, 30, 42),
                            p["accent"], 31, True, "center")

    def triangle(self, d, area, stage, progress, values):
        x, y, w, h = area
        p = self.p
        a, b = values or [3., 4.]
        c = math.hypot(a, b)
        # Same scale on both legs preserves the true right-triangle geometry.
        unit = min(w * .44 / b, h * .74 / a)
        ax, ay = x + w * .46, y + h * .85
        bx, by = ax + b * unit, ay
        cx, cy = ax, ay - a * unit
        d.polygon([(ax, ay), (bx, by), (cx, cy)], fill=p["soft"])
        d.line([(cx, cy), (ax, ay)], fill=p["blue"], width=5)
        d.line([(ax, ay), (bx, by)], fill=p["coral"], width=5)
        d.line([(cx, cy), (bx, by)], fill=p["green"], width=5)
        d.line([(ax, ay - 18), (ax + 18, ay - 18), (ax + 18, ay)], fill=p["ink"], width=2)
        fitted_text(d, f"a = {a:g}", (ax - 100, (ay + cy) / 2 - 16, 95, 38),
                    p["blue"], 24, True, "center")
        fitted_text(d, f"b = {b:g}", ((ax + bx) / 2 - 65, ay + 10, 130, 38),
                    p["coral"], 24, True, "center")
        fitted_text(d, f"c = {c:g}" if stage >= 3 else "c = ?", ((bx + cx) / 2 + 15,
                     (by + cy) / 2 - 40, 130, 40), p["green"], 25, True)
        if stage >= 1:
            # Accurate area squares use a common scale, placed separately for legibility.
            square_scale = min(w * .15 / c, h * .68 / (a + b + c))
            top = y + 4
            for i, (side, color) in enumerate([(a, p["blue"]), (b, p["coral"]), (c, p["green"])]):
                left = x + 8
                edge = side * square_scale * max(.05, progress)
                d.rectangle((left, top, left + edge, top + edge), fill=color)
                fitted_text(d, f"{side:g}² = {side * side:g}", (left + side * square_scale + 12,
                              top + side * square_scale / 2 - 14, w * .16, 32), color, 19, True)
                top += side * square_scale + h * .07

    def derivative(self, d, area, stage, elapsed, values):
        x, y, w, h = area
        p = self.p
        x0 = values[0] if values else 3. if stage == 5 else 2.
        maxx, maxy = max(4., x0 + 2), max(12., (x0 + 1.5) ** 2)
        left, top, gw, gh = x + 48, y + 12, w - 90, h - 46
        def point(a, b):
            return left + a / maxx * gw, top + gh - b / maxy * gh
        for tick in range(1, int(maxy) + 1):
            if tick % 2 == 0:
                d.line([point(0, tick), point(maxx, tick)], fill=p["soft"], width=1)
        d.line([point(0, maxy), point(0, 0), point(maxx, 0)], fill=p["ink"], width=2)
        for tick in range(int(maxx) + 1):
            px, py = point(tick, 0)
            fitted_text(d, str(tick), (px - 12, py + 4, 25, 22), p["ink"], 16, align="center")
        curve = [point(a, a * a) for a in [i * min(maxx, math.sqrt(maxy)) / 140 for i in range(141)]]
        d.line(curve, fill=p["blue"], width=4)
        fitted_text(d, "y = x²", (left + gw * .7, top + 4, gw * .25, 30), p["blue"], 22, True)
        if stage >= 1:
            h_delta = (max(.06, 1.3 * math.exp(-elapsed / 2.7)) if stage in {2, 3}
                       else 1.1 if stage == 1 else 0)
            slope = 2 * x0 + h_delta
            # Clip the line to the graph area mathematically.
            xmin = max(0, x0 - x0 * x0 / slope)
            xmax = min(maxx, x0 + (maxy - x0 * x0) / slope)
            d.line([point(xmin, x0 * x0 + slope * (xmin - x0)),
                    point(xmax, x0 * x0 + slope * (xmax - x0))], fill=p["coral"], width=3)
            for a in [x0, x0 + h_delta]:
                px, py = point(a, a * a)
                d.ellipse((px - 6, py - 6, px + 6, py + 6), fill=p["accent"], outline="white", width=2)
            fitted_text(d, f"h = {h_delta:.2f}    slope = {slope:.2f}", (left + 8, top + gh * .08,
                          gw * .6, 55), p["coral"], 22, True)
        px, py = point(x0, x0 * x0)
        d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=p["ink"])
        fitted_text(d, f"({x0:g}, {x0 * x0:g})", (px + 8, py + 9, 110, 32), p["ink"], 19, True)

    def data_visual(self, d, area, scene):
        x, y, w, h = area
        vals = scene.values
        if scene.visual == "number_line":
            lo, hi = min(vals), max(vals)
            if lo == hi:
                hi = lo + 1
            d.line((x + 20, y + h / 2, x + w - 20, y + h / 2), fill=self.p["ink"], width=3)
            for val in vals:
                px = x + 20 + (w - 40) * (val - lo) / (hi - lo)
                d.ellipse((px - 6, y + h / 2 - 6, px + 6, y + h / 2 + 6), fill=self.p["accent"])
                fitted_text(d, f"{val:g}", (px - 30, y + h / 2 + 15, 60, 34),
                            self.p["ink"], 21, align="center")
        else:
            peak = max(vals) or 1
            for i, val in enumerate(vals):
                bw = w / len(vals)
                bh = val / peak * h * .75
                d.rectangle((x + i * bw + 8, y + h - bh - 30, x + (i + 1) * bw - 8, y + h - 30),
                            fill=self.p["accent"])
                fitted_text(d, f"{val:g}", (x + i * bw, y + h - 26, bw, 28),
                            self.p["ink"], 20, align="center")

    @staticmethod
    def contact_sheet(paths, destination):
        if not paths:
            return
        sheet = Image.new("RGB", (960, 280 * math.ceil(len(paths) / 3)), "white")
        for i, path in enumerate(paths):
            tile = ImageOps.contain(Image.open(path).convert("RGB"), (320, 260))
            sheet.paste(tile, ((i % 3) * 320 + (320 - tile.width) // 2,
                               (i // 3) * 280 + 10))
        sheet.save(destination, quality=90)
