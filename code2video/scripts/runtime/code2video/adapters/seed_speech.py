"""Native Seed Speech HTTP transport without a vendor SDK or host dependency."""
from __future__ import annotations

import base64
import codecs
import json

import httpx

from ..runtime import Result, measure


def stream_messages(chunks):
    decoder = codecs.getincrementaldecoder("utf-8")()
    parser, buffer = json.JSONDecoder(), ""
    try:
        for chunk in chunks:
            buffer += decoder.decode(chunk)
            if len(buffer) > 32 * 1024 * 1024:
                raise RuntimeError("Seed Speech message exceeds the size limit.")
            while buffer.strip():
                buffer = buffer.lstrip()
                try:
                    message, end = parser.raw_decode(buffer)
                except ValueError:
                    break
                if not isinstance(message, dict):
                    raise RuntimeError("Malformed Seed Speech message.")
                yield message
                buffer = buffer[end:]
        buffer += decoder.decode(b"", final=True)
        if buffer.strip():
            raise RuntimeError("Incomplete Seed Speech JSON stream.")
    except UnicodeError:
        raise RuntimeError("Invalid Seed Speech UTF-8 stream.") from None


def join_audio(chunks):
    audio, ended, usage = bytearray(), False, {}
    for message in stream_messages(chunks):
        if ended:
            raise RuntimeError("Seed Speech data follows the terminal message.")
        if isinstance(message.get("usage"), dict):
            usage.update(message["usage"])
        code = message.get("code")
        if code == 0:
            data = message.get("data")
            # Successful progress/timing packets can carry no audio. Completion
            # still requires both a terminal success packet and nonempty audio.
            if data in (None, ""):
                continue
            if not isinstance(data, str) or not data:
                raise RuntimeError("Empty Seed Speech audio chunk.")
            try:
                audio.extend(base64.b64decode(data, validate=True))
            except ValueError:
                raise RuntimeError("Invalid Seed Speech base64 audio.") from None
            if len(audio) > 250 * 1024 * 1024:
                raise RuntimeError("Seed Speech audio exceeds the size limit.")
        elif code == 20000000:
            ended = True
        else:
            raise RuntimeError(f"Seed Speech provider code {code}.")
    if not ended or not audio:
        raise RuntimeError("Seed Speech stream lacks complete audio and a terminal message.")
    return bytes(audio), usage


def synthesize(settings, command, key, directory):
    # Never fall back to a text/image URL or token for this distinct protocol.
    base = settings.get("CODE2VIDEO_SPEECH_BASE_URL") or settings.get("SPEECH_BASE_URL")
    token = (settings.get("CODE2VIDEO_SPEECH_API_KEY") if settings.get("CODE2VIDEO_SPEECH_BASE_URL")
             else settings.get("SPEECH_APIKEY"))
    if not base.startswith(("https://", "http://")) or not token:
        raise ValueError("Native Seed Speech requires its own speech base URL and API key.")
    speaker = command.options.get("speaker") or settings.get("SPEECH_TTS_SPEAKER")
    resource = command.options.get("resource") or settings.get("SPEECH_TTS_RESOURCE_ID")
    if not speaker or not resource:
        raise ValueError("Native Seed Speech requires a speaker and resource.")
    language = command.options.get("language")
    headers = {"X-Api-Key": token, "X-Api-Resource-Id": resource,
               "X-Api-App-Key": "aGjiRDfUWi", "X-Api-Request-Id": key,
               "X-Control-Require-Usage-Tokens-Return": "*"}
    body = {"user": {"uid": settings.get("SPEECH_APPID") or "code2video"},
            "req_params": {"text": command.prompt, "speaker": speaker,
                "audio_params": {"format": "mp3",
                                 "sample_rate": int(settings.get("SPEECH_TTS_SAMPLE_RATE", "24000"))},
                "additions": json.dumps({"explicit_language": language} if language else {})}}
    timeout = float(settings.get("CODE2VIDEO_TIMEOUT", "180"))
    with httpx.Client(timeout=timeout, follow_redirects=False) as client:
        with client.stream("POST", base.rstrip("/") + "/tts/unidirectional",
                           headers=headers, json=body) as response:
            request_id = response.headers.get("x-tt-logid") or response.headers.get("x-request-id")
            if not 200 <= response.status_code < 300:
                raise RuntimeError(f"Seed Speech HTTP {response.status_code}; original job {key}.")
            try:
                audio, usage = join_audio(response.iter_bytes())
            except RuntimeError as error:
                error.request_id = request_id
                raise
    path = directory / f"{key}.mp3"
    path.write_bytes(audio)
    return Result(status="passed", capability=command.capability, job_id=key,
                  model="seed-speech", request_id=request_id, usage=usage,
                  assets=[measure(settings, path, "audio")])
