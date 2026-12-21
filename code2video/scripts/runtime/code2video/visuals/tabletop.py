"""Fast tabletop projection, shaded solids and small, bounded contact shadows."""
from __future__ import annotations

from functools import lru_cache
import math

from PIL import Image, ImageColor, ImageDraw, ImageFilter

from ..renderer import fitted_text

MOTION_START = .35
TABLE_DEPTH = .62  # Physical depth as a fraction of the table width.


def motion_window(demonstration, speech_seconds):
    start = demonstration.cue * speech_seconds
    return start, min(6.0, max(.75, (speech_seconds - start) * .75))


def pose(prop, elapsed, span):
    phase = (elapsed - MOTION_START - prop.delay * span) / ((1 - prop.delay) * span)
    limit = max(0.0, min(1.0, phase))
    blend = limit * limit * (3 - 2 * limit)
    end = prop.end or prop.start
    x, y = (a + (b - a) * blend for a, b in zip(prop.start, end))
    rise = prop.lift * 4 * blend * (1 - blend)
    growth = min(1.0, 3.0 * blend) if prop.reveal else 1.0
    return x, y, rise, math.radians(prop.yaw + prop.turn * blend), growth


class TableProjection:
    """A projective tabletop plane with a calibrated screen-up height axis."""
    def __init__(self, quad, size):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = (
            (x * size[0], y * size[1]) for x, y in quad)
        dx, dy = x0 - x1 + x2 - x3, y0 - y1 + y2 - y3
        bx, by, cx, cy = x1 - x2, y1 - y2, x3 - x2, y3 - y2
        den = bx * cy - cx * by
        if abs(den) < 1e-8:
            raise ValueError("The demonstration surface is too narrow to project objects.")
        g, h = (dx * cy - cx * dy) / den, (bx * dy - dx * by) / den
        self.x = x1 * (1 + g) - x0, x3 * (1 + h) - x0, x0
        self.y = y1 * (1 + g) - y0, y3 * (1 + h) - y0, y0
        self.g, self.h = g, h

    def point(self, x, y, z=0):
        divisor = 1 + self.g * x + self.h * y
        sx = (self.x[0] * x + self.x[1] * y + self.x[2]) / divisor
        sy = (self.y[0] * x + self.y[1] * y + self.y[2]) / divisor
        return sx, sy - z * self.scale(x, y) * .84 if z else sy

    def scale(self, x, y):
        return math.dist(self.point(x - .01, y), self.point(x + .01, y)) / .02


def tint(color, amount):
    return tuple(round(channel * amount) if amount <= 1 else
                 round(channel + (255 - channel) * min(1, amount - 1)) for channel in color)


@lru_cache(maxsize=64)
def sphere_sprite(color):
    """A reusable material sample with diffuse light, specular light and a rim."""
    dimension = 128
    image = Image.new("RGBA", (dimension, dimension))
    pixels = image.load()
    for y in range(dimension):
        for x in range(dimension):
            nx, ny = (x + .5) / 63 - 1.02, (y + .5) / 63 - 1.02
            rr = nx * nx + ny * ny
            if rr >= 1:
                continue
            nz = math.sqrt(1 - rr)
            light = max(0, -.43 * nx - .57 * ny + .70 * nz)
            spec = max(0, -.30 * nx - .35 * ny + .89 * nz) ** 27
            pixels[x, y] = (*tint(color, .54 + .53 * light + .26 * spec),
                            min(255, round((1 - rr) * 5200)))
    return image


def object_surfaces(prop, x, y, z, yaw, scale):
    """Create small convex meshes; project and shade faces only once per active frame."""
    rgb = ImageColor.getrgb(prop.color)
    length = prop.size * scale
    cosa, sina = math.cos(yaw), math.sin(yaw)

    def vertex(point):
        a, b, c = point
        return x + cosa * a - sina * b, y + (sina * a + cosa * b) / TABLE_DEPTH, z + c

    def face(vertices, color, light):
        return [vertex(point) for point in vertices], tint(color, light)

    if prop.kind == "pencil":
        barrel = length * (.041 if prop.tool == "pen" else .037)
        wood, metal, eraser, tip = (228, 184, 128), (185, 186, 189), (218, 130, 121), (45, 42, 42)
        if prop.tool == "pen":
            parts = [(-.5, barrel * .25, metal), (-.41, barrel * .68, metal),
                      (-.34, barrel, tint(rgb, .76)),
                      (.33, barrel, rgb), (.42, barrel * 1.09, tint(rgb, .68)),
                      (.50, barrel * .94, tint(rgb, .68))]
        else:
            parts = [(-.50, 0, tip), (-.46, barrel * .38, tip), (-.34, barrel, wood),
                     (.32, barrel, rgb), (.40, barrel * 1.06, metal), (.50, barrel, eraser)]
        result = []
        for (a, radius, _), (b, next_radius, color) in zip(parts, parts[1:]):
            center = barrel
            for i in range(6):
                t, u = i * math.tau / 6, (i + 1) * math.tau / 6
                light = .68 + .33 * max(0, math.sin((t + u) / 2)) + .08 * math.cos((t + u) / 2 + yaw)
                result.append(face([(a * length, math.cos(t) * radius, center + math.sin(t) * radius),
                    (a * length, math.cos(u) * radius, center + math.sin(u) * radius),
                    (b * length, math.cos(u) * next_radius, center + math.sin(u) * next_radius),
                    (b * length, math.cos(t) * next_radius, center + math.sin(t) * next_radius)], color, light))
        result.append(face([(length * .50, math.cos(i * math.tau / 6) * parts[-1][1],
                             barrel + math.sin(i * math.tau / 6) * parts[-1][1])
                            for i in reversed(range(6))], parts[-1][2], .79))
        return result
    if prop.kind == "block":
        a, b, height = length * .50, length * .34, length * .23
        ring = [(-a, -b), (a, -b), (a, b), (-a, b)]
        top = [(u * .92, v * .90, height) for u, v in ring]
        result = [face(top, rgb, 1.17)]
        for i, (u, v) in enumerate(ring):
            j = (i + 1) % 4
            s, t = ring[j]
            result.append(face([(u, v, 0), (s, t, 0), top[j], top[i]], rgb,
                               (.92, .72, .86, 1.02)[i]))
        return result
    radius = length * .43
    ring = [(radius * math.cos(i * math.tau / 12), radius * math.sin(i * math.tau / 12), 0)
            for i in range(12)]
    return [face([ring[i], ring[(i + 1) % 12], (0, 0, length * .86)], rgb,
                 .71 + .39 * max(0, math.cos((i + .5) * math.tau / 12 + yaw - 3.7)))
            for i in range(12)]


