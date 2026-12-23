# Make an uploaded character speak

## Isolate the presenter first

`--presenter-image` (or a cast registered with `--speaker-mouth`) uses a
transparent RGBA texture even if the source was a JPEG. Existing usable
alpha is retained. For mostly uniform backdrops the default is a local
edge-connected mask: an enclosed white shirt or eye is not keyed by color.
For other backdrops supply one `--presenter-mask mask.png` per pose, or install
`onnxruntime` in the Skill Python environment and set `CODE2VIDEO_MATTE_MODEL`
to a trusted local U2NetP ONNX file. The Skill never fetches model weights
or uploads portraits for segmentation. Unsupported backdrops without either
route stop before TTS. A supplied mask takes precedence: a single grayscale
PNG, white subject and black background, same upright dimensions and padding.
Soft edges are allowed. Decorative characters and background uploads keep
their original appearance. The cast record includes the selected `matte` method.

Check the normalized texture on both light and dark surfaces, especially eyes,
hair, hands and clothing that touches the backdrop. The border heuristic and
salience model cannot guarantee identity separation in a crowd; use a reviewed
mask when the initial cut is wrong. Do not change the canvas for lip landmarks.

## Register the mouth and casting

Treat “use this person to explain” as a speaking role. With the host's image
viewer or authorized vision capability, inspect the upright original image.
Choose the left corner, center and right corner of the **resting lip seam** in
image order. Divide each x by image width and y by image height, including
transparent padding. Do this once per portrait; do not ask the user to mark
points the host can see. Do not guess a fixed fraction of face or image height.
If the mouth is too small, obscured, wide open or seen in profile, request a
larger front-facing resting portrait. Accurate registration matters more than
matching every phoneme for this local technique.

```bash
# Coordinates illustrate the format; measure the actual portrait.
code2video generate --live --backend harness --topic "Pythagorean theorem" \
  --level middle --presenter-image guide.png --presenter-voice masculine \
  --speaker-mouth '0.39,0.58;0.50,0.60;0.61,0.58'
```

Complete preflight with the same provider, sound and runtime settings. A
speaking presenter needs a usable provider voice or verified cached audio and
[Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync/releases).
Install the host-compatible executable with its accompanying resources on PATH
or set `CODE2VIDEO_RHUBARB` to the executable. Check the runtime and installation
policy before setup. Non-speaking lessons do not need the aligner. Each landmark set is saved
with its normalized texture and source hash. The host can inspect the cast
record via `plan` before allocating any speech jobs. Repeat both flags in
matching order to rotate narrators by scene. `--character-image` remains the
decorative role; supplying `--speaker-mouth` for every character promotes
that cast to narrators. Backgrounds, reference clips and reviewed lessons
remain compatible with the spatial route.

Resolve one casting brief per presenter first: `masculine`, `feminine` or
`neutral`. This is a requested performance, not a determination of a person's
gender. Prefer user directions or fictional character metadata. A host can
inspect a fictional design and choose a matching performance. Clarify ambiguous
or real-person cases if the voice is unspecified. Never infer it from a
filename or classify a real person's identity from their features.

The default Seed Audio route receives the reviewed voice direction in its
narration prompt. It does not use legacy speaker IDs or guarantee an identical
speaker identity across requests. Listen to the completed lesson.
Optional native Seed Speech includes a small [published voice catalog](https://docs.byteplus.com/en/docs/byteplusvoice/voicelist).
For other languages or services, pass `--voice-catalog voices.json` with the
selected service's actual metadata, for example
`[{"id":"provider-voice-id","voice":"neutral","languages":["en"],"resource":"seed-tts-2.0"}]`.
Do not use this example ID. A named voice must match both the requested
presentation and language. Preflight blocks unreviewed or incompatible casts.
Providers offering model audio without named speakers receive a performance
instruction; validate the resulting timbre before delivery. This is not a
verified speaker identity. Cache keys include the selected voice or direction.

For English the recognizer uses the exact lesson transcript as a dialogue hint.
Other languages use the language-independent phonetic recognizer on the exact
provider audio, aligning closed, open and rounded mouth poses with smooth
transitions. It also analyzes the speech waveform locally. It
tapers the onset and release, reduces jaw opening for brighter consonants,
and interpolates the motion at the output frame rate. It deforms only a small
patch of the original lip texture before the optional performance mesh;
sound off keeps the original resting mouth. This is approximate timed viseme
animation, not a guarantee of phoneme-perfect articulation or head rotation.

Review at the intended display size. Check that both corners stay anchored,
the lips open on voiced syllables, return to rest during pauses, and stop at
the narration boundary. Inspect the MP4 with sound and compare decoded
frames, not just `mouth_open` in renderer telemetry. If placement is wrong,
correct the three points on the same source and reuse the cached narration.

## Facial expression and visible body motion

For an expressive presenter, use one `--presenter-motion pose.json` per
registered image. The host measures normalized `[x,y]` coordinates on the
final upright cutout including its padding, just as for the lip landmarks.
`head` has one face-center point; `eyes`, `brows` and `shoulders` each have
two points. `left_arm` and `right_arm` run shoulder → elbow → wrist/hand;
`left_leg` and `right_leg` run hip → knee → ankle. Use image-side left/right
consistently. Omit hidden joints, unseen legs and cropped limbs. A head-only
example of the file format (not universal coordinates):

```json
{"head":[[0.5,0.33]],"eyes":[[0.42,0.30],[0.58,0.30]]}
```

The renderer applies timed eye and brow movement, a small nod, breathing and
smooth limb emphasis at two presentation beats per scene. It reuses the
original image texture after lip alignment; it does not synthesize hands or
infer arbitrary semantic gestures. Without a motion map, legacy lip-only
output remains available. This is a 2D puppet, not full 3D motion capture.
Review the final video at native resolution, especially glasses, edges near
the wrists and the resting mouth. Rendering uses the existing local WebGL
runtime; a new generation service is not required for animation.

## Direct a presenter through a lesson

For a speaking lesson, put `acting` on each scene where intent matters:

```json
{"pose":1,"expression":"thinking","gesture":"chin_rest","start":0.2,"end":0.85}
```

`pose` is the zero-based index of a registered portrait. The same index selects
that portrait's voice, mouth and motion map. Reuse any pose, in any order.
One pose is held through the shot; switch at a scene cut in the narration gap.
Split a scene at a sentence boundary if the hand configuration must change.
`start`/`end` are fractions of the measured speech segment, **not word-level
timestamps**. Align the peak of the gesture to the relevant question or reveal.
`expression`: neutral, thinking, smile, surprise, approval. `gesture`: none,
nod, thumbs_up, half_turn, raise_arm, palms_together, open_palms, point, clap,
salute, chin_rest. Brows, mouth corners, nod and limb emphasis ease in and out;
the original audio still drives the visemes. Clap pulses both forearms; start
with opposing hands already close enough to meet. Keep half-turns nearly
frontal so both lip corners remain visible.

Hand signs and major silhouette changes rely on **matching pose artwork**.
Never label a relaxed hand as a thumbs-up. Reuse uploads; if authorized, one
reference-conditioned sheet can supply several consistent poses. Inspect the
hands, eye direction and resting mouth, remove the backdrop, split and mark each
pose before TTS. Without a prepared pose, use a feasible smaller gesture or
disclose the missing motion. `acting` is optional; existing rigs keep the
previous procedural behavior. Automatic rotation is used for undirected scenes.
