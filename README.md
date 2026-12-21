# Code2Video for Education

[简体中文](README.zh-CN.md) · [Download the Skill](https://github.com/wanglongxiao/code2video-for-education/releases/latest/download/code2video.zip) · [Import guide](CODE2VIDEO-IMPORT-GUIDE.md) · [Changelog](CHANGELOG.md)

**Turn a prompt, worksheet, screenshot, or PDF into an animated teaching video.** Give your AI assistant a topic, a problem, or a lesson plan. Code2Video turns the explanation into moving diagrams, 3D demonstrations, captions, and a narrated MP4.

The goal is to make video lessons easy to create across ages and subjects, with any AI host that exposes the capabilities the task needs. Built-in animation covers examples such as fractions, Pythagoras, calculus, gravity, plate tectonics, and chemistry. For new subjects, the assistant can write a structured lesson, use animated diagrams, or draft new animation code for review.

## Get started

1. Download [`code2video.zip`](code2video.zip). Import it into an AI chatbot or harness with custom Skill support. If there is no ZIP importer, extract it and ask the assistant to read `code2video/SKILL.md`.
2. Let the assistant run the host preflight. It checks shell access, runtime dependencies, permission to install missing tools, and evidence for coding, image generation, and TTS. A chat-only host without code execution cannot render the MP4.
3. Paste a prompt and attach any source files. The assistant should return the MP4, captions, useful previews, and a generation manifest.

> Use code2video to make a 60-second English animation for elementary school students. Slice a pizza to show why one half equals two quarters.
>
> Use code2video to make a Pixar-style Japanese teaching video about the Pythagorean theorem. Show how the areas of the two smaller squares relate to the largest square.
>
> Use code2video to solve the attached PDF problem. Show each step and verify the answer. Make a 90-second, 9:16 video in Spanish.

**Aim for about 3–4 minutes for a typical short lesson after setup.** That is a planning target, not a guarantee or measured average. Model response times, first-run installs, provider queues, video length, resolution, and complexity all affect the result.

## What it supports

| Setting | Supported values | If omitted |
| --- | --- | --- |
| Teaching input | Topic prompt, written question, UTF-8 text file, text or scanned PDF, question image, or reviewed Lesson JSON | Supply a topic or question for your own lesson; the CLI can run a built-in sample |
| Audience | Preschool, elementary, middle school, university, graduate | Elementary |
| Subject and difficulty | Subject inferred from input or set explicitly; easy, standard, advanced | Inferred subject; standard difficulty |
| Duration | 30–300 seconds, or `auto` | Measured narration plus short transitions; 60 seconds if sound is off |
| Style | Cartoon, Pixar-style (`pixar`), 2D comic, realistic, `auto` | Realistic |
| Color tone | Warm, cool, neutral, `auto` | Warm |
| Aspect ratio | 1:1, 1:2, 2:1, 4:3, 3:4, 16:9, 9:16, 3:2, 2:3, 21:9, 9:21 | 4:3 |
| Resolution | 360p, 480p, 720p, 1080p, 2K, 4K; measured on the short edge | 720p (960 × 720 at 4:3) |
| Frame rate | 12–60 fps through the options JSON | 24 fps |
| Narration | On or off; use a compatible host tool, API, or explicitly selected macOS voice | On |
| Language | 29 language options; voice access varies by provider | English |
| Output | H.264 MP4, SRT captions, previews, and a manifest | Generated in a new output folder |

**Languages:** Chinese (`zh`), Japanese (`ja`), Korean (`ko`), Thai (`th`), Indonesian (`id`), Vietnamese (`vi`), Malay (`ms`), Filipino (`fil`), English (`en`), German (`de`), French (`fr`), Brazilian Portuguese (`pt-BR`), European Portuguese (`pt-PT`), Spanish (`es`), Italian (`it`), Russian (`ru`), Dutch (`nl`), Polish (`pl`), Turkish (`tr`), Swedish (`sv`), Finnish (`fi`), Danish (`da`), Norwegian (`no`), Czech (`cs`), Hungarian (`hu`), Greek (`el`), Romanian (`ro`), Arabic (`ar`), and Hindi (`hi`). Available voices, fonts, and language quality depend on the host.

**Optional production media:** Add PNG, JPEG, or WebP character and background images (up to eight per role). A 0.5–300 second MP4, MOV, MKV, WebM, or AVI reference clip can guide palette and editing rhythm. To reuse its narrative structure, ask the assistant to review the storyboard and write a new lesson that follows the same beats. The original footage and audio are not inserted into the lesson.

## Run on your own host

Python 3.11+, FFmpeg, and ffprobe are required. Spatial rendering also uses Node.js 20+, Chrome or Chromium, and the supplied dependency setup. Imported Skills can use connected host tools or compatible APIs; the ZIP does not include an account or model access. Uploaded diagrams and scanned PDFs may also need vision. For a curated silent lesson, no image model, coding model, or TTS call is required.

From your intended output workspace, set `SKILL_DIR` to the extracted Skill folder. The first check works before installing Python packages:

```bash
python3 "$SKILL_DIR/scripts/run.py" preflight --for generate \
  --topic "Pythagorean theorem" --level middle --backend harness --sound off
```

After the [setup and preflight steps](CODE2VIDEO-IMPORT-GUIDE.md), run a local smoke test:

```bash
uv run --project "$SKILL_DIR" python "$SKILL_DIR/scripts/run.py" generate \
  --topic "Pythagorean theorem" --level middle --backend harness \
  --sound off --duration 30 --resolution 360p
```

To make **several videos in parallel**, ask the AI host to start one `generate` process per lesson in a separate job workspace, with its own output and cache. Start with two workers and adjust to the machine and provider limits. Within a lesson, image preparation and speech synthesis can also run concurrently. See the [parallel example](CODE2VIDEO-IMPORT-GUIDE.md#7-run-several-lessons-in-parallel).

Code2Video saves model calls by using local geometry and code for the frames, keeping image generation to the shots that need it, and reusing working lesson, artwork, and speech assets. A preflight check, a reviewed lesson plan, and saved media receipts help prevent avoidable reruns. New topics and unfamiliar visuals still need a teaching and playback check.

If you are building lessons, star the repo to follow updates or open an issue with a topic, target age, and the animation you would like to see.
