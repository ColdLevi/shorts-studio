from pathlib import Path

HERE = Path(__file__).parent

def brief(call, rules, prompt, out, log):
    try:
        system = ((HERE / "director.md").read_text()
            + "\n\nBUILDER'S RULES (reference only, "
            + "ignore their reply format):\n" + rules)
        text = call(system,
            [{"role": "user", "text": prompt}]).strip()
        out.mkdir(parents=True, exist_ok=True)
        (out / "brief.txt").write_text(text)
        log("director brief:\n" + text)
        return ("\n\nDirector's brief (the user's prompt "
            "above wins on any conflict):\n" + text)
    except Exception as e:
        log(f"director brief skipped: {e!r}")
        return ""
