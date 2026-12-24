"""Small reusable subject lessons and audience-aware explanations."""
from .contracts import Lesson, Scene


def subject_lesson(topic, level, duration="auto"):
    key = topic.casefold().strip().replace("_", " ").replace("-", " ")
    if key in {"human digestive system","digestive system","human digestive system structure"} and level in {"elementary","middle"}:
        beats=[
            ("One continuous tube","Mouth → esophagus → stomach",
             "Imagine taking a bite of toast. Where does it go? Your digestive tract is a continuous tube. Follow the glowing dot to see how different parts of the tube do different jobs."),
            ("From mouth to stomach","Chew • swallow • squeeze",
             "Your teeth break the toast into pieces. Saliva moistens it and starts breaking down starch. When you swallow, waves of muscle squeeze food down the esophagus and into the stomach."),
            ("Inside the stomach","Stomach: mix and churn",
             "The stomach is a curved, muscular pouch. Its walls churn the food with acid and enzymes that begin digesting proteins. Little by little, the mixture passes into the small intestine."),
            ("Organs that send help","Liver • gallbladder • pancreas",
             "Food never travels through these three helpers. The liver makes bile. The gallbladder stores it and releases it into the small intestine to help break fat into droplets. The pancreas sends digestive enzymes there through a duct."),
            ("Inside the small intestine","Small intestine: digest and absorb",
             "The small intestine is a long tube folded into loops. Here digestion finishes. Tiny projections called villi increase the lining's surface area, so nutrients can pass into blood or lymph."),
            ("The final stretch","Large intestine → rectum → anus",
             "What remains moves into the wider large intestine. Its lining absorbs water, and the waste becomes stool. The rectum stores stool until it leaves through the anus. That completes the journey of your bite of toast.")]
        if duration != "auto" and duration < 45:
            narration = [
                "Your digestive tract is one connected tube. Follow food through its main parts.",
                "Chewing starts in the mouth. The esophagus squeezes swallowed food toward the stomach.",
                "The stomach stores and churns food. Acid and enzymes begin breaking down proteins.",
                "The liver makes bile. The gallbladder stores it. The pancreas supplies digestive enzymes.",
                "The small intestine finishes digestion and absorbs most nutrients through its folded lining.",
                "The large intestine absorbs water. The rectum stores waste before it leaves through the anus."]
            beats = [(t,e,n) for (t,e,_),n in zip(beats,narration)]
        return Lesson(id="human-digestive-system",title="The human digestive system",level=level,subject="biology",
            world="digestion",presentation="spatial",illustration="Front-facing anatomical teaching model with connected digestive organs and a moving food tracer.",
            scenes=[Scene(title=t,equation=e,narration=n,stage=i,visual="solution_steps",steps=[e],
                          shot="wide" if i in (0,5) else "detail") for i,(t,e,n) in enumerate(beats)])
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
