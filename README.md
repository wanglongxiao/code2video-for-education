# Code2Video for Education

[简体中文](README.zh-CN.md) · [Download the Skill](https://github.com/wanglongxiao/code2video-for-education/releases/latest/download/code2video.zip) · [Import guide](CODE2VIDEO-IMPORT-GUIDE.md) · [Changelog](CHANGELOG.md)

**Turn a prompt, worksheet, screenshot, or PDF into an animated teaching video.** Give your AI assistant a topic, a problem, or a lesson plan. Code2Video turns the explanation into moving diagrams, 3D demonstrations, captions, and a narrated MP4.

The goal is to make video lessons easy to create across ages and subjects, with any AI host that exposes the capabilities the task needs. Built-in animation covers examples such as fractions, Pythagoras, calculus, gravity, plate tectonics, and chemistry. For new subjects, the assistant can write a structured lesson, use animated diagrams, or draft new animation code for review.

## Get started

1. Download [`code2video.zip`](code2video.zip). Import it into an AI chatbot or harness with custom Skill support. If there is no ZIP importer, extract it and ask the assistant to read `code2video/SKILL.md`.
2. Let the assistant run preflight for coding ability, runtime/install permissions and the workspace `MODELARK_APIKEY`. If absent, enter it privately using the setup script in the import guide. Run the four bounded provider checks for coding, VLM, images and Seed Audio; keep the successful profile.
3. Paste a prompt and attach any source files. The assistant should return the MP4, captions, useful previews, and a generation manifest.

> Use code2video to make a 60-second English animation for elementary school students. Slice a pizza to show why one half equals two quarters.
>
> Use code2video to make a Pixar-style Japanese teaching video about the Pythagorean theorem. Show how the areas of the two smaller squares relate to the largest square.
>
> Use code2video to solve the attached PDF problem. Show each step and verify the answer. Make a 90-second, 9:16 video in Spanish.

> Use the attached illustrated presenter to explain the human digestive system in English. Give the character a friendly masculine voice. Follow a bite of toast from mouth to anus, and show separately where bile and pancreatic enzymes enter the small intestine. Deliver a 720p video with captions.

> Use this character as a photorealistic teacher with a feminine Mandarin voice. Solve x² − 5x + 6 = 0 by factoring and with the quadratic formula. Include both roots and verify them. Add subtle facial expression and arm gestures while she speaks.

> Use the uploaded illustrated guide to explain the eight-head, twenty-two-foot chicken-and-rabbit problem in Mandarin. Have her think at the question, point to the model during the swaps and smile at the final check. Reuse matching poses and narration; deliver the MP4 and captions.

> Use my uploaded teacher as the narrator. Remove the photo background, keep her glasses and white shirt, and use a feminine Mandarin voice. Explain why swapping a chicken for a rabbit adds two feet. Check the cutout and lip sync before delivery.

**Aim for about 3–4 minutes for a typical short lesson after setup.** That is a planning target, not a guarantee or measured average. Model response times, first-run installs, provider queues, video length, resolution, and complexity all affect the result.

## What it supports

| Setting | Supported values | If omitted |
| --- | --- | --- |
| Teaching input | Topic, written question, UTF-8 TXT/MD, unlocked text or scanned PDF, PNG/JPEG/WebP question image, or reviewed Lesson JSON | Supply a topic or question for your own lesson; the CLI can run a built-in sample |
| Audience | Preschool, elementary, middle school, university, graduate | Elementary |
| Subject and difficulty | Subject inferred from input or set explicitly; easy, standard, advanced | Inferred subject; standard difficulty |
| Duration | 30–300 seconds, or `auto` | Measured narration plus short transitions; 60 seconds if sound is off |
| Style | Cartoon, Pixar-style (`pixar`), `3d`, realistic, legacy 2D comic, `auto` | Pixar-style |
| Color tone | Warm, cool, neutral, `auto` | Warm |
| Aspect ratio | 1:1, 1:2, 2:1, 4:3, 3:4, 16:9, 9:16, 3:2, 2:3, 21:9, 9:21 | 16:9 |
| Resolution | 360p, 480p, 720p, 1080p, 2K, 4K; measured on the short edge | 720p (1280 × 720 at 16:9) |
| Frame rate | 12–60 fps through the options JSON | 24 fps |
| Narration | On or off; Seed Audio 1.5; explicit legacy Seed Speech also available | On |
| Language | 29 language options; voice access varies by provider | English |
| Output | H.264 MP4, SRT captions, previews, and a manifest | Generated in a new output folder |

Omitting style and tone gives Pixar-style and warm at every level. **Explicit `auto`** uses Pixar-style/warm for preschool or elementary, comic/neutral for middle school, and realistic/cool for university, graduate, or advanced difficulty. The default presentation is a subject-specific spatial demonstration; ask for `board` to use board instruction. There is no default uploaded presenter, background, or reference clip. For longer PDFs, select 1–4 pages (`--pages`) or identify them with a text query (`--query`).

The recommended Harness LLM and default internal LLM/VLM are `deepseek-v4-1-flash-261214` with **high** reasoning. The Skill cannot switch the host's active model; explicitly selected alternatives remain supported. Images default to `dola-seedream-5-0-flash-26091`, narration to **Seed Audio 1.5**, with bounded concurrent preparation. Direct ModelArk maps those media names to `dola-seedream-5-0-flash-260915` and `dola-seed-audio-1-5-261128`. Explicit deployments are preserved. One `MODELARK_APIKEY` serves the default routes. System voices are never used.

Speaking portraits require a reviewed masculine, feminine or neutral **voice brief**; no gender is inferred for real people. Seed Audio receives that direction in its prompt, so voice identity and articulation require listening review, not a claimed gender classifier or fixed speaker ID. Narration is checked for silence longer than three seconds.

**Languages:** Chinese (`zh`), Japanese (`ja`), Korean (`ko`), Thai (`th`), Indonesian (`id`), Vietnamese (`vi`), Malay (`ms`), Filipino (`fil`), English (`en`), German (`de`), French (`fr`), Brazilian Portuguese (`pt-BR`), European Portuguese (`pt-PT`), Spanish (`es`), Italian (`it`), Russian (`ru`), Dutch (`nl`), Polish (`pl`), Turkish (`tr`), Swedish (`sv`), Finnish (`fi`), Danish (`da`), Norwegian (`no`), Czech (`cs`), Hungarian (`hu`), Greek (`el`), Romanian (`ro`), Arabic (`ar`), and Hindi (`hi`). Available voices, fonts, and language quality depend on the host.

**Optional production media:** Add PNG, JPEG, or WebP character and background images (up to eight per role). A 0.5–300 second MP4, MOV, MKV, WebM, or AVI reference clip can guide palette and editing rhythm. To reuse its narrative structure, ask the assistant to review the storyboard and write a new lesson that follows the same beats. The original footage and audio are not inserted into the lesson.

## Run on your own host

For a **speaking presenter**, attach a front-facing portrait with a visible,
resting mouth and say “use this character to explain the lesson.” The host
marks its lip seam and chooses a voice direction before synthesis. Supply
`--presenter-voice masculine`, `feminine` or `neutral` per speaker. The
selected voice must support the lesson language; an incompatible default is
not silently reused. Install Rhubarb Lip Sync for voiced portraits.
For natural movement the host also measures visible eyes, brows, shoulders and
limbs and passes `--presenter-motion`. With no map the CLI keeps lip-only
animation. Matching a drawing to live-action style requires a reference-aware
image tool; the default is to preserve supplied artwork.
Speaking portraits now get a transparent background by default. Clean alpha
is reused; a simple backdrop is removed locally. For busy backgrounds use
a reviewed `--presenter-mask` or optional local U2NetP segmentation. No model
download or image upload is implicit. Ordinary background images are unchanged.
For a directed performance, `scene.acting` chooses a registered pose, expression,
gesture and emphasis interval within a spoken scene. Without a direction the
cast rotates by scene. Unseen hand shapes require matching artwork.
Mouth shapes follow the final narration and return to rest in pauses without another model call. English alignment also uses the lesson transcript. See `references/presenter.md`
inside the Skill for the CLI flags and supported poses.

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
  --sound off --duration 30 --resolution 360p --brief
```

To make **several videos in parallel**, ask the AI host to start one `generate` process per lesson in a separate job workspace, with its own output and cache. Start with two workers and adjust to the machine and provider limits. Within a lesson, image preparation and speech synthesis can also run concurrently. See [parallel usage](CODE2VIDEO-IMPORT-GUIDE.md#5-reprocess-or-parallelize).

Code2Video saves model calls by using local geometry and code for the frames, keeping image generation to the shots that need it, and reusing working lesson, artwork, and speech assets. A preflight check, a reviewed lesson plan, and saved media receipts help prevent avoidable reruns. New topics and unfamiliar visuals still need a teaching and playback check.

For an agent-driven run, add `--brief`: detailed receipts stay on disk and
the terminal returns progress and the report path. Omit it for full terminal
output. Both modes use the same frames, encoding settings and verification.

Each video has its own `<topic>-<level>-<timestamp>-<id>/` project directory.
It includes `lesson.json`, `options.json`, `prepared.json`, local media under
`assets/`, captions, previews and a manifest. Move the whole folder and run
`code2video render --prepared /path/to/project/prepared.json --output /path/to/new-output`
to revise the layout without provider calls or the old cache. The Skill and
runtime dependencies are installed separately.

If you are building lessons, star the repo to follow updates or open an issue with a topic, target age, and the animation you would like to see.
