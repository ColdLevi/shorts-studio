#!/usr/bin/env python3
"""Scene photos for videos: a FLUX picture from Cloudflare plus a depth map for 2.5D camera moves.
Library: make(outdir, id, prompt). CLI: photos.py OUTDIR id "prompt" [id "prompt" ...]"""
import base64, json, os, subprocess, sys, time, urllib.request
from pathlib import Path

STYLE = ("photograph, natural light, realistic, highly detailed, cinematic colour grade, "
         "no text, no people, no logos")
MODEL = "@cf/black-forest-labs/flux-1-schnell"
HERE = Path(__file__).resolve().parent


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
        body = {"prompt": prompt + ", " + STYLE, "steps": 6}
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


_deps_done = False


def ensure_deps():
    """Pillow and numpy are needed; torch and transformers give a much better depth map (installed once)."""
    global _deps_done
    if _deps_done:
        return
    _deps_done = True

    def has(mod):
        try:
            __import__(mod)
            return True
        except Exception:
            return False

    def pip(*pk, extra=()):
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", *extra, *pk],
                       timeout=900, check=False, capture_output=True)

    if not (has("PIL") and has("numpy")):
        pip("pillow", "numpy")
    if (os.environ.get("PM_DEPTH_MODEL") or "").strip().lower() != "off" and not (has("torch") and has("transformers")):
        pip("torch", extra=("--index-url", "https://download.pytorch.org/whl/cpu"))
        pip("transformers")


def make(outdir, pid, prompt):
    """Write outdir/<pid>.jpg and outdir/<pid>_depth.png. Raises if either cannot be made."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    ensure_deps()
    jpg, dm = outdir / (pid + ".jpg"), outdir / (pid + "_depth.png")
    jpg.write_bytes(make_image(prompt))
    r = subprocess.run([sys.executable, str(HERE / "depth.py"), str(jpg), str(dm)],
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0 or not dm.exists():
        jpg.unlink(missing_ok=True)
        raise RuntimeError("depth map failed: " + (r.stderr or r.stdout)[-200:])
    return jpg


def main():
    out = sys.argv[1]
    items = sys.argv[2:]
    for i in range(0, len(items) - 1, 2):
        make(out, items[i], items[i + 1])
        print("photo ready:", items[i])


if __name__ == "__main__":
    main()
