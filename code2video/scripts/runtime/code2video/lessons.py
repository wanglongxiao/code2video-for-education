"""Curated teaching progressions; mathematical graphics remain code-drawn."""
from .contracts import Lesson, Scene


SHORT_NARRATION = {
    "elementary": [
        "What is half a pizza plus one quarter?",
        "First, use pieces of the same size.",
        "One half equals two quarters.",
        "Two quarters plus one quarter makes three quarters.",
        "Add the piece counts. Keep their size unchanged.",
        "Try one quarter plus one quarter: one half.",
    ],
    "middle": [
        "Find the right angle and the opposite, longest side.",
        "The two smaller square areas equal the largest.",
        "Legs three and four give areas nine and sixteen.",
        "Their sum is twenty five, so c is five.",
        "Check the right angle before using this rule.",
        "Double the legs: six, eight, and ten also work.",
    ],
    "university": [
        "How fast does x squared change at two?",
        "The secant compares changes between two nearby points.",
        "Expand and divide: the slope is four plus h.",
        "Let h approach zero. The slope approaches four.",
        "At two, the tangent is y equals four x minus four.",
        "The derivative is two x. At three, it is six.",
    ],
}


def adapt_duration(lesson: Lesson, duration: float | str):
    """Use a concise curated script for short clips without changing the mathematics."""
    if duration == "auto" or duration >= 45 or lesson.id not in {"fraction-addition", "pythagorean-theorem", "derivative-slope"}:
        return lesson
    return lesson.model_copy(update={"scenes": [
        scene.model_copy(update={"narration": text})
        for scene, text in zip(lesson.scenes, SHORT_NARRATION[lesson.level])
    ]})


def calculus_intro(level):
    """A self-contained introduction requiring no repository example files."""
    return Lesson(id="calculus-intro", title="Calculus: change and accumulation", level=level,
        illustration="A professor connects rates of change and accumulated area on a classroom board.",
        scenes=[
            Scene(title="Change along a curve", narration="Calculus studies change and accumulation. "
                  "Use x squared to see both ideas.", equation="f(x) = x²",
                  visual="derivative", stage=0, values=[2]),
            Scene(title="An instantaneous rate", narration="The derivative of x squared is two x. "
                  "At two, the slope is four.", equation="f'(2) = 4", visual="derivative",
                  stage=4, values=[2]),
            Scene(title="Add up area", narration="The integral adds area under the curve. "
                  "From zero to two, x cubed divided by three gives eight thirds.",
                  equation="∫₀² x² dx = 8/3", visual="integral", stage=2, values=[2]),
            Scene(title="Connect the two ideas", narration="The fundamental theorem connects "
                  "derivatives and integrals. Differentiating accumulated area returns the function.",
                  equation="A'(x) = f(x)", visual="integral", stage=3, values=[2])])


