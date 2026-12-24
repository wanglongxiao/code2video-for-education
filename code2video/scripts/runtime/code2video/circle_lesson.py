"""Reviewed radius, sector rearrangement, limit and worked example."""
from .contracts import Lesson, Scene


def circle_lesson(level, language, duration):
    short = duration != "auto" and duration < 45
    titles = ["Identify the radius", "Rearrange the sectors", "Understand the formula", "Try three centimeters"]
    equations = ["r: center to edge", "More sectors → closer to a rectangle",
                 "S = πr²", "S ≈ 3.14 × 3 × 3 = 28.26 cm²"]
    narration = [
        "To find a circle's area, first identify its radius. The radius runs from the center to the edge. "
        "The diameter crosses the whole circle, so it is twice the radius.",
        "Cut the circle into many equal sectors, then alternate their directions. No pieces are lost. "
        "Their total area stays the same, even though the new outline looks different.",
        "With finer sectors, the arrangement approaches a rectangle. Its length approaches half the circumference, pi times the radius. "
        "Its width approaches the radius. Multiplying gives pi times radius squared.",
        "For a radius of three centimeters, square three to get nine. Multiply by pi, or approximately three point one four. "
        "The area is about twenty eight point two six square centimeters."]
    if short:
        narration = [
            "First find the radius: the distance from the circle's center to its edge.",
            "Cut equal sectors and alternate them. Finer pieces approach a rectangle without changing the area.",
            "The length approaches pi times the radius, and the width approaches the radius. Area is pi times radius squared.",
            "With radius three centimeters, multiply three point one four by nine. The area is about twenty eight point two six square centimeters."]
    if language == "zh":
        titles = ["\u5148\u8ba4\u51c6\u534a\u5f84", "\u526a\u4e00\u526a\uff0c\u62fc\u4e00\u62fc",
                  "\u9762\u79ef\u516c\u5f0f\u4ece\u8fd9\u91cc\u6765", "\u534a\u5f84 3 \u5398\u7c73"]
        equations[:2] = ["r\uff1a\u5706\u5fc3\u5230\u5706\u8fb9", "\u5206\u5f97\u8d8a\u7ec6\uff0c\u8d8a\u63a5\u8fd1\u957f\u65b9\u5f62"]
        narration = [
            "\u6c42\u5706\u7684\u9762\u79ef\uff0c\u5148\u8ba4\u51c6\u534a\u5f84\u3002\u4ece\u5706\u5fc3\u5230\u5706\u8fb9\u7684\u7ebf\u6bb5\uff0c\u53eb\u534a\u5f84\uff0c\u7528\u5b57\u6bcd r \u8868\u793a\u3002",
            "\u628a\u5706\u5207\u6210\u8bb8\u591a\u5c0f\u6247\u5f62\uff0c\u4ea4\u9519\u62fc\u8d77\u6765\u3002\u4efd\u6570\u8d8a\u591a\uff0c\u8d8a\u63a5\u8fd1\u957f\u65b9\u5f62\uff0c\u4f46\u9762\u79ef\u4e0d\u53d8\u3002",
            "\u5b83\u7684\u957f\u63a5\u8fd1\u6d3e\u4e58\u534a\u5f84\uff0c\u5bbd\u63a5\u8fd1\u534a\u5f84\u3002\u6240\u4ee5\u5706\u7684\u9762\u79ef\uff0c\u7b49\u4e8e\u6d3e\u4e58\u534a\u5f84\u7684\u5e73\u65b9\u3002",
            "\u534a\u5f84\u4e09\u5398\u7c73\uff0c\u4ee3\u5165\u516c\u5f0f\uff1a\u4e09\u70b9\u4e00\u56db\u4e58\u4e09\u4e58\u4e09\uff0c\u7b49\u4e8e\u4e8c\u5341\u516b\u70b9\u4e8c\u516d\u5e73\u65b9\u5398\u7c73\u3002\u522b\u628a\u76f4\u5f84\u5f53\u534a\u5f84\uff01"]
        if not short:
            extra = [
                "\u76f4\u5f84\u7a7f\u8fc7\u5706\u5fc3\uff0c\u8fde\u63a5\u5706\u8fb9\u4e24\u7aef\uff0c\u957f\u5ea6\u662f\u534a\u5f84\u7684\u4e24\u500d\u3002",
                "\u6ce8\u610f\u770b\uff0c\u6bcf\u4e00\u5757\u90fd\u8fd8\u5728\uff0c\u53ea\u662f\u6362\u4e86\u4f4d\u7f6e\uff0c\u6ca1\u6709\u589e\u52a0\u6216\u51cf\u5c11\u3002",
                "\u4e3a\u4ec0\u4e48\u957f\u662f\u6d3e\u4e58\u534a\u5f84\uff1f\u56e0\u4e3a\u4e0a\u4e0b\u5404\u7528\u4e86\u4e00\u534a\u5706\u5468\u3002",
                "\u9762\u79ef\u5355\u4f4d\u8981\u5199\u5e73\u65b9\u5398\u7c73\uff0c\u4e0d\u80fd\u53ea\u5199\u5398\u7c73\u3002"]
            narration = [a+b for a,b in zip(narration, extra)]
            narration[3] += "\u5982\u679c\u9898\u76ee\u7ed9\u51fa\u76f4\u5f84\u516d\u5398\u7c73\uff0c\u8981\u5148\u9664\u4ee5\u4e8c\uff0c\u624d\u5f97\u5230\u534a\u5f84\u4e09\u5398\u7c73\u3002"
    return Lesson(id="circle-area", title="\u6c42\u5706\u7684\u9762\u79ef" if language == "zh" else "Find a circle's area",
        level=level, language="zh" if language == "zh" else "en", world="circle_area", presentation="spatial",
        illustration="An extruded circle rearranges conserved sectors into an approximate rectangle.",
        scenes=[Scene(title=title, equation=eq, narration=text, visual="solution_steps",
                      steps=[eq], stage=i, values=[3], shot="wide" if i%2 == 0 else "detail")
                for i,(title,eq,text) in enumerate(zip(titles,equations,narration))])
