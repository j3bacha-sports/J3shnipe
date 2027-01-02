"""The settings of the launcher, and what they mean for the emulator."""
import importlib.util
import json
import os
import subprocess
from pathlib import Path

_spec = importlib.util.spec_from_file_location("launch_shared_mlb26", Path(__file__).resolve().parents[3] / "launcher/launch.py")
_shared = importlib.util.module_from_spec(_spec)  # what this PC has: memory and card
_spec.loader.exec_module(_shared)

RESOLUTIONS = {"720p": (1280, 720), "1080p": (1920, 1080), "1440p": (2560, 1440), "4K": (3840, 2160)}
# The game itself runs at 60 on the console; 120 is offered for trying, not proven yet.
FRAME_RATES = {"60": None, "120": "120"}
SYNC = {"Mailbox": "Mailbox", "VSync": "Fifo", "Off": "Immediate"}
# HDR: how bright the white of a normal picture is, in nits.
SHARPNESS = {"25": 25, "50": 50, "75": 75, "100": 100}
HDR_WHITE = {"100": 100, "150": 150, "200": 200, "300": 300, "400": 400}
LANGUAGES = {"English (US)": 1, "English (UK)": 18, "French": 2, "Spanish": 3, "German": 4, "Italian": 5, "Dutch": 6,
             "Russian": 8, "Finnish": 12, "Swedish": 13, "Danish": 14, "Norwegian": 15, "Polish": 16}

# Control, label, default key: the emulator's own defaults (src/launcher/src/input_mapping.cpp).
CONTROLS = [
    ("Buttons", [("Cross", "Cross", "J"), ("Circle", "Circle", "L"), ("Square", "Square", "K"), ("Triangle", "Triangle", "I"),
                 ("L1", "L1", "Q"), ("R1", "R1", "E"), ("L2", "L2", "Z"), ("R2", "R2", "C"),
                 ("Options", "Options", "Return"), ("TouchPad", "Touch pad", "Backspace")]),
    ("Left stick", [("LeftStickUp", "Up", "W"), ("LeftStickDown", "Down", "S"), ("LeftStickLeft", "Left", "A"),
                    ("LeftStickRight", "Right", "D"), ("L3", "L3 (click)", "Left Shift")]),
    ("Right stick", [("RightStickUp", "Up", "T"), ("RightStickDown", "Down", "G"), ("RightStickLeft", "Left", "F"),
                     ("RightStickRight", "Right", "H"), ("R3", "R3 (click)", "Left Ctrl")]),
    ("D-pad", [("Up", "Up", "Up"), ("Down", "Down", "Down"), ("Left", "Left", "Left"), ("Right", "Right", "Right")]),
]
# Not on the page, but a custom keyboard map replaces every default, so they are always sent along.
HIDDEN_KEYS = {"TouchPadRight": "Tab", "TouchPadMode": "F6", "SpeakerVolume": "1", "VibrationIntensity": "2",
               "TriggerEffectIntensity": "3"}
DEFAULT_KEYS = {name: key for _, group in CONTROLS for name, _, key in group}
RESERVED_KEYS = {"Escape", "F1", "F2", "F7", "F8", "F11"}  # the emulator's own

# The recommended graphics; the launcher's reset button goes back to them.
RECOMMENDED = {'resolution': '1440p', 'fullscreen': True, 'hdr': True, 'hdr_white': '200', 'stretch': False, 'sync': 'Off', 'frame_rate': '120',
               'anti_lag': True, 'overlay': False, 'draw_1440': True, 'quick_start': False, 'skip_network': False, 'smooth_play': True, 'no_wait': True,
               'lighter': True, 'build_ahead': True, 'fast_clothes': True, 'smooth_cuts': True, 'fsr4': True, 'sharp_players': True, 'smooth_edges': True,
               'game_tables': True, 'no_photo_wait': True, 'real_buffers': True, 'sharpness': '25', 'thick_grass': False, 'card_draws': True,
               'full_shading': True, 'sharp_reflections': False, 'better_shading': True, 'sweat': True, 'soft_shadows': True, 'finer_players': True,
               'player_budget': True, 'ray_shadows': True, 'clean_shadows': True, 'skin_ground': True, 'eye_ground': True, 'blur_edge': True, 'bounce_light': False, 'max_graphics': True,
               'max_size': '1440p', 'frame_gen': True, 'ray_memory': True, 'neural': 'Large network', 'neural_size': '720 lines', 'neural_sharp': True,
               'neural_outlines': True, 'neural_skin': True, 'neural_faces': True, 'neural_queue': True, 'input_hold': True, 'input_card': True, 'scene_skip': False,
               'card_flush': True, 'smooth_scenes': False, 'short_queue': False, 'fsr4_screen': True, 'wide_shading': False, 'game_first': True}
