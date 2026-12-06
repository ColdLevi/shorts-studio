#!/usr/bin/env python3
"""Image test: Cloudflare FLUX and Pixabay photos for the raindrop story, sent to Telegram."""
import base64, json, os, sys, urllib.parse, urllib.request

CF_ACCOUNT = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
CF_TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
PIX = os.environ.get("PIXABAY_API_KEY", "").strip()
TG = os.environ.get("TELEGRAM_TOKEN", "").strip()
CHAT = os.environ.get("CHAT", "").strip()
STYLE = "photograph, natural light, realistic, highly detailed, cinematic colour grade, no text, no people"
SHOTS = [
    ("peak", "snow covered mountain peak at dawn with mist in the valleys"),
    ("canyon", "deep red sandstone canyon with a small river winding through it, golden hour"),
    ("river", "wide river delta with green reeds flowing into the ocean at sunset"),
]
MODELS = ["@cf/black-forest-labs/flux-1-schnell"]


def post(url, body, headers, timeout=120):
    req = urllib.request.Request(url, json.dumps(body).encode(), {**headers, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def flux(model, prompt, size=True):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/run/{model}"
    body = {"prompt": prompt + ", " + STYLE, "steps": 6}
    if size:
        body.update(width=768, height=1344)
    d = post(url, body, {"Authorization": "Bearer " + CF_TOKEN})
    img = (d.get("result") or {}).get("image")
    if not img:
        raise RuntimeError("no image in reply: " + str(d)[:200])
    return base64.b64decode(img)


def tg_photo(data, caption):
    if not (TG and CHAT):
        print("no Telegram settings; saving only")
        return
    b = "----pm"
    parts = []
    for k, v in (("chat_id", CHAT), ("caption", caption[:900])):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="x.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request(f"https://api.telegram.org/bot{TG}/sendPhoto", b"".join(parts),
                                 {"Content-Type": "multipart/form-data; boundary=" + b})
    urllib.request.urlopen(req, timeout=60).read()


def main():
    os.makedirs("imgtest", exist_ok=True)
    report = []
    for tag, prompt in SHOTS:
        for m in MODELS:
            if not (CF_ACCOUNT and CF_TOKEN):
                report.append("Cloudflare: secrets missing"); break
            try:
                try:
                    data = flux(m, prompt, True)
                except Exception as e:
                    print("with size failed:", str(e)[:150]); data = flux(m, prompt, False)
                open(f"imgtest/{tag}_ai.jpg", "wb").write(data)
                tg_photo(data, f"AI image ({m.split('/')[-1]}): {prompt}")
                report.append(f"AI {tag}: ok")
            except Exception as e:
                report.append(f"AI {tag}: FAILED {str(e)[:200]}")
    if PIX:
        for tag, q in (("peak", "mountain snow peak"), ("canyon", "canyon river"), ("river", "river delta sunset")):
            try:
                u = "https://pixabay.com/api/?" + urllib.parse.urlencode(
                    {"key": PIX, "q": q, "image_type": "photo", "orientation": "vertical", "per_page": 3, "safesearch": "true"})
                hits = json.load(urllib.request.urlopen(u, timeout=30)).get("hits", [])
                if not hits:
                    report.append(f"Pixabay {tag}: no results"); continue
                data = urllib.request.urlopen(hits[0]["largeImageURL"], timeout=60).read()
                open(f"imgtest/{tag}_photo.jpg", "wb").write(data)
                tg_photo(data, f"Real photo (Pixabay): {q}")
                report.append(f"Pixabay {tag}: ok")
            except Exception as e:
                report.append(f"Pixabay {tag}: FAILED {str(e)[:200]}")
    else:
        report.append("Pixabay: key missing")
    print("\n".join(report))
    try:
        tg_text = "\n".join(report)
        if TG and CHAT:
            urllib.request.urlopen(urllib.request.Request(
                f"https://api.telegram.org/bot{TG}/sendMessage",
                json.dumps({"chat_id": CHAT, "text": "Image test:\n" + tg_text}).encode(),
                {"Content-Type": "application/json"}), timeout=30).read()
    except Exception as e:
        print("report send failed", e)


if __name__ == "__main__":
    main()
