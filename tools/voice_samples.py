import asyncio, os, subprocess
import edge_tts

TEXT = "Your savings are losing value every single year, and your bank is quietly making money off it. Here is how that actually works."
PREFER = ["en-NG-AbeoNeural", "en-NG-EzinneNeural", "en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural", "en-US-AvaMultilingualNeural", "en-US-EmmaMultilingualNeural", "en-GB-RyanNeural", "en-GB-ThomasNeural", "en-US-GuyNeural", "en-US-ChristopherNeural", "en-US-EricNeural", "en-ZA-LukeNeural"]

async def main():
    voices = await edge_tts.list_voices()
    have = {v["ShortName"] for v in voices}
    print("Nigerian and multilingual voices available:", sorted(x for x in have if x.startswith("en-NG") or "Multilingual" in x))
    picks = [v for v in PREFER if v in have][:10]
    print("sending samples for:", picks)
    os.makedirs("vs-out", exist_ok=True)
    tok, chat = os.environ["TG"], os.environ["CHAT"]
    for name in picks:
        out = "vs-out/" + name + ".mp3"
        try:
            await edge_tts.Communicate(TEXT, name).save(out)
        except Exception as e:
            print("failed", name, repr(e))
            continue
        r = subprocess.run(["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "-F", "chat_id=" + chat, "-F", "audio=@" + out, "-F", "title=" + name, "-F", "caption=" + name, "https://api.telegram.org/bot" + tok + "/sendAudio"], capture_output=True, text=True)
        print("sent", name, "http", r.stdout)

asyncio.run(main())
