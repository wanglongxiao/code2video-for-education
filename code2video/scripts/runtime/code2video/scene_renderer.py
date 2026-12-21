"""One-room teaching scenes with animated content attached to physical surfaces."""
from __future__ import annotations

from functools import lru_cache
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from .contracts import Lesson, VideoOptions
from .renderer import Renderer, fitted_text, font
from .scene_layout import SceneLayout
from .visuals.art_direction import shot_for
from .visuals.tabletop import MOTION_START, TableProjection, composite_demo, motion_window


def perspective_coefficients(destination, width, height):
    """Solve the inverse homography from a physical quad to a clean drawing plane."""
    source = [(0, 0), (width, 0), (width, height), (0, height)]
    rows = []
    for (x, y), (u, v) in zip(destination, source):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y, u])
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y, v])
    for column in range(8):
        pivot = max(range(column, 8), key=lambda row: abs(rows[row][column]))
        if abs(rows[pivot][column]) < 1e-9:
            raise ValueError("Physical surface has no usable area.")
        rows[column], rows[pivot] = rows[pivot], rows[column]
        divisor = rows[column][column]
        rows[column] = [value / divisor for value in rows[column]]
        for row in range(8):
            if row != column:
                factor = rows[row][column]
                rows[row] = [a - factor * b for a, b in zip(rows[row], rows[column])]
    return tuple(row[-1] for row in rows)


@lru_cache(maxsize=48)
def surface_projection(size, content_size, quad):
    pixels = [(x * size[0], y * size[1]) for x, y in quad]
    # Only process the physical surface's bounding box. Keep two pixels for bicubic edges.
    left = max(0, math.floor(min(x for x, y in pixels)) - 2)
    top = max(0, math.floor(min(y for x, y in pixels)) - 2)
    right = min(size[0], math.ceil(max(x for x, y in pixels)) + 2)
    bottom = min(size[1], math.ceil(max(y for x, y in pixels)) + 2)
    coefficients = perspective_coefficients([(x - left, y - top) for x, y in pixels], *content_size)
    return (left, top), (right - left, bottom - top), coefficients


def place_on_surface(canvas, content, quad):
    position, size, coefficients = surface_projection(canvas.size, content.size, tuple(map(tuple, quad)))
    projected = content.transform(size, Image.Transform.PERSPECTIVE, coefficients,
                                  Image.Resampling.BICUBIC, fillcolor=(0, 0, 0, 0))
    canvas.alpha_composite(projected, position)


def ease(value):
    value = max(0, min(1, value))
    return 1 - (1 - value) ** 3


def caption_chunks(text, limit=86):
    """Keep paragraph captions readable; timing remains proportional, not word aligned."""
    tokens = re.findall(r"\S+\s*", text)
    chunks, current = [], ""
    for token in tokens:
        # A no-space script needs shorter chunks to account for full-width glyphs.
        width = 38 if any(ord(char) > 0x2E80 for char in token) else limit
        while len(token) > width:
            if current:
                chunks.append(current.strip())
                current = ""
            chunks.append(token[:width].strip())
            token = token[width:]
        if current and len(current) + len(token) > width:
            chunks.append(current.strip())
            current = ""
        current += token
    if current.strip():
        chunks.append(current.strip())
    return chunks or [text]


