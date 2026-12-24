import json
import httpx
from code2video.adapters.portable import PortableService
from code2video.runtime import Command,load_settings


def test_only_explicit_rate_rejection_is_retried(tmp_path,monkeypatch):
    monkeypatch.setenv("CODE2VIDEO_CACHE_DIR",str(tmp_path/"cache"))
    monkeypatch.setattr("code2video.adapters.portable.time.sleep",lambda _:None)
    original=httpx.Client;calls=[]
    def handle(request):
        calls.append(json.loads(request.content))
        if len(calls)<3:return httpx.Response(429,headers={"retry-after":"1"})
        return httpx.Response(200,json={"choices":[{"message":{"content":"ok"}}]})
    monkeypatch.setattr(httpx,"Client",lambda **kwargs:original(transport=httpx.MockTransport(handle),**kwargs))
    service=PortableService(load_settings(root=tmp_path,mode="live"))
    command=Command(capability="modelark.text",prompt="same")
    assert service.execute(command).data["text"]=="ok"
    assert len(calls)==3 and all(c==calls[0] for c in calls)
    assert service.execute(command).data["text"]=="ok" and len(calls)==3
