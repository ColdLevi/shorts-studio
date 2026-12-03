#!/usr/bin/env python3
"""Merge a run's learn.json into the art library (index.json). Re-sanitises every svg first."""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import art      # noqa: E402
import library  # noqa: E402


def main(lib_dir, learn_path):
    lib = pathlib.Path(lib_dir)
    lib.mkdir(parents=True, exist_ok=True)
    idx = lib / "index.json"
    entries = library.load(idx)
    new = []
    for e in json.loads(pathlib.Path(learn_path).read_text()):
        if e.get("kind") == "svg":
            clean, err = art.sanitize_svg(e.get("svg", ""))
            if err:
                continue
            e["svg"] = clean
        elif e.get("kind") != "icon" or not e.get("query") or not e.get("icon"):
            continue
        e["tags"] = [t for t in e.get("tags", []) if isinstance(t, str) and t.isalnum()][:10]
        if e["tags"]:
            new.append({k: e[k] for k in ("kind", "svg", "query", "icon", "tags") if k in e})
    merged = library.merge(entries, new)
    idx.write_text(json.dumps(merged, indent=1))
    print(f"library: {len(entries)} -> {len(merged)} entries ({len(new)} from this run)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
