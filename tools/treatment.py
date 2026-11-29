"""Director's treatment: three structures, a chosen one, and a reason for every shot.
Off unless STUDIO_TREATMENT=on. Never raises: returns None on any problem."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini_models as GM

FRAMINGS = "wide, full, medium, close, insert"
CAMERAS = "push, pull, pan, track, crane, zoom, hold"


def _card_rules(spec):  # step-cards-brief
    try:
        import lemo_style as LS
        return LS.director_brief(spec)
    except Exception as e:
        print("style rules skipped:", e)
        return ""


def _prompt(spec, lines):
    return (
        "You are the director of a short video. Before anything is drawn you write its treatment.\n"
        "Topic: " + str(spec.get("topic", "")) + "\nTitle: " + str(spec.get("title", "")) +
        "\nStyle: " + str(spec.get("style", ""))[:300] + "\n"
        "Narration beats (JSON): " + json.dumps(lines, ensure_ascii=False) + "\n\n" + _card_rules(spec) +
        "Rules: the first idea for a topic is usually the cliche, so give THREE genuinely different structures "
        "(for example a single journey, a before/after, a countdown, a list that turns), then choose one and say why. "
        "One subject, one goal, one turn. A hook in the first 3 seconds. An ending that echoes the opening. "
        "For every beat give a framing (" + FRAMINGS + "), a camera move (" + CAMERAS + ") and the reason for that shot. "
        "Vary framing and camera across beats; use at least four different camera moves in a long video. "
        "Choose two beats to put a real silence or near-silence before (before the turn and before the ending).\n"
        "Return JSON only: {\"structures\":[{\"name\":\"\",\"outline\":\"\"},{\"name\":\"\",\"outline\":\"\"},{\"name\":\"\",\"outline\":\"\"}],"
        "\"chosen\":\"name\",\"why\":\"\",\"logline\":\"\","
        "\"shots\":[{\"i\":1,\"framing\":\"\",\"camera\":\"\",\"why\":\"\"}],"
        "\"silences\":[{\"before_beat\":1,\"why\":\"\"}]}"
    )


def make(spec, beats):
    if os.getenv("STUDIO_TREATMENT", "off").strip().lower() not in ("on", "1", "true"):
        return None
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        print("treatment skipped: no GEMINI_API_KEY")
        return None
    lines = [{"i": i + 1, "narration": str(b.get("narration", ""))[:300]} for i, b in enumerate(beats)]
    text, err = GM.generate(key, [{"text": _prompt(spec, lines)}],
                            {"responseMimeType": "application/json", "temperature": 0.8}, timeout=90)
    if not text:
        print("treatment skipped:", err)
        return None
    try:
        t = text.strip()
        a, b = t.find("{"), t.rfind("}")
        d = json.loads(t[a:b + 1])
        assert isinstance(d.get("structures"), list) and len(d["structures"]) >= 2
        assert isinstance(d.get("shots"), list) and d["shots"]
        return d
    except Exception as e:
        print("treatment skipped: bad reply", str(e)[:100])
        return None
