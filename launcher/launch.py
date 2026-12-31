"""The settings of the launcher, and what they mean for the emulator."""
import json
import os
import subprocess
from pathlib import Path

RESOLUTIONS = {"720p": (1280, 720), "1080p": (1920, 1080), "1440p": (2560, 1440), "4K": (3840, 2160)}
# KYTY_NHL_RES_SCALE is a share of the game's 4K picture; the upscaler makes the rest.
RENDER = {"720p": "0.3333", "1080p": "0.5", "1440p": "0.6667", "1800p": "0.8333", "4K": "1.0"}
# WorldRenderBase.TemporalUpsampleMode, the game's own list of FSR sizes: how much of the picture is drawn before FSR.
FSR_QUALITY = {"Native AA": 2054, "Ultra Quality": 2052, "Quality": 2051, "Balanced": 2050, "Performance": 2049,
               "Ultra Perf.": 2048}
FRAME_RATES = {"60": None, "120": "120", "144": "144", "Unlimited": "240"}
# With frame generation the game plays at half the chosen rate and every second picture is generated.
FRAME_GEN_RATES = {"120": None, "144": "72"}
UPSCALERS = {"FSR 2": "0", "FSR 4": "1"}
SYNC = {"Mailbox": "Mailbox", "VSync": "Fifo", "Off": "Immediate"}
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
RECOMMENDED = {"resolution": "1440p", "fullscreen": True, "hdr": True, "stretch": False, "sync": "VSync", "frame_rate": "120",
               "upscaler": "FSR 4", "frame_gen": False, "render": "1440p", "fsr_quality": "Native AA", "anti_lag": True,
               "overlay": False, "crowd": True, "ice_reflections": False, "full_shadows": True, "strand_hair": False,
               "full_models": False, "quick_triggers": True, "game_first": True}
DEFAULTS = {"game": "", **RECOMMENDED, "trophies": False, "skip_intro": False, "language": "English (US)", "keys": {}}
CHOICES = {"resolution": RESOLUTIONS, "render": RENDER, "fsr_quality": FSR_QUALITY, "frame_rate": FRAME_RATES, "upscaler": UPSCALERS, "sync": SYNC,
           "language": LANGUAGES}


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


def game_info(folder):
    """(title, id, version) of a game folder, or None when it holds no eboot.bin."""
    if not folder or not (Path(folder) / "eboot.bin").is_file():
        return None
    try:
        param = json.loads((Path(folder) / "sce_sys/param.json").read_text(encoding="utf-8-sig"))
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
        return "j3shnipe_emu is not allowed to run: right-click it, Properties, Permissions"
    except (OSError, subprocess.TimeoutExpired) as error:
        return str(error)
    if done.returncode != 127:
        return None
    missing = done.stderr.strip().splitlines()
    return "this Linux is missing something or too old: " + (missing[0].split(": ", 1)[-1] if missing else "unknown library")


def with_fsr_quality(game_settings, quality):
    """The build's KYTY_NHL_SET list with the FSR size chosen on the page; the other game settings stay."""
    name = "WorldRenderBase.TemporalUpsampleMode="
    others = [item for item in game_settings.split(",") if item and not item.startswith(name)]
    return ",".join([f"{name}{FSR_QUALITY[quality]}", *others])


def plan(settings, home, environment=None):
    """(arguments, environment) for the emulator. The page's settings win over the build's file."""
    env = dict(os.environ if environment is None else environment)
    build_env, extra = build_config(home)
    build_env["KYTY_NHL_RES_SCALE"] = RENDER[settings["render"]]
    build_env["KYTY_NHL_SET"] = with_fsr_quality(build_env.get("KYTY_NHL_SET", ""), settings["fsr_quality"])
    build_env["KYTY_FSR4"] = UPSCALERS[settings["upscaler"]]
    build_env["KYTY_PRESENT_STRETCH"] = "1" if settings["stretch"] else ""
    build_env["KYTY_ANTI_LAG"] = "1" if settings["anti_lag"] else ""
    generate = settings["frame_gen"] and settings["upscaler"] == "FSR 4"
    build_env["KYTY_FSR_FG"] = "1" if generate else ""
    rates = {**FRAME_RATES, **FRAME_GEN_RATES} if generate else FRAME_RATES
    build_env["KYTY_PLAY_VBLANK_HZ"] = rates[settings["frame_rate"]] or ""
    for name in [n for n in {**env, **build_env} if n.startswith(("KYTY_DLSS", "KYTY_XESS"))]:
        build_env[name] = ""  # AMD only: another upscaler would take the frame before FSR
    for name, value in build_env.items():
        if value == "":
            env.pop(name, None)
        else:
            env[name] = value
    width, height = RESOLUTIONS[settings["resolution"]]
    args = [str(Path(home) / "j3shnipe_emu"), "--game", settings["game"], "--screen-width", str(width),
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
    return args + extra, env