# A lighter first start for a card that is not a Radeon RX 9000 with 16 GB. Saved settings always win over it.
CAREFUL = not _shared.RX_9000 or _shared.card_memory_gb() < 15
if CAREFUL:
    RECOMMENDED.update(max_graphics=False, frame_rate="60", sync="VSync", hdr=False, frame_gen=False, neural="Off", ray_shadows=False,
                       finer_players=False, player_budget=False)
NOT_ON_THIS_CARD = set()  # settings the launcher hides
if _shared.NVIDIA:
    RECOMMENDED.update(fsr4=False, anti_lag=False)
    NOT_ON_THIS_CARD.add("anti_lag")  # AMD's
# The game's own picture size, in its settings block (eboot 0x31bef9c: width at +0x30, height at +0x34).
DRAW_1440 = "31befcc=2560,31befd0=1440"
DEFAULTS = {"game": "", **RECOMMENDED, "trophies": False, "skip_intro": False, "language": "English (US)", "keys": {}}
# The size the game draws at with Maximum graphics; the picture is then fitted to the screen.
MAX_SIZES = {"4K": ("fullshading4k", "finershading4k"), "3200x1800": ("fullshading1800", "finershading1800", "size1800"),
             "1440p": ("fullshading", "finershading", "size1440", "skin1440")}
# Neural rendering: which of the two networks (KYTY_NEURAL).
SKIN_GROUND = "80"  # percent of the colour of grass and clay taken out of the light on skin and eyes
EYE_GROUND = "85"  # percent of the grass and clay mirrored in the eyes taken away
CLEAN_SHADOWS = "40"  # thousandths; the real sun is 5
NEURAL = {"Off": "", "Small network": "1", "Large network": "2"}
NEURAL_SIZES = {"720 lines": "720", "1080 lines": "1080"}
CHOICES = {"max_size": MAX_SIZES, "neural": NEURAL, "neural_size": NEURAL_SIZES, "resolution": RESOLUTIONS, "frame_rate": FRAME_RATES, "sync": SYNC, "hdr_white": HDR_WHITE, "sharpness": SHARPNESS, "language": LANGUAGES}


def find_game(folder, places=("/mnt", "/run/media")):
    """The game folder; when its drive is mounted at another place now, the same folder there."""
    if not folder or (Path(folder) / "eboot.bin").is_file():
        return folder
    mounts = [m for place in places for depth in ("*", "*/*") for m in sorted(Path(place).glob(depth))]
    parts = Path(folder).parts
    for start in range(1, len(parts) - 1):  # never the last name alone: that could be another game's folder
        for mount in mounts:
            try:
                if (found := mount.joinpath(*parts[start:]) / "eboot.bin").is_file():
                    return str(found.parent)
            except OSError:
                pass
    return folder


def load_settings(path):
    """The saved settings; anything missing, damaged or unknown is the default."""
    settings = {**DEFAULTS, "keys": {}}
    try:
        saved = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return settings
    if not isinstance(saved, dict):
        return settings
    for name, default in DEFAULTS.items():
        value = saved.get(name, default)
        if type(value) is type(default) and (name not in CHOICES or value in CHOICES[name]):
            settings[name] = value
    settings["keys"] = {c: k for c, k in settings["keys"].items() if c in DEFAULT_KEYS and isinstance(k, str) and k}
    settings["game"] = find_game(settings["game"])
    return settings