def lesson_for(level: str) -> Lesson:
    if level in {"preschool", "graduate"}:
        raise ValueError("Choose a topic or reviewed lesson for preschool or graduate audiences.")
    if level == "elementary":
        return Lesson(id="fraction-addition", title="Add fractions, one slice at a time", level=level,
            illustration="A friendly elementary school teacher and two children at a wooden classroom "
                "desk, one whole round pizza on a plate, colorful pencils, clean pastel classroom.",
            scenes=[
                Scene(title="How much pizza?", narration="You have half a pizza and one quarter of another. "
                      "How much pizza is that altogether? Let us find out.", equation="1/2 + 1/4 = ?",
                      visual="fractions", stage=0),
                Scene(title="Count equal pieces", narration="The bottom number tells us how many equal "
                      "pieces make one whole. Halves and quarters have different sizes.",
                      equation="Same whole. Different pieces.", visual="fractions", stage=1),
                Scene(title="Make quarters", narration="Cut each half into two equal pieces. One half "
                      "is exactly two quarters. The amount of pizza has not changed.",
                      equation="1/2 = 2/4", visual="fractions", stage=2),
                Scene(title="Add the pieces", narration="Now every piece is a quarter. Two quarters "
                      "plus one quarter makes three quarters.", equation="2/4 + 1/4 = 3/4",
                      visual="fractions", stage=3),
                Scene(title="Why the four stays", narration="We add the number of pieces, not their "
                      "size. Three pieces out of four fill three quarters of a whole pizza.",
                      equation="(2 + 1)/4 = 3/4", visual="fractions", stage=4),
                Scene(title="Your turn", narration="Try one quarter plus one quarter. It makes two "
                      "quarters, or one half. First use equal pieces, then add their counts.",
                      equation="1/4 + 1/4 = 2/4 = 1/2", visual="fractions", stage=5),
            ])
    if level == "middle":
        return Lesson(id="pythagorean-theorem", title="Pythagoras: see the squares", level=level,
            illustration="A friendly mathematics teacher in a contemporary middle school classroom, "
                "blank chalkboard, a wooden triangular ruler and blue and coral chalk on a desk.",
            scenes=[
                Scene(title="Meet a right triangle", narration="A right triangle has one ninety degree "
                      "angle. Its longest side, opposite that angle, is called the hypotenuse.",
                      equation="a and b: legs     c: hypotenuse", visual="triangle", stage=0),
                Scene(title="Squares reveal the rule", narration="Build a square on each side. "
                      "Pythagoras says the two smaller areas add up to the largest area.",
                      equation="a² + b² = c²", visual="triangle", stage=1),
                Scene(title="Try legs three and four", narration="Let the perpendicular legs be "
                      "three and four units long. Their square areas are nine and sixteen.",
                      equation="3² + 4² = 9 + 16", visual="triangle", stage=2),
                Scene(title="Find the missing length", narration="Nine plus sixteen is twenty five. "
                      "The hypotenuse squared is twenty five, so its length is five.",
                      equation="c² = 25    c = √25 = 5", visual="triangle", stage=3),
                Scene(title="Check the condition", narration="This rule requires a right angle. "
                      "Check the angle first. Three, four, and five form a right triangle.",
                      equation="3² + 4² = 5²", visual="triangle", stage=4),
                Scene(title="Your turn", narration="If both legs double to six and eight, the "
                      "hypotenuse becomes ten. Thirty six plus sixty four equals one hundred.",
                      equation="6² + 8² = 10²", visual="triangle", stage=5, values=[6, 8]),
            ])
    if level == "university":
        return Lesson(id="derivative-slope", title="The derivative: zoom in on change", level=level,
            illustration="A university mathematics professor beside a blank glass board, "
                "modern bright lecture room, blue marker and a small notebook, calm academic portrait.",
            scenes=[
                Scene(title="A curve and a question", narration="For the function f of x equals x "
                      "squared, how fast does the output change exactly when x equals two?",
                      equation="f(x) = x²    x₀ = 2", visual="derivative", stage=0),
                Scene(title="Start with two points", narration="Move from two to two plus h. The "
                      "secant slope is the change in output divided by the change in input.",
                      equation="[f(2 + h) - f(2)] / h", visual="derivative", stage=1),
                Scene(title="Simplify before the limit", narration="Expand the square and subtract "
                      "four. For nonzero h, dividing by h gives four plus h.",
                      equation="[(2 + h)² - 4] / h = 4 + h", visual="derivative", stage=2),
                Scene(title="Let h approach zero", narration="As h approaches zero, the second "
                      "point approaches the first. The secant approaches a tangent, with slope four.",
                      equation="lim h→0 (4 + h) = 4", visual="derivative", stage=3),
                Scene(title="Read the local rate", narration="The derivative is the instantaneous "
                      "rate of change. At the point two, four, the tangent has equation y equals four x minus four.",
                      equation="f'(2) = 4    y = 4x - 4", visual="derivative", stage=4),
                Scene(title="Generalize the idea", narration="At any x, the same limit gives "
                      "f prime of x equals two x. At x equals three, the slope is six.",
                      equation="f'(x) = 2x    f'(3) = 6", visual="derivative", stage=5),
            ])
    raise ValueError(f"Unsupported level: {level}")
