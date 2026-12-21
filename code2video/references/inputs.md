# Topic and problem inputs

Choose one source, set `--level` to preschool, elementary, middle, university or
graduate, and optionally specify `--subject`. Subject names are not restricted
to a fixed list. Adapt the depth and explanation to the learner.

```bash
uv run code2video plan --topic "pythagorean theorem" --level middle
uv run code2video generate --live --topic "continental drift" --level middle
uv run code2video generate --live --topic oxidation --level middle --subject chemistry
uv run code2video compile --live --topic "Historical evidence" --level graduate --subject history
uv run code2video generate --live --topic calculus --level university
uv run code2video compile --question "Solve 2x + 3 = 11." --level middle
uv run code2video generate --live --input problem.txt --level middle
uv run code2video generate --live --input problem.pdf --pages 2,4 --level middle
uv run code2video generate --live --input book.pdf --query "quadratic" --level middle
uv run code2video generate --live --input problem.png --level middle
```

`plan` normalizes sources and checks supported local problems without opening a
provider service. Other inputs report `planning_route: text` or `vision`.
`compile` produces `compiled-*.json` as a reusable Lesson and a separate
`.receipt.json`. It requests no illustrations or narration. `generate` runs
compilation, localization, cached media preparation, encoding and full decoding.
Compilation receipts are embedded under `input_compilation` in video manifests.
Existing level-only and `--lesson` inputs continue to work.

Supported files are UTF-8 TXT/MD, unlocked PDF, PNG, JPEG and WEBP. Sources are
copied into the workspace-scoped temporary cache, with SHA-256 provenance. Maximum
file size is 20 MiB; normalized text is limited to 6000 characters. Images must
fit within 2200 pixels per edge and 20 million pixels. Oversized inputs fail
with a request to crop or narrow the source; they are never silently truncated.

Simple text PDFs use local extraction. Scanned pages and pages with drawings or
embedded images use the vision route, preserving diagrams in a page-labelled
contact sheet. Select at most four pages per problem. Documents longer than four
pages require `--pages` or `--query`. Query selection supports at most 200 pages
and matches all query terms; it must identify one to four pages. For scanned
books, use explicit pages. Multi-page page selection must contain the complete
question and every needed figure or condition.

Local compilation covers named fraction addition, Pythagoras, introductory
derivatives/calculus, unit-circle trigonometry, introductory continental drift
and magnesium oxidation, bounded numerical arithmetic
and fully matched linear equations in x. Use `*` for multiplication; forms such
as `2x` are normalized. Other inputs use one structured caller-model text request,
or one vision request combining source recognition and lesson planning through
the caller-selected backend.
The input hash, selected pages, options, configured endpoint and compiler
version, subject and difficulty identify a cached result. Preschool and graduate
topics use audience-specific caller planning instead of relabeling elementary
or middle scripts. Invalid and uncertain results preserve their
original jobs rather than forcing a new submission.

Mathematical problems require a final expression linked to a passed equality check and
visible in the final scene. Checks support bounded arithmetic, x/y/h/pi,
sqrt/sin/cos/tan. No `eval`, arbitrary Python, attribute access, generated
scripts or unbounded powers are allowed. Recognized simple equations are
solved independently, including substitution into the input equation.
For other questions, only listed equalities are verified: recognition,
interpretation, domain conditions and completeness need human review.
Non-mathematical problems require a concise final answer visible on the final
board and a source-based explanation. Their answers may be words rather than
expressions. Compilation receipts distinguish passed equality checks from
factual references and interpretation that are not automatically verified.
Ambiguous problems fail before media preparation.

Generated plans use subject-specific diagrams, moving labelled nodes, traced
relationships or complete solution statements on the board. Curated
geometry/calculus/trigonometry use their exact typed diagrams. Arbitrary figure
reconstruction and handwritten recognition quality are not established by
accepting image/PDF files.

```bash
uv run code2video generate --live --question "Solve 2x + 3 = 11." \
  --level middle --duration auto \
  --reuse-artwork path/to/verified/manifest.json
```

Artwork reuse must match tone, style and ratio; every required image must have
an intact hash and measured physical-surface anchors. The reusable manifest
carries its layout, so omit a different `--layout`. Sound off skips both speech
engines. Automatic duration follows measured speech within 30–300 seconds.
Long scripts need more time rather than truncation; short scripts must not
create gaps over three seconds.

Use [the source request template](../assets/templates/input.json) to record an input
and its selected options; the CLI takes the corresponding flags directly.
