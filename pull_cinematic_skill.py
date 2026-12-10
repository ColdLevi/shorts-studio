#!/usr/bin/env python3
"""Pull Moh4696/cinematic-skill into the shorts studio bot.

Usage:
    python pull_cinematic_skill.py [target_dir]

Default target is ./vendor/cinematic-skill. Run it again to update.
Copies the skill (skills/cinematic-film), requirements.txt and LICENSE.
Uses git if installed, otherwise downloads the repo as a zip.
"""
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

REPO = "Moh4696/cinematic-skill"
BRANCH = "main"


def fetch(work: Path) -> Path:
    """Download the repo into `work` and return the repo root."""
    if shutil.which("git"):
        dest = work / "repo"
        subprocess.run(
            ["git", "clone", "--depth", "1", "--branch", BRANCH,
             f"https://github.com/{REPO}.git", str(dest)],
            check=True,
        )
        return dest
    zip_path = work / "repo.zip"
    urllib.request.urlretrieve(
        f"https://github.com/{REPO}/archive/refs/heads/{BRANCH}.zip", zip_path
    )
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(work)
    return next(p for p in work.iterdir() if p.is_dir())


def main() -> None:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "vendor/cinematic-skill").resolve()

    with tempfile.TemporaryDirectory() as tmp:
        root = fetch(Path(tmp))
        skill_src = root / "skills" / "cinematic-film"
        if not skill_src.is_dir():
            sys.exit("skills/cinematic-film not found in the repo; its layout may have changed.")

        if target.exists():
            shutil.rmtree(target)
        target.mkdir(parents=True)

        shutil.copytree(skill_src, target / "cinematic-film",
                        ignore=shutil.ignore_patterns(".git", "__pycache__"))
        for name in ("requirements.txt", "LICENSE"):
            if (root / name).exists():
                shutil.copy2(root / name, target / name)

    scripts = target / "cinematic-film" / "scripts"
    print(f"Skill installed at: {target}")
    print("Next steps:")
    print(f"  pip install -r {target / 'requirements.txt'}   # skia-python, numpy, pillow")
    print("  make sure ffmpeg is on PATH")
    print(f"  python {scripts / 'check_setup.py'}   # reports anything missing")


if __name__ == "__main__":
    main()