def save_settings(path, settings):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_suffix(".new")
    new.write_text(json.dumps(settings, indent=2))
    new.replace(path)


def keys_of(settings):
    return {**DEFAULT_KEYS, **settings["keys"]}


def bind(settings, control, key):
    """Gives a control a key. The control that had the key gets the old one: two controls cannot share a key."""
    keys = keys_of(settings)
    old = keys[control]
    if key in RESERVED_KEYS:
        return f"{key} belongs to the emulator"
    if key in HIDDEN_KEYS.values():
        return f"{key} is already an emulator shortcut"
    for other, used in keys.items():
        if used == key and other != control:
            keys[other] = old
    keys[control] = key
    settings["keys"] = {c: k for c, k in keys.items() if k != DEFAULT_KEYS[c]}
    return None


def find_no_case(folder, *names):
    """The file folder/name/name..., whatever the case of the names on disk; None when missing."""
    here = Path(folder)
    for name in names:
        try:
            here = next((e for e in here.iterdir() if e.name.lower() == name.lower()), None)
        except OSError:
            return None
        if here is None:
            return None
    return here


def param_file(folder):
    """The game's param.json: in sce_sys, or in PS5/SCE_SYS as this game's copy has it."""
    return find_no_case(folder, "sce_sys", "param.json") or find_no_case(folder, "ps5", "sce_sys", "param.json")


def game_info(folder):
    """(title, id, version) of a game folder, or None when it holds no eboot.bin."""
    if not folder or not (Path(folder) / "eboot.bin").is_file():
        return None
    try:
        param = json.loads(param_file(folder).read_text(encoding="utf-8-sig"))
        names = param.get("localizedParameters", {})
        title = names.get(names.get("defaultLanguage", "en-US"), {}).get("titleName", "")
        return title or Path(folder).name, param.get("titleId", ""), param.get("contentVersion", "")
    except (OSError, ValueError, AttributeError):
        return Path(folder).name, "", ""


def build_config(home):
    """The variables and extra arguments of the build's cfgGlobal.json."""
    emu = json.loads((Path(home) / "cfgGlobal.json").read_text())["emu"]
    return {k: str(v) for k, v in emu.get("env", {}).items()}, emu.get("extra_args", "").split()


