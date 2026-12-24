# Caller-owned temporary code

Use existing typed visuals and cached lessons first. Generate new code only
when the required subject process cannot be represented clearly by them.

The assistant already running the Skill is the caller's selected language
model. It may write a temporary Pillow animation module using its normal file
tools; the Skill cannot switch that host model. When delegating generation to
an API or connected tool, resolve the model using `--llm-model`, caller
environment, workspace configuration, then `deepseek-v4-1-flash-261214`, with
reasoning effort `high` unless the caller selected another depth.

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" draft-code \
  --live --topic oxidation --level middle --llm-model caller-selected-model
```

`draft-code` compiles the lesson, makes one cached language-model request,
and writes a `.py` file and receipt under the external workspace-scoped cache.
The result defines `draw_board(draw, scene_index, progress)` with exactly three
positional parameters for a transparent 1500×960 Pillow drawing plane.
Fenced replies with surrounding prose are extracted deterministically. It
records the actual model, reasoning effort, request ID, source hash and
provider usage. Before returning, it runs static contract checks: valid Python,
entry signature, allowlisted imports (`__future__`, `math`, `PIL`, `typing`)
and no file/network/exec calls. The receipt lists `contract_checks` and
`review_required`; these checks are not a sandbox and do not certify scientific
or visual correctness. The code is never executed by this command.

The calling assistant should inspect the entire draft, remove unexpected
imports or operations, check scientific statements and render representative
frames in its approved isolated runner without credentials or network access.
Keep board content in x=70–1430, y=230–710. Attach the drawing plane to the
measured classroom board using `place_on_surface`, retaining the teacher,
props, lighting and scene perspective. Validate changing diagrams separately
from camera motion, readable labels and conservation/units where applicable.

The bundled `generate` path executes only shipped typed renderers. Integrating
a reviewed new renderer is a caller-controlled temporary customization; merely
running `draft-code` does not change `generate` or execute generated source.
Preserve reusable improvements as an explicit Skill update, and remove unused
temporary source and logs after retaining the final output and evidence.
