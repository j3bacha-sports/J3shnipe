"""The settings of UFC 6, and what they mean for the emulator. What all games share is in J3Sports' own launcher/launch.py."""
import importlib.util
import json
import os
from pathlib import Path

_spec = importlib.util.spec_from_file_location("launch_shared_ufc6", Path(__file__).resolve().parents[3] / "launcher/launch.py")
_shared = importlib.util.module_from_spec(_spec)  # a copy of its own: the names set below do not reach NHL 27
_spec.loader.exec_module(_shared)

TITLE, SPEED_PATCH_VERSION = "PPSA23566", "01.005.000"
FRAME_RATES = {"60": "", "120": "120"}
# FSR 4, frame generation and the game's own settings (ufc-settings.txt) belong to the build.
RECOMMENDED = _shared.RECOMMENDED = {"resolution": "1440p", "fullscreen": True, "hdr": False, "stretch": False, "sync": "VSync",
                                     "frame_rate": "60", "anti_lag": False, "overlay": True,
                                     "fixed_size": True, "ray_lighting": True, "all_hair": True, "short_intro": True, "game_first": True}
# A lighter first start for a card that is not a Radeon RX 9000 with 16 GB. Saved settings always win over it.
CAREFUL = not _shared.RX_9000 or _shared.card_memory_gb() < 15
if CAREFUL:
    RECOMMENDED.update(ray_lighting=False, all_hair=False)
NOT_ON_THIS_CARD = {"anti_lag"} if _shared.NVIDIA else set()  # settings the launcher hides: AMD's
DEFAULTS = _shared.DEFAULTS = {"game": "", **RECOMMENDED, "trophies": False, "skip_intro": False, "language": "English (US)", "keys": {}}
CHOICES = _shared.CHOICES = {"resolution": _shared.RESOLUTIONS, "frame_rate": FRAME_RATES, "sync": _shared.SYNC, "language": _shared.LANGUAGES}

CONTROLS, LANGUAGES = _shared.CONTROLS, _shared.LANGUAGES
load_settings, save_settings, keys_of, bind = _shared.load_settings, _shared.save_settings, _shared.keys_of, _shared.bind
game_info = _shared.game_info


def start_error(emulator):
    if not Path(emulator).is_file():
        return "the UFC 6 build is not finished yet"
    return _shared.start_error(emulator)


def game_patch(settings, home):
    """The changes to the game that are switched on, as one file for the emulator. Real speed is always one of them."""
    wanted = {"real_speed"} | ({"fixed_1440p"} if settings["fixed_size"] else set()) | (set() if settings["ray_lighting"] else {"no_ray_lighting"})
    wanted |= (set() if settings["all_hair"] else {"fighter_hair"}) | ({"short_movie", "short_legal"} if settings["short_intro"] else set())
    patch = json.loads((Path(home) / "patches/options.json").read_text())
    wanted |= {"fast_controller"}  # read 333 times a second instead of 120
    patch["mods"] = [mod for mod in patch["mods"] if mod["id"] in wanted]
    path = Path(home) / "data/j3shnipe/run/game-patch.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(patch, indent=1))
    return path


def adapt(build_env):
    """cfgGlobal.json has the values of a PC with 32 GB, a 16 GB card and a Radeon RX 9000. Smaller PCs and other cards get careful ones."""
    if _shared.memory_gb() < 24:
        build_env.update(KYTY_UPLOAD_RING_MB="512", KYTY_GUEST_HUGE_VIEWS="0", KYTY_GUEST_HUGE_PAGES="0")
    if _shared.card_memory_gb() < 15:
        build_env.update(KYTY_GC_TRIGGER_MB="7500", KYTY_GC_SMALL_CARD="2", KYTY_GC_CRITICAL_MARGIN_MB="640")
    if not _shared.RX_9000:  # version 4 takes RX 6000 and 7000 clearly more time
        build_env["KYTY_FSR4_VERSION"] = "3.1"
        if build_env.get("KYTY_FSR_FG_VERSION"):
            build_env["KYTY_FSR_FG_VERSION"] = "3.1"
    if _shared.NVIDIA:  # tuned on an AMD card; an empty value takes the switch away
        build_env.update(KYTY_HW_FLUSH="", KYTY_ANTI_LAG="")


def plan(settings, home, environment=None):
    """(arguments, environment) for the emulator. The page's settings win over the build's file."""
    env = dict(os.environ if environment is None else environment)
    build_env, extra = _shared.build_config(home)
    build_env["KYTY_UFC_SET_FILE"] = str(Path(home) / "ufc-settings.txt")
    build_env["KYTY_PRESENT_STRETCH"] = "1" if settings["stretch"] else ""
    build_env["KYTY_ANTI_LAG"] = "1" if settings["anti_lag"] else ""
    build_env["KYTY_PLAY_VBLANK_HZ"] = FRAME_RATES[settings["frame_rate"]]
    adapt(build_env)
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
        args += ["--game-patch", str(game_patch(settings, home))]
    return args + extra, env
