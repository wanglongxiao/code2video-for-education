import json
from pathlib import Path

from PIL import Image
import pytest

from code2video.delivery.project import write_project,restore_project
from code2video.runtime import digest,load_settings
from code2video.startup.preflight import provider_binding,service_inventory
from code2video.visuals.uploads import image_asset
from code2video.contracts import VideoOptions
from code2video.casting import cast_voices
from code2video.adapters.portable import PortableService


def test_changed_key_or_model_invalidates_direct_success(tmp_path):
    s=load_settings(root=tmp_path,overrides={"MODELARK_APIKEY":"fixture-a"})
    profile={"backend":"openai","binding":provider_binding(s),"coding":"tested","vision":"tested","image":"tested","tts":"tested"}
    assert service_inventory(s,profile,"openai","seed-audio")["vision"]["callable"]
    for override in ({"MODELARK_APIKEY":"fixture-b"},{"CODE2VIDEO_VISION_MODEL":"other"}):
        other=load_settings(root=tmp_path,overrides={"MODELARK_APIKEY":"fixture-a",**override})
        assert not service_inventory(other,profile,"openai","seed-audio")["vision"]["callable"]


def test_default_alias_mapping_is_not_applied_to_foreign_provider(tmp_path):
    s=load_settings(root=tmp_path)
    assert PortableService(s).model("modelark.audio")=="dola-seed-audio-1-5-261128"
    other=load_settings(root=tmp_path,overrides={"CODE2VIDEO_BASE_URL":"https://other.invalid/v1"})
    assert PortableService(other).model("modelark.audio")=="seed-audio-1.5"
    assert PortableService(other).model("modelark.vlm")=="deepseek-v4-1-flash-261214"


def test_default_cast_is_seed_audio_and_3d_is_valid():
    options=VideoOptions(style="3d").resolved()
    assert cast_voices(["feminine"],1,options,{})==[
        {"voice":"feminine","language":"en","engine":"seed-audio","speaker":None}]
    with pytest.raises(ValueError):
        cast_voices(["feminine"],1,options.model_copy(update={"speaker":"legacy-id"}),{})


def test_project_assets_move_and_detect_modified_assets(tmp_path,monkeypatch):
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR",str(tmp_path/"cache"))
    image=tmp_path/"actor.png";Image.new("RGBA",(30,30),(12,34,56,100)).save(image)
    record=image_asset(tmp_path,image)
    audio=tmp_path/"source.wav";audio.write_bytes(b"test source content")
    prepared={"speech":[{"path":str(audio),"sha256":digest(audio)}],"options":{},
              "scene_artwork":{},"production_media":{"characters":[record],"backgrounds":[],"reference":None}}
    folder=tmp_path/"project";folder.mkdir()
    write_project(prepared,tmp_path,folder)
    saved=json.loads((folder/"prepared.json").read_text())
    moved=tmp_path/"moved";folder.rename(moved)
    restored=restore_project(saved,moved/"prepared.json")
    assert Path(restored["speech"][0]["path"]).read_bytes()==audio.read_bytes()
    Path(restored["speech"][0]["path"]).write_bytes(b"modified")
    with pytest.raises(ValueError,match="integrity"):restore_project(saved,moved/"prepared.json")
    saved["speech"][0]["path"]="../source.wav"
    with pytest.raises(ValueError,match="inside"):restore_project(saved,moved/"prepared.json")
