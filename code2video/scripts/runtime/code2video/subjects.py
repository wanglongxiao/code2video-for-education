"""Small reusable subject lessons and audience-aware explanations."""
from .contracts import Lesson, Scene


def subject_lesson(topic, level):
    key = topic.casefold().strip().replace("_", " ").replace("-", " ")
    if key in {"pencil price equation", "pencil price"} and level in {"elementary", "middle"}:
        from .spatial_lessons import pencil_price
        return pencil_price(level)
    if key in {"continental drift", "plate tectonics", "\u5927\u9646\u6f02\u79fb"}:
        # Advanced audiences use the caller planner rather than relabeling a basic script.
        if level in {"preschool", "university", "graduate"}:
            return None
        return Lesson(id="continental-drift", title="Continents on the move", level=level,
            subject="geography", illustration="A teacher explains moving continents on a physical board.",
            scenes=[
                Scene(title="A changing Earth", visual="continental_drift", stage=0,
                    equation="A schematic view, not a map to scale",
                    narration="Continents have not always occupied their present positions. "
                    "Long ago, many were joined in the supercontinent Pangaea. "
                    "These simple shapes show the idea, rather than an exact ancient map."),
                Scene(title="Separate over time", visual="continental_drift", stage=1,
                    equation="Slow movement over millions of years",
                    narration="As tectonic plates moved, the continents separated over millions "
                    "of years. Watch the two land masses move apart. The animation speeds up "
                    "a very slow process; continents do not cross an ocean in a day."),
                Scene(title="Follow the evidence", visual="continental_drift", stage=2,
                    equation="Matching fossils and rocks",
                    narration="Matching fossils and rock formations on distant continents "
                    "support their past connection. The matching colored marks represent "
                    "that evidence. Coastline shapes are a useful clue, but are not enough by themselves."),
                Scene(title="Plates explain the motion", visual="continental_drift", stage=3,
                    equation="Continents travel with tectonic plates",
                    narration="Modern plate tectonics explains how continents move with plates "
                    "of Earth's outer shell. New ocean crust forms at spreading ridges. "
                    "Continental drift describes the movement; plate tectonics gives the broader explanation.")
            ])
    if key in {"oxidation", "oxidation reaction", "\u6c27\u5316\u53cd\u5e94"}:
        if level in {"preschool", "university", "graduate"}:
            return None
        return Lesson(id="oxidation", title="Oxidation and conserved atoms", level=level,
            subject="chemistry", illustration="A teacher uses particle diagrams to explain oxidation.",
            scenes=[
                Scene(title="Start with the particles", visual="oxidation", stage=0,
                    equation="2Mg + O₂ → 2MgO",
                    narration="Consider magnesium reacting with oxygen. Two magnesium atoms "
                    "and one oxygen molecule can form two units of magnesium oxide. "
                    "Our colored circles are a particle model, not the actual sizes of atoms."),
                Scene(title="Rearrange, do not create", visual="oxidation", stage=1,
                    equation="Two Mg atoms; two O atoms",
                    narration="Watch the oxygen pair separate as the particles rearrange. "
                    "Each magnesium is paired with one oxygen in this simplified drawing. "
                    "We still have two magnesium atoms and two oxygen atoms. No atoms vanish."),
                Scene(title="Count the product units", visual="oxidation", stage=2,
                    equation="2Mg + O₂ → 2MgO",
                    narration="The coefficient two tells us there are two formula units of "
                    "magnesium oxide. Magnesium oxide forms an ionic solid, so these pairs "
                    "represent a ratio of ions, rather than separate magnesium oxide molecules."),
                Scene(title="Explain oxidation", visual="oxidation", stage=3,
                    equation="Oxidation means loss of electrons",
                    narration="In this reaction, magnesium is oxidized because it loses "
                    "electrons, while oxygen gains electrons and is reduced. "
                    "Oxidation is defined by electron loss; it does not always require oxygen.")
            ])
    return None
