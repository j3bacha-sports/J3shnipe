#!/usr/bin/env python3
"""Starts the game with the settings of the launcher. --check only shows them."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import launch

HOME = Path(__file__).resolve().parent.parent
DATA = HOME / "data/kytyps5"


def prepare(settings, environment):
    """(arguments, environment) for the emulator."""
    clean = {k: v for k, v in environment.items() if not k.startswith("KYTY_")}
    args, env = launch.plan(settings, HOME, clean)
    env["XDG_DATA_HOME"] = str(HOME / "data")
    return args, env


def keep_last_log():
    """The log of the start before stays in logs/earlier (the 200 newest)."""
    try:
        last, folder = DATA / "logs/game.log", DATA / "logs/earlier"
        if last.is_file():
            folder.mkdir(exist_ok=True)
            shutil.copy2(last, folder / time.strftime("game-%Y%m%d-%H%M%S.log", time.localtime(last.stat().st_mtime)))
            for old in sorted(folder.glob("game-*.log"))[:-200]:
                old.unlink()
    except OSError:
        pass  # a full disk must not stop the game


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
    args, env = prepare(settings, os.environ)
    if "--check" in sys.argv:
        print({k: v for k, v in sorted(env.items()) if k.startswith(("KYTY_", "SDL_"))}, args[1:])
        return 0
    if not launch.game_info(settings["game"]):
        print("Game folder not found. Choose it in the launcher.", file=sys.stderr)
        return 1
    for folder in ("run", "logs"):
        (DATA / folder).mkdir(parents=True, exist_ok=True)
    try:  # the processor stays out of its deepest sleep while the game runs
        awake = os.open("/dev/cpu_dma_latency", os.O_RDWR)
        os.write(awake, (20).to_bytes(4, "little"))
    except OSError:
        pass  # not allowed on this PC: the game runs without it
    helper = None
    try:  # keeps the graphics card's clocks up while the game runs
        helper = subprocess.Popen([HOME / "tools/keepawake", HOME / "tools/keepawake.spv"], stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
    try:  # F5 takes a screenshot; ends by itself with this program
        subprocess.Popen([sys.executable, "-B", HOME.parent.parent / "launcher/shots.py", "mlb", DATA / "logs/game.log", args[0], HOME.parent.parent / "data/screenshots"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
    # A trial that stops the game at once is left out and the game starts again by itself:
    # first without the newest trials, in the end also without the 1440p picture and 120.
    steps = [{}]
    for name, off in (("blur_edge", False), ("eye_ground", False), ("neural_faces", False), ("skin_ground", False), ("clean_shadows", False), ("neural_skin", False), ("neural_size", "720 lines"), ("neural_sharp", False), ("neural_outlines", False), ("scene_skip", False), ("input_card", False), ("smooth_scenes", False), ("card_flush", False), ("input_hold", False), ("short_queue", False), ("neural_queue", False), ("neural", "Off"), ("ray_memory", False), ("fsr4_screen", False), ("wide_shading", False), ("frame_gen", False), ("max_graphics", False), ("draw_1440", True), ("ray_shadows", False), ("bounce_light", False), ("player_budget", False), ("finer_players", False), ("soft_shadows", False), ("better_shading", False), ("sweat", False), ("sharp_reflections", False), ("full_shading", False), ("card_draws", False), ("thick_grass", False), ("sharp_players", False), ("fsr4", False), ("real_buffers", False), ("smooth_edges", False), ("game_tables", False), ("no_photo_wait", False), ("smooth_cuts", False), ("fast_clothes", False), ("no_wait", False), ("build_ahead", False), ("lighter", False), ("quick_start", False), ("skip_network", False), ("smooth_play", False), ("draw_1440", False), ("frame_rate", "60")):
        if settings[name] != off:  # each further start also leaves out what the one before left out
            steps.append({**steps[-1], name: off})
    try:
        code = 1
        for number, change in enumerate(steps):
            now = {**settings, **change}
            quick = launch.set_quick_start(now["game"], False)  # always the menus (user); True went straight into a match
            args, env = prepare(now, os.environ)
            began = time.monotonic()
            keep_last_log()
            with (DATA / "logs/game.log").open("wb") as log:
                log.write(f"LAUNCHER: start {number + 1} of at most {len(steps)}, left out: {change or 'nothing'}, quick start file: {quick}\n".encode())
                log.flush()
                code = subprocess.call(game_first(args) if now.get("game_first", True) else args, cwd=DATA / "run", env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            crashed = code in (65, -6, -11) and time.monotonic() - began < 240
            shutil.copyfile(DATA / "logs/game.log", DATA / f"logs/game-start{number + 1}.log")
            if not crashed:
                break
        return code
    finally:
        if helper:
            helper.terminate()
            helper.wait()


if __name__ == "__main__":
    sys.exit(main())
