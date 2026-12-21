# Narration routing and timing

Default `speech_provider=auto` uses Seed Speech when the selected resource and
voice cover the language, and `seed-audio-1.5` otherwise. This rule applies to
every operating system. `--speech-provider seed-speech` forces coverage checking;
`seed-audio` selects model audio explicitly; `macos` is an explicit local override.
The legacy Computer Use flag no longer changes automatic speech selection.
Sound off makes no speech requests.

## Coverage

Prefer the caller's verified comma-separated declaration
`CODE2VIDEO_SEED_SPEECH_LANGUAGES` or `--seed-languages`. Otherwise, for
`seed-tts-2.0`, the documented base languages are:

`zh,en,ja,es,id,pt-BR,pt-PT,ko,it,de,fr,th,vi,ru,fil,ms,ar,pl,tr,sv`.

The documented `zh_*_uranus_bigtts` family additionally supports
`nl,no,fi,da,cs,hu,el,ro,hi`. English-only `en_*` voices are treated as English
only. Other resources conservatively use Chinese/English until the caller
declares their actual coverage. The matching voice must still be available to
the account. A missing credential or provider error is not a coverage signal:
retain the original failure rather than resubmitting through another model.

Source checked 2026-12-15:
[official streaming TTS resource and language contract](https://docs.volcengine.com/docs/6561/2528925?lang=zh).
Regional accounts and voices may expose a narrower set than this protocol.
The caller should narrow its declaration accordingly.
For an unverified regional account, probe short samples and record a separate
verified capability profile before a long render. Empty audio, even with an HTTP
200 and terminal success marker, is a failed probe. A reviewed profile may select
Seed Audio for languages outside the locally verified set; it must not claim that
those languages are universally unsupported. Do not silently change coverage or
resubmit to another provider in response to a generation error.

Pass language explicitly to the native speech tool. Map `zh` to `zh-cn`,
`pt-BR` to `pt-br`, `pt-PT` to `pt`, and `es` to `es-mx`. Portuguese variants
must remain distinct; auto language detection defaults to Brazilian Portuguese.
Use the requested language in the Seed Audio verbatim narration prompt.
`--audio-model` / `CODE2VIDEO_AUDIO_MODEL` selects the caller's deployment ID;
the fallback model name is `seed-audio-1.5`.

## Provider integration

Harness requests retain the selected model, language, speaker and resource.
For native Seed Speech use `speech.tts`; Seed Audio uses `modelark.audio`.
The latter requests narration only, with no music or added words.
Portable direct mode includes a native HTTP streaming adapter with no vendor SDK.
Configure a caller-owned `SPEECH_BASE_URL` (including the native API prefix) and
`SPEECH_APIKEY`, or `CODE2VIDEO_SPEECH_BASE_URL` and `CODE2VIDEO_SPEECH_API_KEY`.
The runtime appends `/tts/unidirectional`. Speech credentials never inherit the
text service credentials. With no caller voice, the default is
`zh_female_vv_uranus_bigtts` with `seed-tts-2.0`, the documented 29-language family.
An explicit caller voice takes precedence and can narrow coverage.
`CODE2VIDEO_SPEECH_PROTOCOL=auto` selects native Seed Speech unless an explicit
`CODE2VIDEO_TTS_MODEL` selects OpenAI-compatible `/audio/speech`.
Set `seed-speech` or `openai` to choose the protocol explicitly.
Use the harness for connected tools or another wire protocol. Direct Seed Audio
uses `/contents/generations` and measures the downloaded WAV response.

Explicit macOS mode compiles the bundled AVSpeechSynthesizer bridge and selects
a matching installed locale. It never opens a window or substitutes another
language. Missing voices fail. No external tokens are used for local synthesis.

## Complete narration and bounded gaps

Synthesize complete segments concurrently with the small image set. Cache by
text, model, language, voice, resource and provider identity. Use measured audio
durations, never character-to-time estimates, for final scheduling.

`auto` resolves to measured speech plus about 0.8 seconds per scene, bounded by
30–300 seconds. Explicit durations preserve the request only when complete
speech and gaps of at most three seconds fit. A short script that cannot fill
30 seconds without long gaps must be expanded; a script longer than 300 seconds
must be revised or split into separately requested videos. Never trim words.

The final mixed audio is checked with FFmpeg `silencedetect` at -40 dB and
0.15-second minimum silence. Any measured pause over three seconds fails
verification, including provider-produced internal pauses. This is an acoustic
check, not a claim of word-level transcription or pronunciation accuracy.
Inspect narration and frames together; generated model audio may need ASR or
listening review to verify exact wording.

Report actual provider usage, request IDs, audio seconds and phase timings.
Seed Speech character billing is not a model token count. Missing token
counters remain unknown; never convert characters into estimated tokens.