def start_error(emulator):
    """Why the emulator cannot start on this PC (a system library missing or too old), or None."""
    try:
        done = subprocess.run([str(emulator), "--help"], capture_output=True, text=True, timeout=10)
    except PermissionError:
        return "kyty_emulator is not allowed to run: right-click it, Properties, Permissions"
    except (OSError, subprocess.TimeoutExpired) as error:
        return str(error)
    if done.returncode != 127:
        return None
    missing = done.stderr.strip().splitlines()
    return "this Linux is missing something or too old: " + (missing[0].split(": ", 1)[-1] if missing else "unknown library")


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
    build_env, extra = build_config(home)
    top = settings["max_graphics"]
    if top:  # looks before speed: 4K, and nothing left out to be faster
        settings = {**settings, "draw_1440": False, **dict.fromkeys(("fsr4", "sharp_players", "soft_shadows", "ray_shadows", "full_shading",
                    "better_shading", "sharp_reflections", "thick_grass", "sweat", "finer_players", "player_budget"), True), "lighter": False}
    # Frame generation needs a build that has it: its variables stand in cfgGlobal.json as FRAME_GEN_ENV "NAME=value,NAME=value".
    # Empty = not ready, and the switch does nothing.
    frame_gen = dict(pair.split("=", 1) for pair in build_env.pop("FRAME_GEN_ENV", "").split(",") if "=" in pair)
    if not settings["frame_gen"]:
        frame_gen = {}
    if frame_gen:  # 60 real pictures, shown as 120; its screen clock and queue limit need VSync
        settings = {**settings, "frame_rate": "60", "sync": "VSync"}
        build_env.update(dict.fromkeys(("KYTY_FSR4", "KYTY_MENU_VBLANK_HZ", "KYTY_FORCE_FLIP_RATE", "KYTY_SHOW_QUEUE"), ""))
    if not settings["draw_1440"]:  # 4K does not reach 120: the console's own 60 fps timing (no 120 patch, no 120 Hz)
        settings = {**settings, "frame_rate": "60"}
    build_env["KYTY_PRESENT_STRETCH"] = "1" if settings["stretch"] else ""
    build_env["KYTY_ANTI_LAG"] = "1" if settings["anti_lag"] else ""
    build_env["KYTY_PLAY_VBLANK_HZ"] = FRAME_RATES[settings["frame_rate"]] or ""
    build_env["KYTY_HDR_WHITE_NITS"] = settings["hdr_white"] if settings["hdr"] else ""
    build_env["KYTY_MLB_FSR4_SHARPNESS"] = str(SHARPNESS[settings["sharpness"]] / 100)
    build_env["KYTY_GAME_SET32"] = ""  # the old hold of the settings block did nothing; 1440p is a patch now
    # The trials' switches in the emulator, next to their game patches.
    for setting, names in (("no_wait", ("KYTY_PUBLISHED_BLOCKS", "KYTY_GAME_DISCARD", "KYTY_EXACT_DRAW_READS", "KYTY_READ_STUBS", "KYTY_STORE_NO_WAIT", "KYTY_DRAW_CLEAN_LOADS")),
                           ("fast_clothes", ("KYTY_MOVREL_ARRAYS",)),
                           ("fsr4", ("KYTY_MLB_FSR4", "KYTY_MIP_BIAS")),
                           ("sharp_players", ("KYTY_SOFT_SHADOWS", "KYTY_MIN_ANISO", "KYTY_JERSEY_WEAVE")),
                           ("sharp_reflections", ("KYTY_REFLECTION_BLUR",)),
                           ("better_shading", ("KYTY_MLB_AO", "KYTY_MLB_AO_WIDE")),
                           ("wide_shading", ("KYTY_MLB_AO_WIDE",)),
                           ("ray_memory", ("KYTY_MLB_RAYS_HISTORY",)),
                           ("ray_shadows", ("KYTY_MLB_RAYS", "KYTY_MLB_RAYS_SOFTNESS", "KYTY_MLB_RAYS_START", "KYTY_MLB_RAYS_HISTORY")),
                           ("bounce_light", ("KYTY_MLB_BOUNCE",)),
                           ("smooth_edges", ("KYTY_SMAA", "KYTY_SMAA_SHARPNESS", "KYTY_SMOOTH_HDR")),
                           ("card_draws", ("KYTY_INDIRECT_PATCHED",)),
                           ("game_tables", ("KYTY_READBACK_SIZES", "KYTY_BC_ALIAS")),
                           ("no_photo_wait", ("KYTY_READBACK_STILLS",)),
                           ("real_buffers", ("KYTY_ACTIVE_BUFFER_CONDITIONS",)),
                           ("build_ahead", ("KYTY_PIPELINE_AHEAD", "KYTY_PIPELINE_AHEAD_KEEP"))):
        if not settings[setting]:
            build_env.update(dict.fromkeys(names, ""))
    if not settings["soft_shadows"]:  # the game's darkness, only the jagged edge smoothed
        build_env["KYTY_SHADOW_STRENGTH"] = ""
        if build_env.get("KYTY_SOFT_SHADOWS"):
            build_env["KYTY_SOFT_SHADOWS"] = "1"
    if not build_env.get("KYTY_SOFT_SHADOWS"):  # the rays go where the soft edge is
        build_env.update(KYTY_MLB_RAYS="", KYTY_MLB_RAYS_SOFTNESS="", KYTY_MLB_RAYS_HISTORY="")
    if settings["clean_shadows"] and build_env.get("KYTY_MLB_RAYS_SOFTNESS"):  # a narrower sun: 120 blurs the edge of cap and head over half a chest
        build_env["KYTY_MLB_RAYS_SOFTNESS"] = CLEAN_SHADOWS
    if settings["skin_ground"]:
        build_env["KYTY_MLB_SKIN_GROUND"] = SKIN_GROUND
    if settings["eye_ground"]:
        build_env["KYTY_MLB_EYE_GROUND"] = EYE_GROUND
    if settings["blur_edge"]:
        build_env["KYTY_MLB_BLUR_EDGE"] = "1"
    if not settings["fsr4"]:
        build_env["KYTY_MLB_BOUNCE"] = ""
    # The files of the network are the user's own, in the folder neural/ beside the emulator. It works on the HDR picture.
    neural = NEURAL[settings["neural"]] if settings["hdr"] and (Path(home) / "neural/libkyty_neural.so").is_file() else ""
    build_env.update(KYTY_NEURAL=neural, KYTY_NEURAL_DIR=str(Path(home) / "neural") if neural else "")
    if neural:
        build_env["KYTY_NEURAL_LINES"] = NEURAL_SIZES[settings["neural_size"]]
    if not (neural and settings["neural_outlines"]):
        build_env["KYTY_NEURAL_POINT_MOTION"] = ""
    if not (neural and settings["neural_skin"]):
        build_env["KYTY_NEURAL_SKIN"] = ""
    if not (neural and settings["neural_faces"]):
        build_env["KYTY_NEURAL_FACES"] = ""
    if not settings["card_flush"]:
        build_env["KYTY_HW_FLUSH"] = ""
    if not settings["input_hold"]:
        build_env["KYTY_INPUT_HOLD"] = ""
    if not settings["input_card"]:
        build_env["KYTY_INPUT_CARD"] = ""
    if not settings["scene_skip"]:
        build_env["KYTY_SKIP_CLEARED_DEPTH_CPU"] = ""
    if not (neural and settings["neural_queue"]):
        build_env["KYTY_NEURAL_QUEUE"] = ""
    # FSR 4 at 1440 lines: only for a larger picture, and sharper there, as it comes out softer than FSR 4 at 4K.
    larger = settings["max_size"] != "1440p" if top else not settings["draw_1440"]
    if not (settings["fsr4_screen"] and settings["fsr4"] and larger):
        build_env["KYTY_MLB_FSR4_HEIGHT"] = ""
    elif build_env.get("KYTY_MLB_FSR4_HEIGHT"):
        build_env["KYTY_MLB_FSR4_SHARPNESS"] = str(min(SHARPNESS[settings["sharpness"]] + 20, 100) / 100)
    if neural and settings["neural_sharp"] and settings["fsr4"]:  # the same strength, but after the network
        build_env.update(KYTY_NEURAL_SHARPEN=build_env["KYTY_MLB_FSR4_SHARPNESS"], KYTY_MLB_FSR4_SHARPNESS="0")
    if settings["fsr4"]:  # it smooths and sharpens itself
        build_env.update(KYTY_SMAA="", KYTY_SMAA_SHARPNESS="")
    top_bias, top_clean = build_env.pop("KYTY_MIP_BIAS_MAX", ""), build_env.pop("KYTY_GC_TRIGGER_MB_MAX", "")
    if top:  # values of their own: how fine textures are at 4K, and from how much card memory on old pictures are thrown out
        build_env.update(KYTY_MIP_BIAS=top_bias or build_env.get("KYTY_MIP_BIAS", ""),
                         KYTY_GC_TRIGGER_MB=top_clean or build_env.get("KYTY_GC_TRIGGER_MB", ""))
    elif not settings["draw_1440"] and build_env.get("KYTY_MIP_BIAS"):
        # A 4K picture already takes textures 0.58 of a level finer (log2 of 1.5): with -0.42 they are as fine as at 1440p with -1.
        build_env["KYTY_MIP_BIAS"] = str(round(min(float(build_env["KYTY_MIP_BIAS"]) + 0.58, 0.0), 2))
    for name in [n for n in {**env, **build_env} if n.startswith(("KYTY_DLSS", "KYTY_XESS"))]:
        build_env[name] = ""  # AMD only
    if frame_gen and settings["smooth_scenes"]:
        frame_gen["KYTY_FSR_FG_SLOW"] = "1"
    if frame_gen and settings["short_queue"]:
        frame_gen["KYTY_QUEUE_LIMIT"] = "2,1"
    build_env.update(frame_gen)
    adapt(build_env)
    for name, value in build_env.items():
        if value == "":
            env.pop(name, None)
        else:
            env[name] = value
    width, height = RESOLUTIONS[settings["resolution"]]
    args = [str(Path(home) / "kyty_emulator"), "--game", settings["game"], "--screen-width", str(width),
            "--screen-height", str(height), "--present-mode", SYNC[settings["sync"]],
            "--console-language", str(LANGUAGES[settings["language"]]), "--hide-cursor"]
    for name, flag in (("fullscreen", "--fullscreen"), ("hdr", "--hdr"), ("overlay", "--perf-overlay"),
                       ("skip_intro", "--skip-notice-screen")):
        if settings[name]:
            args.append(flag)
    if not settings["trophies"]:
        args.append("--no-trophy-notifications")
    if settings["keys"]:
        for control, key in {**HIDDEN_KEYS, **keys_of(settings)}.items():
            args += ["--keymap", f"{control}={key}"]
    patches = [name for name, on in (("120fps", settings["frame_rate"] == "120"), ("nointro", settings["skip_intro"]),
                                             ("nonetwork", settings["skip_network"]),
                                     ("1440p", settings["draw_1440"]), ("smooth", settings["smooth_play"]),
                                     ("nowait", settings["no_wait"]), ("lighter", settings["lighter"]), ("grass", settings["thick_grass"]),
                                     ("fullshading", settings["full_shading"] and settings["draw_1440"]),
                                     ("finershading", settings["better_shading"]), ("sweat", settings["sweat"]), ("finerplayers", settings["finer_players"]), ("playerbudget", settings["player_budget"]), ("skinpool", settings["player_budget"]),
                                     ("haircuts", settings["smooth_cuts"])) if on]
    if top:  # the 4K versions in place of the 1440p ones, and the game's graphics memory made bigger to hold them
        size = MAX_SIZES[settings["max_size"]]
        instead = {"finershading": size[1], "playerbudget": "playerbudget20", "skinpool": "skinpool224"}
        patches = [instead.get(name, name) for name in patches] + [size[0], *size[2:], "fullplayers", "memory4k"]
    if patches:  # the emulator takes one patch file: the chosen ones are joined
        parts = [json.loads((Path(home) / f"patches/{name}.json").read_text()) for name in patches]
        joined = Path(home) / "data/kytyps5/run/game-patch.json"
        joined.parent.mkdir(parents=True, exist_ok=True)
        joined.write_text(json.dumps({**parts[0], "mods": [mod for part in parts for mod in part["mods"]]}, indent=1))
        args += ["--game-patch", str(joined)]
    return args + extra, env


