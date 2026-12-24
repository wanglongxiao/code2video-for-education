import pytest
from PIL import Image,ImageDraw
from code2video.visuals.matte import apply_matte

def test_edge_connected_white_shirt_is_not_background():
    im=Image.new("RGBA",(100,100),"white");draw=ImageDraw.Draw(im)
    draw.rectangle((30,15,70,99),fill="black");draw.rectangle((33,45,67,88),fill="white")
    out,method=apply_matte(im)
    assert method=="edge-connected" and out.getpixel((50,60))[3]==255 and out.getpixel((4,4))[3]==0
    assert apply_matte(out)[1]=="source-alpha"

def test_mask_keeps_canvas_and_preserves_original_transparency(tmp_path):
    im=Image.new("RGBA",(50,60),(0,0,0,200));m=Image.new("L",im.size)
    ImageDraw.Draw(m).rectangle((10,10,30,40),fill=255);p=tmp_path/"mask.png";m.save(p)
    out,method=apply_matte(im,p)
    assert method=="host-mask" and out.getpixel((20,20))[3]==200 and out.getpixel((2,3))[3]==0
    with pytest.raises(ValueError,match="canvas"):apply_matte(im.resize((50,58)),p)

def test_complex_border_requires_explicit_route(monkeypatch):
    monkeypatch.delenv("CODE2VIDEO_MATTE_MODEL",raising=False)
    im=Image.new("RGBA",(100,100),"blue");ImageDraw.Draw(im).rectangle((50,0,99,99),fill="red")
    with pytest.raises(ValueError,match="Complex portrait background"):apply_matte(im)