class SceneRenderer(Renderer):
    def __init__(self, lesson: Lesson, options: VideoOptions, artwork: dict[str, Path], layout=None):
        super().__init__(lesson, options, next(iter(artwork.values())))
        self.placements = SceneLayout.model_validate(layout or {})
        self.backgrounds = {
            shot: ImageOps.fit(Image.open(path).convert("RGBA"), (self.w, self.h),
                               method=Image.Resampling.LANCZOS)
            for shot, path in artwork.items()
        }
        self.opaque_backgrounds = {shot: image.getextrema()[3] == (255, 255)
                                   for shot, image in self.backgrounds.items()}
        self.board_size = (1500, 960)
        corners = [(x * self.w, y * self.h) for x, y in self.placements.desk.board]
        board_width = math.dist(corners[0], corners[1]) + math.dist(corners[2], corners[3])
        board_height = math.dist(corners[0], corners[3]) + math.dist(corners[1], corners[2])
        self.easel_size = (max(400, min(1900, round(960 * board_width / board_height))), 960)
        self.surface_cache = {}
        self.board_cache = {}
        self.caption_cache = {}
        self.frame_cache = {}
        self.math_surface_cache = {}
        self.speech_durations = {}
        self.scene_durations = {}
        self.demo_base = None
        self.table = (TableProjection(self.placements.desk.desk, (self.w, self.h))
                      if "desk" in artwork and self.placements.desk.desk else None)
        self.caption_parts = [caption_chunks(scene.narration) for scene in lesson.scenes]
        self.stats = {"frames_reused": 0, "surface_composites": 0, "spatial_board_projections": 0}

    def shot_for(self, index):
        return shot_for(self.lesson.scenes[index], index)

    def demo_window(self, index):
        scene = self.lesson.scenes[index]
        return motion_window(scene.demonstration, self.demo_duration(index))

    def demo_duration(self, index):
        return self.speech_durations.get(index, max(.1, self.scene_durations.get(index, 7.7) - .7))

    def desk_equation(self, scene, index, elapsed):
        if scene.demonstration and scene.steps:
            cue, span = self.demo_window(index)
            if elapsed < MOTION_START + cue + span * .75:
                return scene.steps[0]
        return scene.equation

    def board(self, index, elapsed, shot):
        scene = self.lesson.scenes[index]
        if shot == "classroom" and scene.visual == "triangle" and index in self.board_cache:
            canvas = self.board_cache[index].copy()
            self.triangle_pointer(ImageDraw.Draw(canvas), (70, 230, 1360, 450), elapsed, scene.values)
            return canvas
        p = self.p
        size = self.easel_size if shot == "desk" and scene.demonstration else self.board_size
        canvas = Image.new("RGBA", size)
        d = ImageDraw.Draw(canvas)
        ink = p["ink"]
        if shot == "desk":
            # The small easel board carries one legible equation.
            width = size[0]
            fitted_text(d, scene.title, (width * .05, 130, width * .90, 170), p["accent"], 72, True, "center")
            fitted_text(d, self.desk_equation(scene, index, elapsed),
                        (width * .05, 410, width * .90, 280), ink, 125 if scene.demonstration else 115,
                        True, "center")
            return canvas
        fitted_text(d, f"{index + 1:02d}  {scene.title}", (65, 55, 1370, 130),
                    p["accent"], 64, True)
        d.line((70, 210, 1430, 210), fill=(*Image.new("RGB", (1, 1), p["accent"]).getpixel((0, 0)), 100),
               width=4)
        if scene.visual == "fractions":
            progress = ease((elapsed - .35) / 1.2)
            self.board_fractions(d, scene.stage, progress, scene.values)
        elif scene.visual == "triangle":
            area = (70, 230, 1360, 450)
            self.teaching_triangle(d, area, scene.stage, ease((elapsed - .35) / 1.4), scene.values)
        elif scene.visual == "derivative":
            self.calculus_derivative(d, scene.stage, elapsed, scene.values)
        elif scene.visual == "integral":
            self.calculus_integral(d, scene.stage, elapsed, scene.values)
        elif scene.visual in {"bars", "number_line"}:
            self.animated_data(d, (70, 240, 1360, 450), scene, elapsed)
        elif scene.visual == "multiplication_table":
            self.multiplication_board(d, index, elapsed)
        elif scene.visual == "trigonometry":
            self.trigonometry_board(d, scene, elapsed)
        elif scene.visual == "solution_steps":
            self.solution_board(d, scene, elapsed)
        elif scene.visual in {"continental_drift", "oxidation", "diagram"}:
            from .subject_renderer import draw_subject
            draw_subject(d, scene, elapsed, self.p)
        else:
            count = math.ceil(len(scene.narration) * ease((elapsed - .35) / 1.2))
            fitted_text(d, scene.narration[:count], (90, 250, 1320, 380), ink, 55)
        equation = scene.equation
        if scene.visual == "multiplication_table" and scene.stage == 0:
            active, alpha = self.multiplication_state(index, elapsed)
            if active >= 0:
                left, right, product = self.multiplication_facts(int(scene.values[0]))[active]
                equation = f"{left} × {right} = {product}"
        fitted_text(d, equation, (65, 760, 1370, 150), ink,
                    90 if scene.visual == "multiplication_table" else 78, True, "center")
        if scene.visual == "triangle":
            if scene.stage == 0 or elapsed >= 1.75:
                self.board_cache[index] = canvas.copy()
            self.triangle_pointer(d, (70, 230, 1360, 450), elapsed, scene.values)
        return canvas

    def solution_board(self, d, scene, elapsed):
        """Reveal complete equations in order and trace the active transformation."""
        active = min(len(scene.steps) - 1, max(0, int((elapsed - .35) / 1.05)))
        for index, step in enumerate(scene.steps):
            if elapsed < .35 + index * 1.05:
                break
            y = 270 + index * 110
            progress = ease((elapsed - .35 - index * 1.05) / .7)
            if index == active:
                d.rounded_rectangle((95, y, 1395, y + 95), radius=20,
                                    fill=(*Image.new("RGB", (1, 1), self.p["accent"]).getpixel((0, 0)), 30))
            fitted_text(d, step, (125, y + 5, 1240, 80), self.p["ink"], 64, True, "center")
            d.line((140, y + 92, 140 + 1210 * progress, y + 92),
                   fill=self.p["accent"], width=5)

    def trigonometry_board(self, d, scene, elapsed):
        """Turn a radius, trace its arc and grow the exact sine/cosine projections."""
        cx, cy, radius = 650, 475, 195
        # Compensate for the measured board's different horizontal/vertical pixel scales.
        quad = [(x * self.w, y * self.h) for x, y in self.placements.classroom.board]
        width = (math.dist(quad[0], quad[1]) + math.dist(quad[3], quad[2])) / 2
        height = (math.dist(quad[0], quad[3]) + math.dist(quad[1], quad[2])) / 2
        horizontal_scale = (height / self.board_size[1]) / (width / self.board_size[0])
        radius = min(radius, 350 / horizontal_scale)
        rx = radius * horizontal_scale
        progress = ease((elapsed - .35) / 2.6)
        angle = math.radians(scene.values[0]) * progress
        x, y = cx + rx * math.cos(angle), cy - radius * math.sin(angle)
        d.ellipse((cx - rx, cy - radius, cx + rx, cy + radius),
                  outline=self.p["ink"], width=4)
        d.line((cx - rx - 25, cy, cx + rx + 45, cy), fill=self.p["ink"], width=3)
        d.line((cx, cy + radius + 25, cx, cy - radius - 25), fill=self.p["ink"], width=3)
        d.line((cx, cy, x, y), fill=self.p["accent"], width=9)
        d.arc((cx - 65 * horizontal_scale, cy - 65, cx + 65 * horizontal_scale, cy + 65),
              -math.degrees(angle), 0, fill=self.p["accent"], width=5)
        d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=self.p["accent"])
        if scene.stage >= 1:
            d.line((cx, cy, x, cy), fill="#198C88", width=9)
            d.line((x, cy, x, y), fill="#D05A45", width=9)
            fitted_text(d, "cos θ", (850, 590, 360, 65), "#198C88", 52, True)
            fitted_text(d, "sin θ", (925, 390, 360, 65), "#D05A45", 52, True)
        fitted_text(d, f"θ = {math.degrees(angle):.0f}°", (1000, 285, 380, 70),
                    self.p["accent"], 58, True)

    @staticmethod
    def multiplication_facts(row):
        if not isinstance(row, int) or isinstance(row, bool) or not 1 <= row <= 9:
            raise ValueError("A multiplication row must be an integer from 1 to 9.")
        return [(factor, row, factor * row) for factor in range(1, row + 1)]

    def multiplication_state(self, index, elapsed):
        """Measure scene speech as a whole; individual fact timing is proportional."""
        scene = self.lesson.scenes[index]
        if elapsed < .35:
            return (-1, 0)
        if scene.stage == 1:
            return (min(9, int((elapsed - .35) / .45) + 1), 255)
        if scene.stage == 2:
            return (min(3, int((elapsed - .35) / .75) + 1), 255)
        row = int(scene.values[0])
        duration = self.speech_durations.get(index, row * 1.2)
        period = max(.1, duration / row)
        active = min(row - 1, int((elapsed - .35) / period))
        age = elapsed - .35 - active * period
        fade = round(ease(age / min(.4, period * .45)) * 255)
        return active, fade

    def multiplication_board(self, d, index, elapsed):
        scene = self.lesson.scenes[index]
        row = int(scene.values[0])
        active, fade = self.multiplication_state(index, elapsed)
        if scene.stage == 2:
            for group in range(3):
                x = 180 + group * 445
                for piece in range(3):
                    y = 295 + piece * 132
                    color = self.p["coral"] if group < active else "#DDD5C6"
                    d.ellipse((x - 43, y - 43, x + 43, y + 43), fill=color,
                              outline=self.p["accent"] if group < active else "#CBBFAE", width=4)
                fitted_text(d, "3", (x - 75, 675, 150, 70), self.p["ink"], 58, True, "center")
            return
        if scene.stage == 1:
            left, top, cell_w, cell_h = 90, 250, 135, 48
            face = font(44, True)
            d.text((left, top), "×", anchor="mm", font=face, fill=self.p["accent"])
            for factor in range(1, 10):
                d.text((left + factor * cell_w, top), str(factor), anchor="mm",
                       font=face, fill=self.p["accent"])
            for multiplier in range(1, 10):
                y = top + multiplier * cell_h
                d.text((left, y), str(multiplier), anchor="mm", font=face, fill=self.p["accent"])
                for factor, _, product in self.multiplication_facts(multiplier):
                    x = left + factor * cell_w
                    color = self.p["soft"] if multiplier <= active else (255, 255, 255, 30)
                    d.rounded_rectangle((x - 57, y - 21, x + 57, y + 21),
                                        radius=8, fill=color)
                    if multiplier <= active:
                        d.text((x, y), str(product), anchor="mm", font=face, fill=self.p["ink"])
            return
        columns = min(3, row)
        rows = math.ceil(row / columns)
        cell_w, cell_h = 1340 / columns, min(155, 480 / rows)
        top = 265 + (480 - rows * cell_h) / 2
        for index_in_row, (factor, multiplier, product) in enumerate(self.multiplication_facts(row)):
            x = 80 + (index_in_row % columns) * cell_w
            y = top + (index_in_row // columns) * cell_h
            current = index_in_row == active
            complete = index_in_row < active
            fill = (*Image.new("RGB", (1, 1), self.p["accent"]).getpixel((0, 0)),
                    60 if current else 20 if complete else 0)
            d.rounded_rectangle((x, y, x + cell_w - 18, y + cell_h - 20),
                                radius=16, fill=fill,
                                outline=self.p["accent"] if current else "#D6CABB", width=4 if current else 2)
            text = f"{factor} × {multiplier} = {product}" if complete or current and fade > 90 else \
                   f"{factor} × {multiplier} = ?"
            fitted_text(d, text, (x + 13, y + 30, cell_w - 44, cell_h - 47),
                        self.p["ink"] if complete or current else "#A8A091",
                        73, True, "center")

    def teaching_triangle(self, d, area, stage, progress, values):
        """Use board-scale labels rather than the smaller legacy page labels."""
        x, y, w, h = area
        a, b = values or [3., 4.]
        c = math.hypot(a, b)
        unit = min(w * .44 / b, h * .74 / a)
        ax, ay = x + w * .46, y + h * .85
        bx, by, cx, cy = ax + b * unit, ay, ax, ay - a * unit
        d.polygon([(ax, ay), (bx, by), (cx, cy)], fill=self.p["soft"])
        for start, end, color in [((cx, cy), (ax, ay), self.p["blue"]),
                                   ((ax, ay), (bx, by), self.p["coral"]),
                                   ((cx, cy), (bx, by), self.p["green"])]:
            d.line([start, end], fill=color, width=7)
        d.line([(ax, ay - 28), (ax + 28, ay - 28), (ax + 28, ay)], fill=self.p["ink"], width=4)
        fitted_text(d, f"a = {a:g}", (ax - 240, (ay + cy) / 2 - 38, 220, 85),
                    self.p["blue"], 60, True, "center")
        fitted_text(d, f"b = {b:g}", ((ax + bx) / 2 - 140, ay + 12, 280, 85),
                    self.p["coral"], 60, True, "center")
        fitted_text(d, f"c = {c:g}" if stage >= 3 else "c = ?",
                    ((bx + cx) / 2 + 30, (by + cy) / 2 - 60, 250, 90),
                    self.p["green"], 60, True)
        if stage >= 1:
            square_scale = min(w * .15 / c, h * .68 / (a + b + c))
            top = y + 4
            for side, color in [(a, self.p["blue"]), (b, self.p["coral"]), (c, self.p["green"])]:
                edge = side * square_scale * max(.05, progress)
                left = x + 8
                d.rectangle((left, top, left + edge, top + edge), fill=color)
                fitted_text(d, f"{side:g}² = {side * side:g}",
                            (left + side * square_scale + 15,
                             top + side * square_scale / 2 - 36, w * .23, 78), color, 55, True)
                top += side * square_scale + h * .07

    def triangle_pointer(self, d, area, elapsed, values):
        """Trace the three physical edges while narration introduces their relationship."""
        if not .35 <= elapsed < 2.95:
            return
        x, y, w, h = area
        a, b = values or [3., 4.]
        unit = min(w * .44 / b, h * .74 / a)
        ax, ay = x + w * .46, y + h * .85
        vertices = [(ax, ay - a * unit), (ax, ay), (ax + b * unit, ay),
                    (ax, ay - a * unit)]
        position = min(2.999, (elapsed - .35) / 2.6 * 3)
        edge, blend = int(position), position % 1
        start, end = vertices[edge], vertices[edge + 1]
        px, py = [s + (e - s) * blend for s, e in zip(start, end)]
        d.ellipse((px - 13, py - 13, px + 13, py + 13), fill=self.p["accent"],
                  outline="#FFF8EC", width=4)

    def animated_data(self, d, area, scene, elapsed):
        x, y, w, h = area
        if scene.visual == "number_line":
            self.data_visual(d, area, scene)
            lo, hi = min(scene.values), max(scene.values)
            fraction = ease((elapsed - .35) / 2.4) if hi != lo else 0
            px, py = x + 20 + (w - 40) * fraction, y + h / 2
            d.ellipse((px - 13, py - 13, px + 13, py + 13),
                      fill=self.p["coral"], outline="#FFF8EC", width=3)
            return
        peak = max(scene.values) or 1
        for i, value in enumerate(scene.values):
            bw = w / len(scene.values)
            growth = ease((elapsed - .35 - i * .35) / 1.2)
            bh = value / peak * h * .75 * growth
            d.rectangle((x + i * bw + 8, y + h - bh - 30,
                         x + (i + 1) * bw - 8, y + h - 30), fill=self.p["accent"])
            fitted_text(d, f"{value:g}", (x + i * bw, y + h - 26, bw, 28),
                        self.p["ink"], 32, align="center")

    def calculus_axes(self, d, maxx, maxy):
        """A large labelled coordinate system sized for the physical classroom board."""
        left, top, width, height = 135, 265, 1230, 420
        def point(x, y):
            return left + x / maxx * width, top + height - y / maxy * height
        step = max(1, math.ceil(maxy / 6))
        for tick in range(1, int(maxy) + 1):
            if tick % step == 0:
                d.line([point(0, tick), point(maxx, tick)], fill=(*Image.new("RGB", (1, 1),
                       self.p["accent"]).getpixel((0, 0)), 35), width=2)
                px, py = point(0, tick)
                fitted_text(d, f"{tick}", (px - 70, py - 23, 60, 48), self.p["ink"], 40, align="center")
        d.line([point(0, maxy), point(0, 0), point(maxx, 0)], fill=self.p["ink"], width=4)
        for tick in range(int(maxx) + 1):
            px, py = point(tick, 0)
            fitted_text(d, str(tick), (px - 26, py + 10, 52, 48), self.p["ink"], 40, align="center")
        return point

    def calculus_derivative(self, d, stage, elapsed, values):
        x0 = values[0] if values else 3. if stage == 5 else 2.
        maxx, maxy = max(4., x0 + 2), max(12., (x0 + 1.5) ** 2)
        point = self.calculus_axes(d, maxx, maxy)
        curve_end = min(maxx, math.sqrt(maxy))
        revealed = max(1, math.ceil(180 * ease((elapsed - .35) / 1.8)))
        curve = [point(curve_end * i / 180, (curve_end * i / 180) ** 2)
                 for i in range(revealed + 1)]
        d.line(curve, fill=self.p["blue"], width=7)
        fitted_text(d, "y = x²", (1090, 260, 260, 65), self.p["blue"], 50, True)
        if stage >= 1:
            h_delta = (max(.003, 1.1 * math.exp(-elapsed / 2.2)) if stage in {2, 3}
                       else 1.0 if stage == 1 else 0.)
            slope = 2 * x0 + h_delta
            xmin = max(0, x0 - x0 * x0 / slope)
            xmax = min(maxx, x0 + (maxy - x0 * x0) / slope)
            d.line([point(xmin, x0 * x0 + slope * (xmin - x0)),
                    point(xmax, x0 * x0 + slope * (xmax - x0))], fill=self.p["coral"], width=6)
            for x in [x0, x0 + h_delta]:
                px, py = point(x, x * x)
                d.ellipse((px - 10, py - 10, px + 10, py + 10), fill=self.p["accent"],
                          outline="#FFF8EC", width=3)
            fitted_text(d, f"h = {h_delta:.3f}    slope = {slope:.2f}",
                        (185, 278, 780, 65), self.p["coral"], 46, True)
        px, py = point(x0, x0 * x0)
        d.ellipse((px - 8, py - 8, px + 8, py + 8), fill=self.p["ink"])
        fitted_text(d, f"({x0:g}, {x0 * x0:g})", (px + 17, py + 15, 240, 58),
                    self.p["ink"], 43, True)

    @staticmethod
    def integral_sum(upper, rectangles):
        step = upper / rectangles
        return sum((i * step) ** 2 * step for i in range(rectangles))

    def calculus_integral(self, d, stage, elapsed, values):
        upper = values[0] if values else 2.
        maxx, maxy = upper * 1.35, upper * upper * 1.25
        point = self.calculus_axes(d, maxx, maxy)
        green = Image.new("RGB", (1, 1), self.p["green"]).getpixel((0, 0))
        if stage == 1:
            rectangles = 4 + round(min(1, elapsed / 6) * 12)
            step = upper / rectangles
            for index in range(rectangles):
                left, right = index * step, (index + 1) * step
                a, b = point(left, left * left), point(right, 0)
                d.rectangle((a[0], a[1], b[0], b[1]), fill=(*green, 90),
                            outline=(*green, 210), width=3)
            approximation = self.integral_sum(upper, rectangles)
            label = f"{rectangles} left rectangles    sum = {approximation:.3f}"
        else:
            growing_bound = upper * ease((elapsed - .35) / 2.0)
            area = [point(0, 0)] + [point(growing_bound * i / 120, (growing_bound * i / 120) ** 2)
                                         for i in range(121)] + [point(growing_bound, 0)]
            d.polygon(area, fill=(*green, 95))
            label = ("Building the area under the curve" if elapsed < 2.35 else
                     "Exact area = 8/3 ≈ 2.667" if upper == 2 else f"Exact area = {upper ** 3 / 3:.3f}")
        curve_end = min(maxx, math.sqrt(maxy))
        d.line([point(curve_end * i / 180, (curve_end * i / 180) ** 2) for i in range(181)],
               fill=self.p["blue"], width=7)
        d.line([point(upper, 0), point(upper, upper * upper)], fill=self.p["green"], width=4)
        fitted_text(d, label, (180, 265, 920, 65), self.p["green"], 45, True)
        fitted_text(d, "y = x²", (1120, 260, 250, 65), self.p["blue"], 48, True)
        # Label the upper bound even when it is not an integer.
        px, py = point(upper, 0)
        fitted_text(d, f"{upper:g}", (px - 26, py + 10, 52, 48), self.p["green"], 34, True, "center")

    def board_fractions(self, d, stage, progress, values):
        left, right = values or [.5, .25]
        vals = [left, right, left + right] if stage >= 3 else [left, right]
        labels = ["2/4", "1/4", "3/4"] if stage >= 2 else ["1/2", "1/4"]
        if stage == 5 and not values:
            vals, labels = [.25, .25, .5], ["1/4", "1/4", "2/4"]
        if values:
            labels = [f"{v:g}" for v in vals]
        for i, value in enumerate(vals):
            cx = 1500 * (i + .5) / len(vals)
            radius, cy = 145, 435
            circle = (cx - radius, cy - radius, cx + radius, cy + radius)
            d.ellipse(circle, fill=(255, 249, 226, 120), outline=self.p["coral"], width=5)
            d.pieslice(circle, -90, -90 + value * progress * 360,
                       fill=self.p["green"] if i == 2 else self.p["coral"])
            pieces = 2 if i == 0 and stage < 2 else 4
            for count in range(pieces):
                angle = math.radians(count * 360 / pieces - 90)
                d.line((cx, cy, cx + radius * math.cos(angle), cy + radius * math.sin(angle)),
                       fill="#FFF6E5", width=6)
            fitted_text(d, labels[i], (cx - 140, 605, 280, 100),
                        self.p["ink"], 65, True, "center")
            if i < len(vals) - 1:
                sx = 1500 * (i + 1) / len(vals)
                fitted_text(d, "=" if i == 1 else "+", (sx - 48, 370, 96, 120),
                            self.p["accent"], 86, True, "center")

    def pizza(self, layer, center, radius, fraction, progress, slices=4):
        """Draw a shaded edible manipulative, with unused pieces left as empty plate."""
        cx, cy = center
        d = ImageDraw.Draw(layer)
        bounds = (cx - radius, cy - radius, cx + radius, cy + radius)
        # Shadows and a raised plate bind the drawing to the generated table.
        shadow = Image.new("RGBA", layer.size)
        sd = ImageDraw.Draw(shadow)
        sd.ellipse((cx - radius - 14, cy - radius + 15, cx + radius + 28, cy + radius + 38),
                   fill=(74, 39, 18, 85))
        layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(layer)
        d.ellipse((cx - radius - 14, cy - radius - 14, cx + radius + 14, cy + radius + 14),
                  fill="#EEE4D5", outline="#D6C5AE", width=3)
        d.ellipse((cx - radius - 5, cy - radius - 5, cx + radius + 5, cy + radius + 5),
                  fill="#FFFDF5", outline="#DED0BD", width=3)
        sweep = 360 * fraction * progress
        if sweep > .1:
            d.pieslice(bounds, -90, -90 + sweep, fill="#B9772D", outline="#9D6122", width=3)
            for inset, tint in [(6, "#D9A54D"), (14, "#EEC777"), (20, "#F8D67B")]:
                d.pieslice((cx - radius + inset, cy - radius + inset,
                            cx + radius - inset, cy + radius - inset),
                           -90, -90 + sweep, fill=tint)
            for ring in [.38, .68]:
                for count in range(12):
                    angle = (count + .5) * 30
                    if angle >= sweep:
                        continue
                    theta = math.radians(angle - 90)
                    px, py = cx + radius * ring * math.cos(theta), cy + radius * ring * math.sin(theta)
                    r = radius * .075
                    d.ellipse((px - r, py - r, px + r, py + r), fill="#C96D48", outline="#A44D37", width=2)
                    d.arc((px - r, py - r, px + r, py + r), 200, 310, fill="#EEB194", width=2)
                    d.line((px + r, py + r, px + r + 5, py + r - 5), fill="#708647", width=4)
        # Slice lines match the denominator; plate remains visible for missing slices.
        for count in range(slices):
            angle = math.radians(count * 360 / slices - 90)
            d.line((cx, cy, cx + radius * math.cos(angle), cy + radius * math.sin(angle)),
                   fill="#F9F4E8", width=4)

    def desk_objects(self, index, elapsed):
        scene = self.lesson.scenes[index]
        stage = scene.stage
        layer = Image.new("RGBA", (1600, 520))
        left, right = scene.values or [.5, .25]
        values = [left, right, left + right] if stage >= 3 else [left, right]
        labels = (["2/4", "1/4", "3/4"] if stage >= 2 else ["1/2", "1/4"])
        if scene.values:
            labels = [f"{v:g}" for v in values]
        progress = ease((elapsed - .35) / 1.1)
        for i, value in enumerate(values):
            cx = 1600 * (i + .5) / len(values)
            slices = 2 if i == 0 and (stage < 2 or stage == 2 and elapsed < 1.2) else 4
            self.pizza(layer, (cx, 230), 148, value, progress, slices)
            d = ImageDraw.Draw(layer)
            # A small paper tag belongs to the physical desk.
            d.rounded_rectangle((cx - 89, 408, cx + 91, 501), radius=12, fill=(82, 49, 23, 45))
            d.rounded_rectangle((cx - 90, 400, cx + 90, 490), radius=12,
                                fill="#FFF8E8", outline="#D8B47B", width=3)
            fitted_text(d, labels[i], (cx - 82, 409, 164, 65), self.p["ink"], 51, True, "center")
            if i < len(values) - 1:
                sign = "=" if i == 1 else "+"
                sx = 1600 * (i + 1) / len(values)
                fitted_text(d, sign, (sx - 38, 180, 76, 88), self.p["accent"], 70, True, "center")
        return layer

    def settle_time(self, index):
        scene = self.lesson.scenes[index]
        if scene.demonstration:
            return MOTION_START + sum(self.demo_window(index)) + .02
        if scene.visual == "multiplication_table":
            if scene.stage == 1:
                return 4.4
            if scene.stage == 2:
                return 2.7
            return .75 + self.speech_durations.get(index, int(scene.values[0]) * 1.2)
        if scene.visual == "derivative":
            return 13.0 if scene.stage in {2, 3} else 2.2
        if scene.visual == "integral":
            return 6.1 if scene.stage == 1 else 2.4
        if scene.visual == "triangle":
            return 3.0
        if scene.visual == "bars":
            return 1.6 + max(0, len(scene.values) - 1) * .35
        if scene.visual == "number_line":
            return 2.8
        if scene.visual == "trigonometry":
            return 3.0
        if scene.visual == "solution_steps":
            return .4 + len(scene.steps) * 1.05
        if scene.visual in {"continental_drift", "oxidation", "diagram"}:
            return 5.85
        return 1.6

    def camera_bounds(self, elapsed):
        zoom = 1 + min(.012, max(0, elapsed) * .0012)
        mx, my = self.w * (1 - 1 / zoom) / 2, self.h * (1 - 1 / zoom) / 2
        return tuple(round(value) for value in (mx, my, self.w - mx, self.h - my))

    def scene_camera_bounds(self, index, elapsed):
        if not self.lesson.scenes[index].demonstration:
            return self.camera_bounds(elapsed)
        zoom = 1 + .042 * ease(elapsed / 3.4)
        mx, my = self.w * (1 - 1 / zoom), self.h * (1 - 1 / zoom)
        return tuple(round(value) for value in (mx * .5, my * .62, self.w - mx * .5, self.h - my * .38))

    def scene(self, index, elapsed):
        shot = self.shot_for(index)
        demo = self.lesson.scenes[index].demonstration
        settle = self.settle_time(index)
        stable = elapsed >= settle
        state = self.multiplication_state(index, elapsed) \
            if self.lesson.scenes[index].visual == "multiplication_table" else None
        if demo and elapsed <= MOTION_START + self.demo_window(index)[0]:
            state = ("before-motion",)
        if state is not None and index in self.math_surface_cache and self.math_surface_cache[index][0] == state:
            canvas = self.math_surface_cache[index][1].copy()
        elif stable and index in self.surface_cache:
            canvas = self.surface_cache[index].copy()
        else:
            self.stats["surface_composites"] += 1
            placement = getattr(self.placements, shot)
            board_key = (index, self.desk_equation(self.lesson.scenes[index], index, elapsed)) if demo else None
            if board_key is not None and self.demo_base and self.demo_base[0] == board_key:
                canvas = self.demo_base[1].copy()
            else:
                canvas = self.backgrounds[shot].copy()
                place_on_surface(canvas, self.board(index, elapsed, shot), placement.board)
                if board_key is not None:
                    self.stats["spatial_board_projections"] += 1
                    self.demo_base = board_key, canvas.copy()
            if shot == "desk":
                if placement.desk is None:
                    raise ValueError("A desk shot requires its physical demonstration surface.")
                if demo:
                    composite_demo(canvas, demo, self.table, elapsed, self.demo_duration(index),
                                   placement.shadow_direction)
                else:
                    place_on_surface(canvas, self.desk_objects(index, elapsed), placement.desk)
            if stable:
                self.surface_cache[index] = canvas.copy()
            if state is not None:
                self.math_surface_cache[index] = (state, canvas.copy())
        # A very gentle camera move affects the complete scene, including the teaching overlays.
        bounds = self.scene_camera_bounds(index, elapsed)
        if bounds != (0, 0, self.w, self.h):
            # The classroom composite is opaque. Avoid Pillow's redundant
            # premultiply/unpremultiply passes while preserving the same pixels.
            if self.opaque_backgrounds[shot]:
                canvas = canvas.convert("RGB").crop(bounds).resize(
                    (self.w, self.h), Image.Resampling.BICUBIC).convert("RGBA")
            else:
                canvas = canvas.crop(bounds).resize(
                    (self.w, self.h), Image.Resampling.BICUBIC)
        return canvas

    def frame(self, index, elapsed, scene_duration, t):
        parts = self.caption_parts[index]
        duration = self.speech_durations.get(index, max(.1, scene_duration - .7))
        fraction = min(.999999, max(0, (elapsed - .35) / duration))
        weights = [len(part) for part in parts]
        position = fraction * sum(weights)
        caption_index = 0
        while caption_index + 1 < len(parts) and position >= weights[caption_index]:
            position -= weights[caption_index]
            caption_index += 1
        scene = self.lesson.scenes[index]
        settled = elapsed >= self.settle_time(index)
        before_motion = scene.demonstration and .35 <= elapsed <= MOTION_START + self.demo_window(index)[0]
        key = ((self.scene_camera_bounds(index, elapsed), caption_index, settled)
               if settled or before_motion else None)
        if scene.visual == "multiplication_table" and not scene.demonstration and elapsed >= .35:
            key = (self.scene_camera_bounds(index, elapsed), self.multiplication_state(index, elapsed), caption_index)
        if key is not None and index in self.frame_cache and self.frame_cache[index][0] == key:
            self.stats["frames_reused"] += 1
            return self.frame_cache[index][1]
        canvas = self.scene(index, elapsed)
        if index and elapsed < .35:
            previous_elapsed = self.scene_durations.get(index - 1, scene_duration)
            previous = self.scene(index - 1, previous_elapsed)
            canvas = Image.blend(previous, canvas, ease(elapsed / .35))
        # Compact subtitles sit over the room; no separate page or thumbnail layout.
        caption_height = 90 if self.w >= self.h else 130
        caption_key = (index, caption_index)
        if caption_key not in self.caption_cache:
            band = Image.new("RGBA", (self.w, caption_height), (31, 23, 17, 195))
            fitted_text(ImageDraw.Draw(band), parts[caption_index],
                        (36, 14, self.w - 72, caption_height - 24),
                        "#FFF9EE", 24, align="center")
            self.caption_cache[caption_key] = band
        band = self.caption_cache[caption_key]
        canvas.alpha_composite(band, (0, self.h - caption_height))
        image = canvas.convert("RGB")
        if image.size != self.output_size:
            image = image.resize(self.output_size, Image.Resampling.LANCZOS)
        if key is not None:
            self.frame_cache[index] = (key, image)
        return image
