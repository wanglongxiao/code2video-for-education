# Code2Video for Education

[简体中文](README.zh-CN.md) · [Download Skill ZIP](https://github.com/wanglongxiao/code2video-for-education/raw/refs/heads/main/code2video.zip) · [Import guide](CODE2VIDEO-IMPORT-GUIDE.md) · [Changelog](CHANGELOG.md)

**Turn a topic, question, worksheet or portrait into an animated teaching video.**
Code2Video builds moving explanations, narrated lessons and worked solutions,
then exports an MP4 with captions and a portable project for offline rendering.
It supports lessons with or without a speaking presenter.

Version **0.19.0** is a self-contained Skill. Use any AI host that can read files
and run the required tools. No TRAE installation, particular host LLM, original
checkout, vendor SDK, keychain or cloud storage account is required. Importing
the Skill does not provide models, paid API access or a rendering machine.

## Use the Skill

1. Download [`code2video.zip`](code2video.zip) and import it with your host's
   custom-Skill importer. If ZIP import is unavailable, extract the complete
   `code2video/` folder and ask the assistant to read `code2video/SKILL.md`.
2. Ask the assistant to run preflight. Generation requires Python 3.11+ and
   FFmpeg/ffprobe; spatial animation also needs Node.js 20+, Chromium and the
   pinned rendering packages. A chat-only host needs an external execution tool.
3. Choose connected host tools (`--backend harness`) or a direct API. ModelArk
   HTTP is the default; other compatible APIs need their own URL, key and
   supported model choices. Configure keys privately, never in a chat prompt.
4. Send your prompt and attach source files. The assistant reviews the teaching
   content, creates necessary media, renders and checks the video. See the
   [import guide](CODE2VIDEO-IMPORT-GUIDE.md) for exact setup commands.

The host keeps its selected LLM. Internal API model flags do not switch the
model running the assistant. Connected tools are integrated through a documented
request/response bridge; they are not discovered automatically.

## Prompt examples

**Concept, no presenter**

> Use code2video to make a 60-second English lesson about the area of a circle for elementary students. Use warm Pixar-style visuals, 16:9, 720p and narration. Animate the circle's sectors rearranging to explain A = πr². Do not add a presenter.

**Uploaded speaking presenter**

> Use code2video and the uploaded illustrated character as the presenter. Make a 40-second English lesson about the human digestive system. Use a young-adult feminine voice direction. Match the mouth to the actual narration and add natural head, shoulder and visible-arm movement. Keep the presenter and anatomy animation in one scene.

**Solve a PDF or screenshot**

> Use code2video to solve the attached PDF question on page 2 for middle school students. Explain every step, check the answer and keep all given conditions. Use Spanish narration, 90 seconds, 9:16 and 1080p.

**Automatically timed university lesson**

> Use code2video to explain derivatives and tangent lines at university level. Use realistic styling, a cool palette, English narration and 21:9. Choose the duration from the complete narration, within 30–300 seconds.

**Silent lesson and reference clip**

> Use code2video to make a silent 30-second 3D demonstration of the Pythagorean theorem, 16:9 and 720p. Use the attached reference clip to guide colors and pacing while creating a new teaching animation.

Natural-language times such as “40 seconds” or “1.5 minutes” are converted by
the host to seconds. CLI `--duration` accepts a number such as `40` or `90`,
or `auto`; it does not accept `40s`, `01:30` or `1.5m`.

## Supported features and inputs

| Area | Support |
| --- | --- |
| Teaching | Topic explanations and worked questions across mathematics, physics, chemistry, biology, language, history, geography, economics and other subjects |
| Audience | Preschool, elementary, middle school, university and graduate; easy, standard or advanced difficulty |
| Direct input | Topic text, written question, UTF-8 `.txt` / `.md`, reviewed Lesson JSON |
| Documents | Unlocked text PDFs, scanned PDFs, pages with diagrams; page or keyword selection |
| Question images | PNG, JPEG, WEBP |
| Production media | Character images, transparent presenters, backgrounds and local reference videos |
| Animation | Typed mathematical diagrams, moving objects, traced relationships, subject-specific spatial worlds and explicit board/tabletop layouts |
| Speaking presenter | Background removal, reviewed voice and age direction, audio-driven mouth motion, registered facial/body landmarks and reviewed acting poses |
| Narration | Seed Audio 1.5 by default; optional native Seed Speech, compatible TTS or connected host tools; sound-off mode skips synthesis |
| Reuse | Hash-checked lessons/media, compatible casting, saved mouth tracks and portable project assets |
| Delivery | H.264 MP4, SRT captions, preview frames/contact sheet, lesson/options, `prepared.json`, copied media and generation/verification receipts |
| Custom visuals | Draft new animation code for review; generated code is never executed automatically |

Question files are limited to **20 MiB**, normalized text to **6,000 characters**,
and question images to **2,200 pixels per edge / 20 million pixels**. Select
at most four PDF pages; longer documents require `--pages` or `--query`.
Keyword selection supports text PDFs up to 200 pages. Scanned books require
explicit page selection. See [input details](code2video/references/inputs.md).

Uploaded presenters require measured lip points and a reviewed voice direction.
Age direction is a creative performance brief, not an age inferred from a face.
Visible joints must be registered for body motion; hidden hands are not invented.
Mouth/body animation is lightweight 2D deformation, not full performance capture.
Reference analysis supplies palette/pacing evidence; narrative adaptation still
requires a reviewed topic-specific storyboard.

## Options and exact defaults

Omitting tone/style uses **warm/Pixar** at every level. Explicit `auto` for these
two options uses the audience mapping below. Other defaults resolve as shown.

| Option | Supported values | Omitted default / `auto` |
| --- | --- | --- |
| Level | `preschool`, `elementary`, `middle`, `university`, `graduate` | `elementary` |
| Subject | Any short subject name | `auto`: infer from input |
| Difficulty | `easy`, `standard`, `advanced` | `standard` |
| Tone | `warm`, `cool`, `neutral`, `auto` | Omitted: `warm`; auto: young learners warm, university/graduate or advanced cool, otherwise neutral |
| Style | `cartoon`, `pixar`, `3d`, `comic`, `realistic`, `auto` | Omitted: `pixar`; auto: young learners Pixar, university/graduate or advanced realistic, otherwise comic |
| Duration | Numeric **30–300 seconds** or `auto` | `auto`: complete measured narration plus short transitions; silent auto is 60 seconds |
| Ratio | `1:1`, `1:2`, `2:1`, `4:3`, `3:4`, `16:9`, `9:16`, `3:2`, `2:3`, `21:9`, `9:21`, `auto` | `16:9` |
| Resolution | `360p`, `480p`, `720p`, `1080p`, `2K`, `4K`, `auto` | `720p` |
| Sound | `on`, `off`, `auto` | `on` |
| Language | The 29 codes below or `auto` | English (`en`) |
| Presentation | `auto`, `spatial`, `board` | `auto`: supported subject world; board is an explicit choice |
| Frame rate | 12–60 through options JSON / Python | 24 fps |
| Speech provider | `auto`, `seed-audio`, `seed-speech` | `seed-audio` |
| Presenter voice | `masculine`, `feminine`, `neutral` | Required reviewed direction for each speaking presenter |
| Presenter age | `child`, `teen`, `young-adult`, `adult`, `older-adult` | Adult narration when omitted |
| Native Seed Speech | Compatible speaker/resource | Ordinary narration: configured voice, otherwise `zh_female_vv_uranus_bigtts`; resource `seed-tts-2.0`; presenters require compatible casting |

Resolution is the **short edge**, rounded to even dimensions: 720p/16:9 is
1280×720; 720p/9:16 is 720×1280; 2K/4K short edges are 1440/2160.
Fixed durations must fit all narration with paragraph gaps no longer than
three seconds. A conflicting script must be revised or given more time; speech
is never cut to fit. Style changes affect generated artwork/materials, not the
pixels of an existing uploaded image without a separate restyling step.

| Code | Language | Code | Language |
| --- | --- | --- | --- |
| `zh` | Chinese | `ja` | Japanese |
| `ko` | Korean | `th` | Thai |
| `id` | Indonesian | `vi` | Vietnamese |
| `ms` | Malay | `fil` | Filipino |
| `en` | English | `de` | German |
| `fr` | French | `pt-BR` | Brazilian Portuguese |
| `pt-PT` | European Portuguese | `es` | Spanish |
| `it` | Italian | `ru` | Russian |
| `nl` | Dutch | `pl` | Polish |
| `tr` | Turkish | `sv` | Swedish |
| `fi` | Finnish | `da` | Danish |
| `no` | Norwegian | `cs` | Czech |
| `hu` | Hungarian | `el` | Greek |
| `ro` | Romanian | `ar` | Arabic |
| `hi` | Hindi | | |

All language codes are accepted by the configuration. Actual synthesis needs
a compatible provider/voice and account access. All 29 languages, handwriting
quality and every subject/style/resolution combination have not been verified.

## Models and credentials

Internal API defaults are `deepseek-v4-1-flash-261214` for planning and vision,
`dola-seedream-5-0-flash-26091` for images, `seed-audio-1.5` for narration, and
`high` reasoning. Flags override process variables, then workspace `.env`, then
defaults. Vision is configured independently of the text model.

Use `--llm-model`, `--vision-model`, `--image-model` and `--audio-model` to select
available models. The default ModelArk route uses the caller's `MODELARK_APIKEY`;
compatible endpoints use their own key. The Harness bridge keeps credentials in
the host's connected tools. No AK/SK or live key is bundled.

See [providers](code2video/references/providers.md), [speech](code2video/references/speech.md)
and [security](docs/SECURITY.md). Only actual provider usage receipts count as
token measurements; missing counters remain unknown. Completion time depends
on the selected route, cache, provider and rendering machine.

## Source and maintenance

```text
code2video/                  # Complete importable Skill; sole runtime source
  SKILL.md
  references/                # Instructions loaded only when needed
  assets/templates/          # Input/configuration templates without secrets
  scripts/runtime/code2video/
scripts/                     # Audited release tooling
tests/                       # Portable regression tests and small fixtures
docs/                        # Maintenance, security and release verification
code2video.zip               # Current standalone release
code2video-package.json      # Archive hashes and redacted scan receipt
```

Developer setup and verification:

```bash
uv sync --group dev
uv run code2video plan --topic "circle area" --level elementary
uv run pytest -q
uv run python scripts/package_code2video.py
```

Packaging requires Gitleaks. Test outputs, caches, local configuration and
generated video projects stay out of Git and the ZIP.
See [maintenance](docs/MAINTENANCE.md) and [release verification](docs/VERIFICATION.md).
