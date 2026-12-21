"""Reviewed examples that exercise the spatial teaching format."""
from .contracts import Lesson, Scene
from .visuals.contracts import ArtDirection, Demonstration, Prop


def pencil_price(level):
    pencils = ["#dfac38", "#65a474", "#cd635f"]
    together = [.25, .41, .57]
    separated = [.21, .5, .79]
    return Lesson(id="pencil-price", title="Find the price of a pencil", level=level,
        illustration="A learner solves a pencil-price puzzle, then demonstrates it on a worktable.",
        art_direction=ArtDirection(
            setting="sunlit school maker room, honey oak, cream walls and tall windows",
            presenter="a curious schoolgirl in a sage sweater, with a notebook",
            context_props="a small globe and school supplies on distant shelves"),
        scenes=[
            Scene(title="Start with the receipt", visual="solution_steps",
                  narration="Three identical pencils and one pen cost nine dollars in total. "
                            "The pen costs three dollars. How much does each pencil cost? "
                            "We will use the objects on the table to find out.",
                  equation="3 pencils + $3 = $9", steps=["Three pencils + one pen", "Total: $9"]),
            Scene(title="Separate the fixed price", visual="solution_steps",
                  narration="Let x be the price of one pencil. The three pencils all cost the same. "
                            "Slide the pen aside and subtract its three dollars from our nine dollar total. "
                            "That leaves six dollars for the pencils.",
                  equation="3x = $9 − $3 = $6", steps=["3x + 3 = 9", "3x = 6"],
                  demonstration=Demonstration(cue=.34, props=[
                      *[Prop(kind="pencil", color=color, start=(x, .42), size=.30, yaw=82, label="x")
                        for x, color in zip(together, pencils)],
                      Prop(kind="pencil", tool="pen", color="#243a53", start=(.70, .42),
                           end=(.84, .71), size=.30, yaw=82, turn=-30, delay=.2, label="$3")])),
            Scene(title="Share six equally", visual="solution_steps",
                  narration="Now spread the three pencils out into equal groups. Split the six dollars "
                            "equally across them. Each pencil gets two dollars, because six divided "
                            "by three equals two.",
                  equation="$6 ÷ 3 = $2", steps=["3x = 6", "x = 2"],
                  demonstration=Demonstration(props=[
                      *[Prop(kind="pencil", color=color, start=(x, .42), end=(dest, .33),
                             size=.30, yaw=82, turn=(-18 + 18 * i), delay=.1 * i)
                        for i, (x, dest, color) in enumerate(zip(together, separated, pencils))],
                      *[Prop(kind="block", color=color, start=(dest, .74), reveal=True,
                             size=.13, delay=.40 + i * .06, label="$2")
                        for i, (dest, color) in enumerate(zip(separated, pencils))]])),
            Scene(title="Check with the original total", visual="solution_steps",
                  narration="Check by putting two dollars back into the original problem. "
                            "Three pencils at two dollars each cost six dollars. Add the three dollar "
                            "pen and we are back to nine. So each pencil costs two dollars.",
                  equation="Each pencil costs $2", steps=["3 × $2 + $3 = $9", "$9 = $9"])])
