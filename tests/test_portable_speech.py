"""Native speech contract, credential isolation and all requested language routes."""
import base64
import io
import json
import math
import struct
import wave

import httpx
import pytest

from code2video.contracts import LANGUAGES, VideoOptions
from code2video.adapters.portable import PortableService
from code2video.runtime import Command, load_settings
from code2video.adapters.seed_speech import join_audio
from code2video.speech import SEED_LOCALES, select_engine


def audio_bytes():
    stream = io.BytesIO()
    with wave.open(stream, "wb") as output:
        output.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        output.writeframes(b"".join(struct.pack("<h", int(2000 * math.sin(i * .1)))
                                   for i in range(2400)))
    return stream.getvalue()


def packets(audio, terminal=True):
    messages = [{"code": 0, "sentence": {"text": "speech"}},
                {"code": 0, "data": base64.b64encode(audio).decode()}]
    if terminal:
        messages.append({"code": 20000000, "usage": {"text_words": 2}})
    return "".join(json.dumps(item) for item in messages).encode()


@pytest.mark.parametrize("language", list(LANGUAGES) + ["auto"])
def test_all_languages_default_to_model_audio(tmp_path, language):
    settings = load_settings(root=tmp_path)
    assert select_engine(VideoOptions(language=language), settings=settings) == "seed-audio"


def test_portuguese_variants_are_not_collapsed():
    assert SEED_LOCALES["pt-BR"] == "pt-br"
    assert SEED_LOCALES["pt-PT"] == "pt"


def test_stream_handles_split_json_utf8_and_sentence_metadata():
    raw = (b'{"code":0,"data":""}{"code":0,"sentence":{"text":"' +
           "é".encode() + b'"}}' + packets(b"audio"))
    joined, usage = join_audio([raw[i:i + 1] for i in range(len(raw))])
    assert joined == b"audio" and usage == {"text_words": 2}


def test_speech_character_usage_is_preserved_without_inventing_tokens():
    raw = (b'{"code":0,"data":"YQ==","usage":{"text_words":5}}'
           b'{"code":20000000}')
    assert join_audio([raw]) == (b"a", {"text_words": 5})


@pytest.mark.parametrize("raw", [
    packets(b"audio", terminal=False), b'{"code":0,"data":"%%%"}',
    b'{"code":20000000}', packets(b"audio") + b'{"code":0}',
    b'{"code":4}', b'{"code":0', b"[]", b"\xff",
])
def test_incomplete_or_invalid_speech_is_never_accepted(raw):
    with pytest.raises(RuntimeError):
        join_audio([raw])


def test_native_speech_uses_separate_credentials_and_retains_one_receipt(monkeypatch, tmp_path):
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path / "cache"))
    settings = load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BACKEND": "openai", "CODE2VIDEO_BASE_URL": "https://text.invalid/v1",
        "CODE2VIDEO_API_KEY": "text-fixture", "SPEECH_BASE_URL": "https://speech.invalid/api/v3",
        "SPEECH_APIKEY": "speech-fixture"})
    original, calls = httpx.Client, []
    def handle(request):
        calls.append(request)
        assert str(request.url) == "https://speech.invalid/api/v3/tts/unidirectional"
        assert request.headers["X-Api-Key"] == "speech-fixture"
        assert "Authorization" not in request.headers
        body = json.loads(request.content)["req_params"]
        assert json.loads(body["additions"]) == {"explicit_language": "pt"}
        return httpx.Response(200, content=packets(audio_bytes()),
                              headers={"x-tt-logid": "fixture-request"})
    monkeypatch.setattr("code2video.adapters.seed_speech.httpx.Client",
                        lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs))
    service = PortableService(settings)
    command = Command(capability="speech.tts", prompt="Speech test", options={"language": "pt"})
    first = service.execute(command)
    assert first.request_id == "fixture-request" and first.assets[0].measurements["samples"] > 0
    assert service.execute(command).job_id == first.job_id and len(calls) == 1
    for record in service.directory.glob("*.json"):
        assert "speech-fixture" not in record.read_text()
        assert "text-fixture" not in record.read_text()


def test_native_speech_never_uses_text_key_as_fallback(monkeypatch, tmp_path):
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path / "cache"))
    settings = load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BASE_URL": "https://text.invalid/v1", "CODE2VIDEO_API_KEY": "text-fixture",
        "SPEECH_BASE_URL": "", "SPEECH_APIKEY": "",
        "CODE2VIDEO_SPEECH_BASE_URL": "", "CODE2VIDEO_SPEECH_API_KEY": ""})
    with pytest.raises(ValueError, match="own speech"):
        PortableService(settings).execute(Command(capability="speech.tts", prompt="Speech"))


def test_partial_native_speech_does_not_trigger_a_second_post(monkeypatch, tmp_path):
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR", str(tmp_path / "cache"))
    settings = load_settings(root=tmp_path, mode="live", overrides={
        "CODE2VIDEO_BACKEND": "openai", "SPEECH_BASE_URL": "https://speech.invalid/api/v3",
        "SPEECH_APIKEY": "speech-fixture"})
    original, calls = httpx.Client, []
    def handle(request):
        calls.append(request)
        return httpx.Response(200, content=packets(b"partial", terminal=False))
    monkeypatch.setattr("code2video.adapters.seed_speech.httpx.Client",
                        lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs))
    service = PortableService(settings)
    command = Command(capability="speech.tts", prompt="Speech")
    with pytest.raises(RuntimeError, match="terminal"):
        service.execute(command)
    with pytest.raises(RuntimeError, match="no duplicate POST"):
        service.execute(command)
    assert len(calls) == 1 and not list(service.directory.glob("*.mp3"))


def test_explicit_compatible_tts_keeps_caller_voice_and_protocol(tmp_path):
    settings = load_settings(root=tmp_path, overrides={
        "CODE2VIDEO_TTS_MODEL": "caller-tts", "CODE2VIDEO_TTS_VOICE": "caller-voice"})
    assert settings.get("CODE2VIDEO_SPEECH_PROTOCOL") == "openai"
    assert settings.get("SPEECH_TTS_SPEAKER") == "caller-voice"


def test_verified_account_profile_partitions_all_languages(tmp_path):
    fallback = {"ko", "th", "ru", "el", "ar", "hi"}
    settings = load_settings(root=tmp_path, overrides={
        "CODE2VIDEO_SEED_SPEECH_LANGUAGES": ",".join(sorted(set(LANGUAGES) - fallback))})
    for language in LANGUAGES:
        assert select_engine(VideoOptions(language=language), settings=settings) == "seed-audio"
        if language not in fallback:
            assert select_engine(VideoOptions(language=language,speech_provider="seed-speech"),settings=settings)=="seed-speech"


def test_configured_multilingual_voice_is_valid_for_portable_pipeline(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from code2video.pipeline import prepare
    from code2video.subjects import subject_lesson
    settings = load_settings(root=tmp_path, overrides={"CODE2VIDEO_BACKEND": "harness"})
    lesson = subject_lesson("oxidation", "middle").model_copy(update={"language": "fr"})
    cache = SimpleNamespace(service=SimpleNamespace(settings=settings),
        get=Mock(return_value={"measurements": {"duration_seconds": 8}, "sha256": "a" * 64}))
    result = prepare(lesson, VideoOptions(language="fr", level="middle",speech_provider="seed-speech"), cache)
    assert result["speech_engine"] == "seed-speech"
    speech = [call for call in cache.get.call_args_list if call.args[0] == "speech.tts"]
    assert speech and all(call.kwargs["options"]["language"] == "fr" for call in speech)
