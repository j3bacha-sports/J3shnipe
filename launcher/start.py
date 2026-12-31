#!/usr/bin/env python3
"""Starts the game with the settings of the launcher. --check only shows them."""
import json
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


def prepare(settings, environment):
    """(arguments, environment) for the emulator."""
    clean = {k: v for k, v in environment.items() if not k.startswith("KYTY_")}
    args, env = launch.plan(settings, HOME, clean)
    env["XDG_DATA_HOME"] = str(HOME / "data")
    # The game makes its finished picture at 1440p; the drawn size is a share of that.
    env["KYTY_NHL_RES_SCALE"] = f"{min(1.0, float(env['KYTY_NHL_RES_SCALE']) * 1.5):.4g}"
    detail = []
    if settings["crowd"]:
        detail.append("Crowd.LodScale=0.6")  # the game itself uses 3
    else:
        env["KYTY_NHL_NO_CROWD"] = "1"
    if not settings["ice_reflections"]:
        detail.append("WorldRender.LocalPlanarReflectionEnable=0")
    if not settings["full_shadows"]:
        detail.append("WorldRenderBase.ShadowmapSliceCount=2")
    detail.append("WorldRender.SubSurfaceScatteringEnable=1")  # light in the skin also in play, not only in scenes
    if settings["quick_triggers"]:
        detail.append("Input.EnableDelayedInputForAnalogueGamepadButtons=0")
    detail.append("Mesh.GlobalLodScale=1.25")  # finer models farther away (the game: 1); counts for the crowd too
    held = env["KYTY_NHL_SET"]
    if settings["strand_hair"]:
        held = held.replace("WorldRender.HairStrandsEnabled=0", "WorldRender.HairStrandsEnabled=1")
    env["KYTY_NHL_SET"] = ",".join([held, *detail])
    if settings["frame_gen"]:
        env["KYTY_SCREEN_CLOCK"] = "1"  # the game in step with the screen
        env["KYTY_MENU_VBLANK_HZ"] = "60"
    else:  # menus and scenes run like play
        env.update(KYTY_EVEN_PACING="1", KYTY_EVEN_SCENES="1", KYTY_FORCE_FLIP_RATE="0")
        if "KYTY_PLAY_VBLANK_HZ" in env:
            env["KYTY_MENU_VBLANK_HZ"] = env["KYTY_PLAY_VBLANK_HZ"]
    names = ["referee-wrinkles"]  # jersey wrinkles on the referees too
    if settings["full_models"]:
        names.append("full-player-models")
    if (launch.game_info(settings["game"]) or ("", "", ""))[1] == "PPSA34063" and (patch := game_patch(names)):
        args += ["--game-patch", str(patch)]
    return args, env


def game_patch(names):
    """The one patch file the emulator takes: the chosen ones of patches/ in one. None when there is none."""
    files = [f for name in names if (f := HOME / f"patches/{name}.json").is_file()]
    if len(files) < 2:
        return files[0] if files else None
    parts = [json.loads(f.read_text()) for f in files]
    both = {**parts[0], "mods": [mod for part in parts for mod in part["mods"]]}
    out = DATA / "run/game-patches.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(both, indent=1))
    return out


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
    log_path = DATA / "logs/game.log"
    if log_path.exists():  # the last ten games stay readable
        ended = time.strftime("%m%d-%H%M%S", time.localtime(log_path.stat().st_mtime))
        log_path.rename(log_path.with_name(f"game-{ended}.log"))
        for old in sorted((DATA / "logs").glob("game-*.log"), key=lambda p: p.stat().st_mtime)[:-10]:
            old.unlink()
    try:
        with log_path.open("wb") as log:
            command = game_first(args) if settings["game_first"] else args
            return subprocess.call(command, cwd=DATA / "run", env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    finally:
        if helper:
            helper.terminate()
            helper.wait()


if __name__ == "__main__":
    sys.exit(main())
