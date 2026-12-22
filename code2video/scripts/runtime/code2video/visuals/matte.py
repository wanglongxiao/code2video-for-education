"""Portable presenter matting. Never crop or reposition the upright canvas."""
from statistics import median
from functools import lru_cache
import os
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


@lru_cache(maxsize=1)
def _session(path, stamp):
    import onnxruntime as ort
    return ort.InferenceSession(path,providers=["CPUExecutionProvider"])


def model_alpha(rgb):
    """Optional preinstalled U2NetP; no runtime downloads or remote uploads."""
    path=Path(os.environ.get("CODE2VIDEO_MATTE_MODEL","")).expanduser()
    if not path.is_file():
        raise ValueError("Complex portrait background: configure a local U2NetP ONNX model or supply --presenter-mask.")
    try:
        import numpy as np
        session=_session(str(path.resolve()),path.stat().st_mtime_ns)
    except ImportError as exc:
        raise ValueError("Install onnxruntime or supply a reviewed presenter mask.") from exc
    a=np.asarray(rgb.resize((320,320),Image.Resampling.LANCZOS),dtype=np.float32)
    a/=max(1,float(a.max()))
    a=(a-[.485,.456,.406])/[.229,.224,.225]
    out=session.run([session.get_outputs()[0].name],{session.get_inputs()[0].name:
        a.transpose(2,0,1)[None].astype(np.float32)})[0].squeeze()
    if out.ndim!=2 or not np.isfinite(out).all() or float(out.max()-out.min())<1e-5:
        raise ValueError("No reliable foreground; supply a reviewed presenter mask.")
    soft=(255*(out-out.min())/(out.max()-out.min())).astype("uint8")
    return Image.fromarray(soft).resize(rgb.size,Image.Resampling.LANCZOS)


def coverage(alpha):
    h=alpha.histogram(); n=sum(h)
    return sum(h[:16])/n,sum(h[192:])/n


def apply_matte(image, mask_path=None):
    alpha=image.getchannel("A")
    if mask_path is not None:
        with Image.open(mask_path,formats=("PNG",)) as mask:
            if mask.width*mask.height>24_000_000 or getattr(mask,"n_frames",1)!=1:
                raise ValueError("Supply a single grayscale mask of at most 24 megapixels.")
            if mask.mode not in ("1","L"):
                raise ValueError("Use a grayscale PNG mask: white subject, black background.")
            mask=ImageOps.exif_transpose(mask)
            if mask.size!=image.size:
                raise ValueError("Mask must match the original upright portrait canvas.")
            alpha=ImageChops.multiply(alpha,mask.convert("L"))
        method="host-mask"
    elif min(coverage(alpha))>=.008:
        return image,"source-alpha"
    else:
        rgb=image.convert("RGB");w,h=rgb.size
        pts=[(round(i*(w-1)/63),y) for i in range(64) for y in (0,h-1)]
        pts += [(x,round(i*(h-1)/63)) for i in range(64) for x in (0,w-1)]
        rgb_samples=[rgb.getpixel(p) for p in pts]
        bg=tuple(round(median(c[j] for c in rgb_samples)) for j in range(3))
        if sum(max(abs(a-b) for a,b in zip(c,bg))<=18 for c in rgb_samples)<.62*len(pts):
            alpha=ImageChops.multiply(alpha,model_alpha(rgb))
            method="local-u2netp"
        else:
            channels=ImageChops.difference(rgb,Image.new("RGB",rgb.size,bg)).split()
            delta=ImageChops.lighter(ImageChops.lighter(*channels[:2]),channels[2])
            # White eyes and fabric inside outlines remain opaque.
            wall=delta.point(lambda v:255 if v>25 else 0)
            padded=ImageOps.expand(wall,border=1,fill=0)
            ImageDraw.floodfill(padded,(0,0),127)
            keep=padded.crop((1,1,w+1,h+1)).point(lambda v:0 if v==127 else 255)
            alpha=ImageChops.multiply(alpha,keep.filter(ImageFilter.GaussianBlur(.55)))
            method="edge-connected"
    if min(coverage(alpha))<.008:
        raise ValueError("Unusable presenter matte: supply a reviewed transparent PNG or grayscale mask.")
    image.putalpha(alpha)
    return image,method
