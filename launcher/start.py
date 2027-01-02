#!/usr/bin/env python3
"""Starts the game with the settings of the launcher. --check only shows them."""
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
import launch
import splinter

HOME = Path(__file__).resolve().parent.parent
DATA = HOME / "data/j3shnipe"


def prepare(settings, environment):
    """(arguments, environment) for the emulator."""
    clean = {k: v for k, v in environment.items() if not k.startswith("KYTY_")}
    args, env = launch.plan(settings, HOME, clean)
    env["XDG_DATA_HOME"] = str(HOME / "data")
    if link := env.pop("J3SPORTS_LINK", None):  # friends play along: tools/j3link listens there
        env["KYTY_J3LINK"] = link
        args = [arg for arg in args if arg != "--hdr"]  # the video for them has normal colours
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
        env.pop("KYTY_NHL_HAIR_CARDS", None)  # that picks the plain hair made for helmets, for strand hair that is not drawn
    env["KYTY_NHL_SET"] = ",".join([held, *detail])
    if env.get("KYTY_FSR_FG") == "1":  # not with FSR 2, which has no frame generation
        if int(env.get("KYTY_NV_FG", 2)) * int(env.get("KYTY_PLAY_VBLANK_HZ", 60)) in (120, 144):
            env["KYTY_SCREEN_CLOCK"] = "1"  # the game in step with the screen
        env["KYTY_MENU_VBLANK_HZ"] = "60"
    else:  # menus and scenes run like play
        env.update(KYTY_EVEN_PACING="1", KYTY_EVEN_SCENES="1", KYTY_FORCE_FLIP_RATE="0")
        if "KYTY_PLAY_VBLANK_HZ" in env:
            env["KYTY_MENU_VBLANK_HZ"] = env["KYTY_PLAY_VBLANK_HZ"]
        if settings["late_start"] and "KYTY_REFLEX" not in env:
            env["KYTY_START_HOLD"] = "3"  # finished pictures keep at least 3 ms of time to spare; the rest becomes shorter delay
    if launch.RX_9000:  # played on these only
        env["KYTY_SHARED_WRITE_DIRECT"] = "1"  # fewer waits at camera cuts
    if "KYTY_REFLEX" in env:  # keeps the line of pictures short itself; these number the pictures too and would shut it out
        for name in ("KYTY_PRESENT_STATS", "KYTY_QUEUE_LIMIT", "KYTY_DRAIN_QUEUE", "KYTY_SCREEN_CLOCK"):
            env.pop(name, None)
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


def motion(settings, env):
    """Splinter Edition: the program that feeds the motion rig, or None. A rig that is not set up never stops the game."""
    if not settings["splinter"]:
        return None
    try:
        address, port = splinter.check(settings["rig_ip"], settings["rig_port"])
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as free:
            free.bind(("127.0.0.1", 0))
            local = free.getsockname()[1]
        env["KYTY_TELEMETRY_PORT"] = str(local)
        record = {"SPLINTER_RECORD": str(DATA / "logs/splinter.csv")}
        if os.environ.get("J3SPORTS_RECORD_HITS") == "1":  # for one test match: the hits between players, only written down
            env["KYTY_RIG_HITS"] = env["KYTY_RIG_HITS_LOG"] = "1"
            record["SPLINTER_HITS"] = str(DATA / "logs/hits.csv")
        return subprocess.Popen([sys.executable, "-B", HOME / "launcher/splinter.py", "--play", address, str(port), settings["rig_strength"], str(local), settings["rig_feel"]],
                                env={**os.environ, **record},
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, ValueError):
        return None


def other_copies():
    """Folders where another copy of J3Sports may lie: inside this one and around it, its neighbours, and the usual places."""
    places = [HOME.parent, *(found for folder in (HOME, HOME.parent, HOME.parent.parent, Path.home(), Path.home() / "Downloads",
                                                  Path.home() / "Games") for found in folder.glob("*"))]
    # Unpacking often puts the folder into another one of the same name.
    return places + [deeper for place in places if "j3sports" in place.name.lower() or place.name == "beta" for deeper in place.glob("*")]


