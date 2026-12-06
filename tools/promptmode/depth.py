#!/usr/bin/env python3
"""Make a depth map for a photo: white = near, black = far.
Uses Depth Anything V2 (small) when torch and transformers are installed, else a landscape guess."""
import sys


def guess(img):
    import numpy as np
    from PIL import ImageFilter
    g = img.convert("L").filter(ImageFilter.GaussianBlur(18))
    a = np.asarray(g, dtype="float32") / 255.0
    h, w = a.shape
    y = np.linspace(0, 1, h, dtype="float32")[:, None]
    d = 0.78 * (y ** 1.3) + 0.22 * (1.0 - a)      # nearer toward the bottom, darker = nearer
    d = (d - d.min()) / max(1e-6, d.max() - d.min())
    return d


def model_depth(img):
    import numpy as np
    from transformers import pipeline
    pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device=-1)
    out = pipe(img.convert("RGB"))["depth"]
    d = np.asarray(out.resize(img.size), dtype="float32")
    d = (d - d.min()) / max(1e-6, d.max() - d.min())
    return d


def main(src, dst):
    from PIL import Image, ImageFilter
    import numpy as np
    img = Image.open(src)
    try:
        d = model_depth(img)
        how = "depth-anything-v2-small"
    except Exception as e:
        print("depth model unavailable (" + str(e)[:120] + "), using the landscape guess")
        d = guess(img)
        how = "landscape-guess"
    out = Image.fromarray((d * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(2))
    out.save(dst)
    print("depth:", how, img.size, "->", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
