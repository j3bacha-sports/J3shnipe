#!/usr/bin/env python3
"""Starts UFC 6 with the settings of the launcher. --check only shows them."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import launch

HOME = Path(__file__).resolve().parent.parent
DATA = HOME / "data/j3shnipe"


def game_first(args):
    """The start command with first claim on the processor against other programs; ends with the game, needs no password."""
    if not shutil.which("systemd-run"):
        return args
    scope = ["systemd-run", "--user", "--scope", "--quiet", "--collect", "-p", "CPUWeight=10000", "--"]
    try:
        works = subprocess.run([*scope, "true"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        works = False
    return [*scope, *args] if works else args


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
    if log_path.exists():  # the last 200 games stay readable
        ended = time.strftime("%m%d-%H%M%S", time.localtime(log_path.stat().st_mtime))
        log_path.rename(log_path.with_name(f"game-{ended}.log"))
        for old in sorted((DATA / "logs").glob("game-*.log"), key=lambda p: p.stat().st_mtime)[:-200]:
            old.unlink()
    try:  # F5 takes a screenshot; ends by itself with this program
        subprocess.Popen([sys.executable, "-B", HOME.parent.parent / "launcher/shots.py", "ufc", DATA / "logs/game.log", args[0], HOME.parent.parent / "data/screenshots"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
    with log_path.open("wb") as log:
        return subprocess.call(game_first(args) if settings.get("game_first", True) else args, cwd=DATA / "run", env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)


if __name__ == "__main__":
    sys.exit(main())
