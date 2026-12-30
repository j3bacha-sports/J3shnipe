"""The settings of UFC 6, and what they mean for the emulator. What all games share is in J3Sports' own launcher/launch.py."""
import importlib.util
import os
from pathlib import Path

_spec = importlib.util.spec_from_file_location("launch_shared_ufc6", Path(__file__).resolve().parents[3] / "launcher/launch.py")
_shared = importlib.util.module_from_spec(_spec)  # a copy of its own: the names set below do not reach NHL 27
_spec.loader.exec_module(_shared)

TITLE, SPEED_PATCH_VERSION = "PPSA23566", "01.005.000"
FRAME_RATES = {"60": "", "120": "120"}
# The starting set. Upscaling and picture settings follow once the game runs and they are tried.
RECOMMENDED = _shared.RECOMMENDED = {"resolution": "1440p", "fullscreen": True, "hdr": False, "stretch": False, "sync": "VSync",
                                     "frame_rate": "60", "anti_lag": False, "overlay": True}
DEFAULTS = _shared.DEFAULTS = {"game": "", **RECOMMENDED, "trophies": False, "skip_intro": False, "language": "English (US)", "keys": {}}
CHOICES = _shared.CHOICES = {"resolution": _shared.RESOLUTIONS, "frame_rate": FRAME_RATES, "sync": _shared.SYNC, "language": _shared.LANGUAGES}

CONTROLS, LANGUAGES = _shared.CONTROLS, _shared.LANGUAGES
load_settings, save_settings, keys_of, bind = _shared.load_settings, _shared.save_settings, _shared.keys_of, _shared.bind
game_info = _shared.game_info


def start_error(emulator):
    if not Path(emulator).is_file():
        return "the UFC 6 build is not finished yet"
    return _shared.start_error(emulator)


def plan(settings, home, environment=None):
    """(arguments, environment) for the emulator. The page's settings win over the build's file."""
    env = dict(os.environ if environment is None else environment)
    build_env, extra = _shared.build_config(home)
    build_env["KYTY_PRESENT_STRETCH"] = "1" if settings["stretch"] else ""
    build_env["KYTY_ANTI_LAG"] = "1" if settings["anti_lag"] else ""
    build_env["KYTY_PLAY_VBLANK_HZ"] = FRAME_RATES[settings["frame_rate"]]
    for name, value in build_env.items():
        if value == "":
            env.pop(name, None)
        else:
            env[name] = value
    width, height = _shared.RESOLUTIONS[settings["resolution"]]
    args = [str(Path(home) / "j3shnipe_emu"), "--game", settings["game"], "--screen-width", str(width), "--screen-height", str(height),
            "--present-mode", _shared.SYNC[settings["sync"]], "--console-language", str(LANGUAGES[settings["language"]]), "--hide-cursor"]
    for name, flag in (("fullscreen", "--fullscreen"), ("hdr", "--hdr"), ("overlay", "--perf-overlay"), ("skip_intro", "--skip-notice-screen")):
        if settings[name]:
            args.append(flag)
    if not settings["trophies"]:
        args.append("--no-trophy-notifications")
    if settings["keys"]:
        for control, key in {**_shared.HIDDEN_KEYS, **keys_of(settings)}.items():
            args += ["--keymap", f"{control}={key}"]
    info = game_info(settings["game"])
    if info and info[1:] == (TITLE, SPEED_PATCH_VERSION):  # its places in the program fit this version only
        args += ["--game-patch", str(Path(home) / "patches/real-speed.json")]
    return args + extra, env