# The game reads BOOT/CONFIG_MAIN_USER.TXT in place of its own BOOT/CONFIG_MAIN.TXT when it is there.
# One line in it is an option name; the game knows options only by a hash of the name. QUICK_START
# hashes to 0xc6f7eca5, the developers' "straight into a game" option: no intro videos, no front
# end, the game set up in FRONTEND/STATS/GAMEDATA.BIN (found in eboot 01.018.000 at 0x35eb, 0x7cd0).
QUICK_START = "AMEPCJI"
QUICK_START_MARK = "# Written by the J3bacha MLB launcher (quick start). Deleted when the switch is off."


def set_quick_start(game, on):
    """Writes or removes the launcher's own option file in the game folder. Says what it did."""
    boot = find_no_case(game, "BOOT")
    if boot is None:
        return "no BOOT folder"
    file = find_no_case(boot, "CONFIG_MAIN_USER.TXT") or Path(boot) / "CONFIG_MAIN_USER.TXT"
    ours = file.exists() and file.read_text(errors="replace").startswith(QUICK_START_MARK)
    if file.exists() and not ours:
        return "left alone: not the launcher's file"
    if on:
        file.write_text(f"{QUICK_START_MARK}\r\n{QUICK_START}\r\n")
        return "written"
    if ours:
        file.unlink()
        return "removed"
    return "not there"