def bring_saves(run, places=None):
    """A new copy of J3Sports takes over the newest saves of another copy on this PC. That copy keeps its own."""
    saves = run / "_SaveData"
    if any(file.is_file() for file in saves.rglob("*")):
        return None  # this copy has its own
    best = None
    for place in other_copies() if places is None else places:
        old = place / "data/j3shnipe/run/_SaveData"
        try:
            if not old.is_dir() or old.resolve() == saves.resolve():
                continue
            newest = max((file.stat().st_mtime for file in old.rglob("*") if file.is_file()), default=None)
        except OSError:
            continue  # not readable: not one of ours
        if newest is not None and (best is None or newest > best[0]):
            best = newest, old
    if best is None:
        return None
    part = run / "_SaveData.part"
    try:
        shutil.rmtree(part, ignore_errors=True)  # from a take-over that was cut off
        shutil.copytree(best[1], part)
        if saves.is_dir():
            shutil.rmtree(saves)  # holds no file
        part.replace(saves)  # whole or not at all
    except OSError as error:
        print(f"Saves of {best[1]} not taken over: {error}", file=sys.stderr)
        return None
    print(f"Saves taken over from {best[1]}")
    return best[1]


def bring_shaders(cache, places=None):
    """A new copy of J3Sports takes over the shaders another copy on this PC has collected, so its first match does not
    stop to build them. They come from the player's own game, so no download can hold them. The emulator checks each one."""
    if any(cache.glob("*.programs")):
        return None  # this copy has its own
    inside = "data/j3shnipe/run/_PipelineCache"
    if places is None:
        places = other_copies()
    best = None  # the longest list: it only ever grows, and one that is not needed costs a moment at the start
    for place in places:
        try:
            if (place / inside).resolve() == cache.resolve():
                continue
            for store in (place / inside).glob("*.programs"):
                if store.with_suffix(".pipelines").is_file() and (best is None or (store.stat().st_size, store.stat().st_mtime) > best[0]):
                    best = (store.stat().st_size, store.stat().st_mtime), store
        except OSError:
            continue  # not readable: not one of ours
    if best is None:
        return None
    store = best[1]
    title = store.name.split(".")[0]
    try:
        cache.mkdir(parents=True, exist_ok=True)
        # The program list last: with it the copy counts as complete.
        for file in (store.with_name(f"{title}.shaders"), store.with_name(f"{title}.bin"), store.with_suffix(".pipelines"), store):
            if file.is_file():
                part = cache / (file.name + ".part")
                shutil.copy2(file, part)
                part.replace(cache / file.name)
    except OSError as error:
        print(f"Shaders of {store.parent} not taken over: {error}", file=sys.stderr)
        return None
    print(f"Shaders taken over from {store.parent}")
    return store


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
    bring_saves(DATA / "run")
    bring_shaders(DATA / "run/_PipelineCache")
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
        subprocess.Popen([sys.executable, "-B", HOME / "launcher/shots.py", "hockey", DATA / "logs/game.log", args[0], HOME / "data/screenshots"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass
    rig = motion(settings, env)
    log_path = DATA / "logs/game.log"
    if log_path.exists():  # the last 200 games stay readable
        ended = time.strftime("%m%d-%H%M%S", time.localtime(log_path.stat().st_mtime))
        log_path.rename(log_path.with_name(f"game-{ended}.log"))
        for old in sorted((DATA / "logs").glob("game-*.log"), key=lambda p: p.stat().st_mtime)[:-200]:
            old.unlink()
    try:
        with log_path.open("wb") as log:
            command = game_first(args) if settings["game_first"] else args
            return subprocess.call(command, cwd=DATA / "run", env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    finally:
        if rig:
            rig.terminate()  # lets the rig come to rest first
            rig.wait()
        if helper:
            helper.terminate()
            helper.wait()


if __name__ == "__main__":
    sys.exit(main())
