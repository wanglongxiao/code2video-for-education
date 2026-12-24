import json
import pytest
from code2video.casting import cast_voices
from code2video.contracts import VideoOptions


def test_cast_replaces_wrong_default_and_tracks_scene_order():
    s={"CODE2VIDEO_SPEECH_PROTOCOL":"seed-speech","SPEECH_TTS_SPEAKER":"zh_female_vv_uranus_bigtts"}
    result=cast_voices(["masculine","feminine"],2,VideoOptions(speech_provider="seed-speech").resolved(),s)
    assert [r["speaker"] for r in result]==["en_male_tim_uranus_bigtts","en_female_stokie_uranus_bigtts"]
    with pytest.raises(ValueError):
        cast_voices([],1,VideoOptions().resolved(),s)
    with pytest.raises(ValueError):
        cast_voices(["masculine"],1,VideoOptions(speaker="en_female_stokie_uranus_bigtts").resolved(),s)


def test_caller_catalog_scopes_voice_to_language(tmp_path):
    path=tmp_path/"voices.json"
    path.write_text(json.dumps([{"id":"actor","voice":"neutral","languages":["fr"]}]))
    settings={"CODE2VIDEO_SPEECH_PROTOCOL":"openai","SPEECH_TTS_SPEAKER":"unused"}
    assert cast_voices(["neutral"],1,VideoOptions(language="fr",speech_provider="seed-speech").resolved(),settings,path)[0]["speaker"]=="actor"
    with pytest.raises(ValueError):
        cast_voices(["neutral"],1,VideoOptions(language="ja",speech_provider="seed-speech").resolved(),settings,path)


def test_age_direction_changes_prompt_and_requires_matching_catalog(tmp_path):
    from code2video.casting import voice_instruction
    options = VideoOptions().resolved()
    young = cast_voices(["feminine"], 1, options, {}, ages=["young-adult"])[0]
    older = cast_voices(["feminine"], 1, options, {}, ages=["older-adult"])[0]
    assert young["age_group"] == "young-adult"
    assert "young adult woman" in voice_instruction(young)
    assert voice_instruction(young) != voice_instruction(older)
    with pytest.raises(ValueError):
        cast_voices(["feminine"], 1, options, {}, ages=["unknown"])
    with pytest.raises(ValueError):
        cast_voices(["feminine"], 1, options, {}, ages=["adult", "teen"])
    with pytest.raises(ValueError, match="catalog"):
        cast_voices(["feminine"], 1, options.model_copy(update={
            "speech_provider": "seed-speech"}), {}, ages=["young-adult"])
    path = tmp_path/"voices.json"
    path.write_text(json.dumps([{"id":"reviewed-young", "voice":"feminine",
        "age_group":"young-adult", "languages":["en"]}]))
    selected = cast_voices(["feminine"], 1, options.model_copy(update={
        "speech_provider": "seed-speech"}), {}, path, ages=["young-adult"])
    assert selected[0]["speaker"] == "reviewed-young"


def test_replay_rejects_missing_wrong_age_voice_and_scene_cast():
    from copy import deepcopy
    from code2video.casting import validate_presenter_speech
    cast = cast_voices(["feminine","masculine"], 2, VideoOptions().resolved(), {},
                       ages=["young-adult","adult"])
    prepared = {"options":{"sound":"on"}, "lesson":{"language":"en","scenes":[
        {"acting":{"pose":1}}, {"acting":{"pose":0}}]},
        "production_media":{"characters":[{"mouth":[1], "casting":c} for c in cast]},
        "speech":[{"casting":deepcopy(cast[1])}, {"casting":deepcopy(cast[0])}]}
    validate_presenter_speech(prepared)
    for section, index, field, value in [
        ("speech", 1, "voice", "masculine"),
        ("speech", 1, "age_group", "older-adult"),
        ("speech", 1, "language", "zh"),
        ("speech", 1, "engine", "seed-speech"),
        ("speech", 1, "speaker", "another-voice"),
        ("characters", 0, "voice", "masculine")]:
        changed = deepcopy(prepared)
        records = changed["speech"] if section == "speech" else changed["production_media"]["characters"]
        records[index]["casting"][field] = value
        with pytest.raises(ValueError, match="Regenerate"):
            validate_presenter_speech(changed)
    for section in ("speech", "characters"):
        changed = deepcopy(prepared)
        records = changed["speech"] if section == "speech" else changed["production_media"]["characters"]
        records[0].pop("casting")
        with pytest.raises(ValueError, match="Regenerate"):
            validate_presenter_speech(changed)
    changed = deepcopy(prepared)
    changed["lesson"]["scenes"][0]["acting"]["pose"] = 0
    with pytest.raises(ValueError, match="Regenerate"):
        validate_presenter_speech(changed)
    validate_presenter_speech({"options":{"sound":"off"}})
    validate_presenter_speech({"options":{"sound":"on"}, "speech":[{}]})


def test_uncast_presenter_fails_before_renderer_starts(tmp_path, monkeypatch):
    from code2video import world_renderer
    from code2video.pipeline import render, finish_render
    prepared = {"composition":"spatial-world", "options":{"sound":"on"},
        "production_media":{"characters":[{"mouth":[1]}]},
        "lesson":{"language":"en","scenes":[{}]}, "speech":[{}]}
    monkeypatch.setattr(world_renderer, "spatial_runtime",
                        lambda: pytest.fail("Do not start a renderer for incompatible audio"))
    with pytest.raises(ValueError, match="Regenerate"):
        render(prepared, tmp_path, tmp_path/"output")
    with pytest.raises(ValueError, match="Regenerate"):
        finish_render(prepared, tmp_path, tmp_path, None, None, 0, 0, {}, [], {})


def test_replay_preflight_rejects_uncast_audio(tmp_path, monkeypatch, capsys):
    from code2video import cli
    from code2video.visuals import presenter
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR",str(tmp_path/"cache"))
    monkeypatch.setattr(cli,"PROJECT_ROOT",tmp_path)
    monkeypatch.setattr(presenter,"saved_motion",lambda p: {"tracks":[]})
    path = tmp_path/"prepared.json"
    path.write_text(json.dumps({"options":{"sound":"on"}, "lesson":{"language":"en","scenes":[{}]},
        "production_media":{"characters":[{"mouth":[1]}]}, "speech":[{}]}))
    assert cli.main(["preflight","--for","render","--prepared",str(path)]) == 2
    assert "regenerate_presenter_audio_for_selected_cast" in json.loads(capsys.readouterr().out)["missing"]


def test_short_digestion_keeps_every_structural_stage():
    from code2video.inputs import Source
    from code2video.planning import local_compile
    from code2video.subjects import subject_lesson
    short = local_compile(Source(kind="topic", text="human digestive system structure", sha256="0"*64),
                          VideoOptions(duration=40).resolved()).lesson
    full = subject_lesson("human digestive system structure", "elementary")
    assert short.world == "digestion"
    assert [s.stage for s in short.scenes] == list(range(6))
    text = " ".join(s.narration for s in short.scenes).lower()
    for organ in ("mouth", "esophagus", "stomach", "liver", "gallbladder", "pancreas",
                  "small intestine", "large intestine", "rectum", "anus"):
        assert organ in text
    assert len(text.split()) < sum(len(s.narration.split()) for s in full.scenes)
