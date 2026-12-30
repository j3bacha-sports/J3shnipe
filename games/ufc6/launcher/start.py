#!/usr/bin/env python3
"""Starts UFC 6 with the settings of the launcher. --check only shows them."""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import launch

HOME = Path(__file__).resolve().parent.parent
DATA = HOME / "data/j3shnipe"


def main():
    settings = launch.load_settings(HOME / "settings.json")
    args, env = launch.plan(settings, HOME, {k: v for k, v in os.environ.items() if not k.startswith("KYTY_")})
    env["XDG_DATA_HOME"] = str(HOME / "data")
    if "--check" in sys.argv:
        print({k: v for k, v in sorted(env.items()) if k.startswith(("KYTY_", "SDL_"))}, args[1:])
        return 0
    if not launch.game_info(settings["game"]):
        print("Game folder not found. Choose it in the launcher.", file=sys.stderr)
        return 1
    for folder in ("run", "logs"):
        (DATA / folder).mkdir(parents=True, exist_ok=True)
    log_path = DATA / "logs/game.log"
    if log_path.exists():  # the last ten games stay readable
        ended = time.strftime("%m%d-%H%M%S", time.localtime(log_path.stat().st_mtime))
        log_path.rename(log_path.with_name(f"game-{ended}.log"))
        for old in sorted((DATA / "logs").glob("game-*.log"), key=lambda p: p.stat().st_mtime)[:-10]:
            old.unlink()
    with log_path.open("wb") as log:
        return subprocess.call(args, cwd=DATA / "run", env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)


if __name__ == "__main__":
    sys.exit(main())