def draw_shadow(canvas, points, blur, opacity):
    """Blur only the prop's local bounding box, not the whole frame."""
    margin = math.ceil(blur * 3 + 2)
    xs, ys = zip(*points)
    left, top = math.floor(min(xs)) - margin, math.floor(min(ys)) - margin
    width = math.ceil(max(xs)) + margin - left
    height = math.ceil(max(ys)) + margin - top
    mask = Image.new("L", (width, height))
    ImageDraw.Draw(mask).polygon([(x - left, y - top) for x, y in points], fill=opacity)
    shadow = Image.new("RGBA", mask.size, (49, 28, 15, 0))
    shadow.putalpha(mask.filter(ImageFilter.GaussianBlur(blur)))
    canvas.alpha_composite(shadow, (left, top))


def composite_demo(canvas, demonstration, table, elapsed, speech_seconds, shadow_direction=(.42, .48)):
    cue, span = motion_window(demonstration, speech_seconds)
    faces, sprites, tags = [], [], []
    for prop in demonstration.props:
        x, y, z, yaw, growth = pose(prop, elapsed - cue, span)
        if growth < .02:
            continue
        width = prop.size * growth
        if prop.kind == "pencil":
            a, b = width * .50, width * .057
        else:
            a, b = width * .47, width * .34
        cosine, sine = math.cos(yaw), math.sin(yaw)
        offset = z + width * (.052 if prop.kind == "pencil" else .14)
        ground = [table.point(x + u * cosine - v * sine + offset * shadow_direction[0],
                             y + (u * sine + v * cosine) / TABLE_DEPTH + offset * shadow_direction[1])
                  for u, v in [(-a, -b), (a, -b), (a, b), (-a, b)]]
        draw_shadow(canvas, ground, 1.5 + z * 35, round(106 / (1 + z * 12)))
        if prop.kind == "sphere":
            diameter = max(1, round(width * table.scale(x, y)))
            cx, cy = table.point(x, y, z + width * .48)
            sprite = sphere_sprite(ImageColor.getrgb(prop.color)).resize((diameter, diameter),
                                                                       Image.Resampling.LANCZOS)
            sprites.append((y + z * .5, sprite, (round(cx - diameter / 2), round(cy - diameter / 2))))
        else:
            for points, color in object_surfaces(prop, x, y, z, yaw, growth):
                polygon = [table.point(*point) for point in points]
                # Positive screen winding identifies the outward-facing side of the closed mesh.
                cross = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(polygon, polygon[1:] + polygon[:1]))
                if cross > .3:
                    depth = sum(b + c * .5 for a, b, c in points) / len(points)
                    faces.append((depth, polygon, color))
        if prop.label and growth >= .92:
            offset = .13 if prop.kind == "pencil" and abs(sine) > .7 else .067
            tags.append((prop.label, table.point(x, min(.96, y + offset), z)))
    draw = ImageDraw.Draw(canvas)
    drawables = [(depth, "polygon", polygon, color) for depth, polygon, color in faces]
    drawables.extend((depth, "sprite", sprite, position) for depth, sprite, position in sprites)
    for _, kind, shape, value in sorted(drawables, key=lambda item: item[0]):
        if kind == "polygon":
            draw.polygon(shape, fill=value)
        else:
            canvas.alpha_composite(shape, value)
    for text, (x, y) in tags:
        text_size = max(15, min(33, round(canvas.height * .035)))
        width = min(canvas.width * .28, max(text_size * 1.8, text_size * (.62 * len(text) + .65)))
        box = (x - width / 2, y - text_size * .55, x + width / 2, y + text_size * .65)
        draw.rounded_rectangle((box[0] + 2, box[1] + 3, box[2] + 2, box[3] + 3),
                               radius=5, fill=(109, 79, 55))
        draw.rounded_rectangle(box, radius=5, fill=(255, 247, 223), outline=(213, 186, 143))
        fitted_text(draw, text, (box[0] + 3, box[1] + 2, width - 6, text_size * 1.10),
                    "#23364B", round(text_size * .82), True, "center")
