"""Subject motion drawn on the shared physical classroom board."""
from __future__ import annotations

import math

from .renderer import fitted_text


def progress(elapsed):
    value = min(1, max(0, (elapsed - .35) / 5.5))
    return value * value * (3 - 2 * value)


def draw_subject(draw, scene, elapsed, palette):
    p = progress(elapsed)
    ink, accent = palette["ink"], palette["accent"]
    if scene.visual == "continental_drift":
        amount = p if scene.stage else 0
        left, right = 660 - 290 * amount, 775 + 290 * amount
        coast = [(-110, -165), (35, -125), (95, -25), (35, 55), (60, 160), (-85, 105)]
        for cx, color, flip in [(left, "#439D85", 1), (right, "#D6A04E", -1)]:
            draw.polygon([(cx + x * flip, 485 + y) for x, y in coast], fill=color, outline=ink)
        if scene.stage >= 2:
            for cx in [left, right]:
                for offset in [-55, 45]:
                    draw.ellipse((cx - 13, 485 + offset - 13, cx + 13, 485 + offset + 13),
                                 fill="#C35154", outline=ink, width=3)
        if scene.stage >= 1:
            for cx, sign in [(left, -1), (right, 1)]:
                draw.line((cx, 700, cx + sign * 90 * p, 700), fill=accent, width=9)
                tip = cx + sign * 90 * p
                draw.polygon([(tip, 700), (tip - sign * 20, 688), (tip - sign * 20, 712)], fill=accent)
        if scene.stage == 3:
            draw.line((740, 665, 740, 665 - 155 * p), fill="#C35154", width=10)
            fitted_text(draw, "Spreading ridge", (555, 260, 390, 65), ink, 48, True, "center")
    elif scene.visual == "oxidation":
        # The same four atoms move throughout the reaction; atom count is invariant.
        amount = p if scene.stage else 0
        start = [(270, 360), (270, 630), (880, 455), (995, 455)]
        end = [(660, 360), (660, 630), (775, 360), (775, 630)]
        positions = [(x + (u - x) * amount, y + (v - y) * amount)
                     for (x, y), (u, v) in zip(start, end)]
        if amount < .65:
            draw.line((*positions[2], *positions[3]), fill=ink, width=8)
        for i, (x, y) in enumerate(positions):
            color, label = ("#7198C8", "Mg") if i < 2 else ("#D9745C", "O")
            draw.ellipse((x - 63, y - 63, x + 63, y + 63), fill=color, outline=ink, width=4)
            fitted_text(draw, label, (x - 58, y - 44, 116, 88), "#FFFFFF", 48, True, "center")
        if scene.stage == 3:
            for row in [360, 630]:
                for offset in [-16, 16]:
                    x = 685 + 95 * p
                    draw.ellipse((x - 7, row + offset - 7, x + 7, row + offset + 7), fill="#F0B429")
            fitted_text(draw, "electron transfer", (910, 370, 440, 150), ink, 54, True, "center")
    elif scene.visual == "diagram":
        positions = {}
        for node in scene.nodes:
            x = node.x + ((node.to_x if node.to_x is not None else node.x) - node.x) * p
            y = node.y + ((node.to_y if node.to_y is not None else node.y) - node.y) * p
            positions[node.id] = (70 + x * 1360, 250 + y * 440)
        for link in scene.links:
            x, y = positions[link.source]
            u, v = positions[link.target]
            dx, dy = u - x, v - y
            if math.hypot(dx, dy) < 1:
                continue
            edge = min(155 / abs(dx) if dx else float("inf"),
                       70 / abs(dy) if dy else float("inf"), .45)
            x, y = x + dx * edge, y + dy * edge
            u, v = u - dx * edge, v - dy * edge
            u, v = x + (u - x) * p, y + (v - y) * p
            draw.line((x, y, u, v), fill=accent, width=7)
            angle = math.atan2(v - y, u - x)
            draw.polygon([(u, v), (u - 25 * math.cos(angle - .5), v - 25 * math.sin(angle - .5)),
                          (u - 25 * math.cos(angle + .5), v - 25 * math.sin(angle + .5))], fill=accent)
        for index, node in enumerate(scene.nodes):
            if p < index / (len(scene.nodes) + 1):
                continue
            x, y = positions[node.id]
            box = (x - 150, y - 65, x + 150, y + 65)
            if node.shape == "circle":
                draw.ellipse(box, fill="#FFF6E2", outline=accent, width=5)
            else:
                draw.rounded_rectangle(box, radius=22, fill="#FFF6E2", outline=accent, width=5)
            fitted_text(draw, node.label, (x - 140, y - 57, 280, 114), ink, 44, True, "center")
