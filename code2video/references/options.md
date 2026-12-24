# Video options

| Option | Values | Automatic behavior |
| --- | --- | --- |
| level | preschool, elementary, middle, university, graduate | elementary |
| subject | any short subject name, auto | infer from input |
| difficulty | easy, standard, advanced | standard |
| tone | warm (default), cool, neutral, auto | warm for elementary; cool for university/advanced; neutral otherwise |
| style | cartoon, pixar (default), 3d, realistic, comic (legacy), auto | pixar for elementary; realistic for university/advanced; comic otherwise |
| duration | 30 through 300 seconds, auto | measured narration plus short transitions; 60 seconds with sound off |
| ratio | 1:1, 1:2, 2:1, 4:3, 3:4, 16:9, 9:16, 3:2, 2:3, 21:9, 9:21, auto | 16:9 |
| resolution | 360p, 480p, 720p, 1080p, 2K, 4K, auto | 720p |
| sound | on, off, auto | on |
| language | codes below, auto | English |
| speaker | resource-compatible Seed Speech voice ID | ordinary narration: caller voice, otherwise `zh_female_vv_uranus_bigtts`; speaking portraits require a reviewed language-compatible cast |
| resource | Seed-Speech resource ID | seed-tts-2.0 |
| speech_provider | auto, seed-speech, seed-audio | Seed Audio 1.5; Seed Speech only if explicitly selected |
| fps | 12 through 60, Python/options JSON | 24 |

`pixar` selects polished family-animation styling; `3d` preserves physically
shaded textures and materials; `comic` retains legacy 2D comic styling.
Resolution is the short edge: 360, 480, 720, 1080, 1440, or 2160 pixels.
Dimensions are rounded to even values for H.264. For example, 720p with 9:16
is 720 × 1280, and 720p with 16:9 is 1280 × 720.
The default 720p/16:9 frame is 1280 × 720. Warm/Pixar are the omitted-option
defaults for every level; explicit automatic tone/style use the audience mapping.
`--presentation auto|spatial|board` selects the visual route. Auto chooses a
supported subject world; a board is an explicit choice. `lesson.world` can select
geometry, gravitation, tectonics, digestion, mathematics, objects, process, concept, or mixed.
`scene.shot` can be auto, wide, detail, overhead, or section. See [worlds](worlds.md)
for their scope and the optional local rendering dependencies.
Preschool follows the elementary automatic appearance mapping; graduate follows
university. Auto duration stays unresolved during planning and resolves only
after audio measurement. Too little speech for a 30-second clip or too much for
300 seconds requires a script revision. Explicit durations also reject gaps
above three seconds rather than silently changing the requested duration.

Presenter CLI flags are separate from VideoOptions: repeat `--presenter-voice`
(masculine, feminine, neutral) for each speaking portrait. Optional
`--presenter-age` accepts child, teen, young-adult, adult or older-adult and
must cover every presenter when supplied. Omission uses adult narration.
These are reviewed performance directions, not identity or precise age claims.
Both directions participate in speech caching and saved-project compatibility.

| Code | Language | Code | Language |
| --- | --- | --- | --- |
| zh | Chinese | ja | Japanese |
| ko | Korean | th | Thai |
| id | Indonesian | vi | Vietnamese |
| ms | Malay | fil | Filipino |
| en | English | de | German |
| fr | French | pt-BR | Brazilian Portuguese |
| pt-PT | European Portuguese | es | Spanish |
| it | Italian | ru | Russian |
| nl | Dutch | pl | Polish |
| tr | Turkish | sv | Swedish |
| fi | Finnish | da | Danish |
| no | Norwegian | cs | Czech |
| hu | Hungarian | el | Greek |
| ro | Romanian | ar | Arabic |
| hi | Hindi | | |

All 29 codes are accepted. Actual synthesis depends on the selected voice,
resource and account access. Use `--seed-languages` to declare the caller's
verified Seed Speech coverage. Configuration support does not establish
pronunciation or pedagogy verification in every language.

Scene visuals: `fractions`, `triangle`, `derivative`, `integral`, `number_line`,
`bars`, `text`, `multiplication_table`, `trigonometry`, `solution_steps`,
`continental_drift`, `oxidation`, `diagram`.
Use `stage` 0–5 for a teaching progression. Fractions accept two fractional
values whose sum is at most one, triangles two positive perpendicular legs, derivatives one positive x coordinate
on f(x)=x², integrals one positive upper bound on [0,b] for f(x)=x², and number lines/bars lists of numeric values.
`trigonometry` requires one angle in degrees, greater than zero and at most 90.
It animates a unit-circle radius and its horizontal/vertical projections.
`solution_steps` requires 1–4 `steps`, each containing 1–120 characters.
Complete equations appear in order with a traced active transformation.

`multiplication_table` takes one integer row from 1 to 9. Stage 0 reveals that
row's facts in a readable grid, stage 1 shows the full 45-product triangle, and
stage 2 demonstrates three equal groups of three (use value 3).
Fact highlighting progresses proportionally through the actual scene audio;
it is not a word-level alignment claim. Complete recitation may need more than
60 seconds. Measure the speech and keep every fact intact.

`continental_drift` animates schematic Pangaea separation, evidence marks and
a spreading ridge; it is not a scaled reconstruction. `oxidation` specifically
models `2Mg + O₂ → 2MgO`, retaining the same four atoms and distinguishing ionic
formula units from molecules. Do not use these visuals for unrelated processes.

`diagram` contains 2–8 uniquely named `nodes`, each with `id`, `label`, normalized
`x`/`y` in 0.12–0.88, optional `to_x`/`to_y`, and `shape` (`box` or `circle`).
Up to 12 `links` identify `source` and `target` node IDs. Nodes reveal in order,
move toward the optional destination and connect with traced arrows. Use this
for cause/effect, grammar structures, historical sequences and other concepts.
Avoid overlapping labels. New visual code can be drafted with `draft-code`;
the caller reviews and executes it separately as described in code-generation.md.
