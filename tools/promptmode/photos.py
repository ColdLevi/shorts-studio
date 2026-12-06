#!/usr/bin/env python3
"""Make scene photos with Cloudflare FLUX, each with a depth map.
Usage: photos.py OUTDIR id "prompt" [id "prompt" ...]   writes OUTDIR/<id>.jpg and OUTDIR/<id>_depth.png"""
import base64, json, os, subprocess, sys, time, urllib.request

STYLE = ("photograph, natural light, realistic, highly detailed, cinematic colour grade, "
         "no text, no people, no logos")
MODEL = "@cf/black-forest-labs/flux-1-schnell"


def _post(url, body, headers, timeout=150):
    req = urllib.request.Request(url, json.dumps(body).encode(), {**headers, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def make_image(prompt, seed=None):
    acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not (acct and tok):
        raise RuntimeError("Cloudflare secrets are missing")
    url = f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{MODEL}"
    last = ""
    for attempt in range(4):
        for sized in (True, False):
            body = {"prompt": prompt + ", " + STYLE, "steps": 6}
            if sized:
                body.update(width=768, height=1344)
            if seed is not None:
                body["seed"] = seed
            try:
                d = _post(url, body, {"Authorization": "Bearer " + tok})
                img = (d.get("result") or {}).get("image")
                if img:
                    return base64.b64decode(img)
                last = str(d)[:200]
            except Exception as e:
                last = str(e)[:200]
        time.sleep(3 * (attempt + 1))
    raise RuntimeError("image failed: " + last)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    items = sys.argv[2:]
    here = os.path.dirname(os.path.abspath(__file__))
    for i in range(0, len(items) - 1, 2):
        pid, prompt = items[i], items[i + 1]
        data = make_image(prompt)
        path = os.path.join(out, pid + ".jpg")
        open(path, "wb").write(data)
        subprocess.run([sys.executable, os.path.join(here, "depth.py"), path, os.path.join(out, pid + "_depth.png")], check=True)
        print("photo ready:", pid)


if __name__ == "__main__":
    main()
