"""The settings of the launcher, and what they mean for the emulator."""
import functools
import json
import os
import re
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
# KYTY_FSR4 turns AMD's own upscaler file on; KYTY_FSR4_VERSION says which of its versions. FSR 2 is the game's own.
UPSCALERS = {"FSR 2": ("0", ""), "FSR 3": ("1", "3.1"), "FSR 4": ("1", "")}
FRAME_GEN_UPSCALERS = ("FSR 3", "FSR 4", "DLSS")  # frame generation came with FSR 3
# DLSS frame generation: pictures on the screen for each one of the game (KYTY_NV_FG).
DLSS_TIMES = {"2x": 2, "3x": 3, "4x": 4}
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


def has_nvidia(place="/sys/class/drm"):
    """Whether an NVIDIA card is in this PC. The emulator takes it before the graphics part of an AMD processor."""
    for file in Path(place).glob("card*/device/vendor"):
        try:
            if file.read_text().strip().lower() == "0x10de":
                return True
        except OSError:
            pass
    return False


def nvidia_model(place="/sys/class/drm"):
    """The PCI number of the newest NVIDIA card; 0 if this PC does not tell."""
    numbers = [0]
    for device in Path(place).glob("card[0-9]*/device"):
        try:
            if (device / "vendor").read_text().strip().lower() == "0x10de":
                numbers.append(int((device / "device").read_text(), 16))
        except (OSError, ValueError):
            pass
    return max(numbers)


def memory_gb():
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    except (OSError, ValueError):
        return 0


def nvidia_driver(file="/proc/driver/nvidia/version"):
    """The version of NVIDIA's own driver as (580, 95); None when it is not running."""
    try:
        found = re.search(r"Module.*?\s(\d+)\.(\d+)", Path(file).read_text())
    except OSError:
        return None
    return (int(found[1]), int(found[2])) if found else None


@functools.lru_cache(maxsize=None)
def nvidia_memory_gb():
    """The memory of the largest NVIDIA card, from the tool that comes with its driver; 0 if this PC does not tell."""
    try:
        text = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                              capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return 0
    return max((int(line) for line in text.split() if line.isdigit()), default=0) / 1024


def card_memory_gb(place="/sys/class/drm"):
    """The memory of the card the game plays on, the largest one; 0 if this PC does not tell."""
    if has_nvidia(place):  # not the graphics part of an AMD processor beside it
        return nvidia_memory_gb()
    sizes = [0]
    for file in Path(place).glob("card[0-9]*/device/mem_info_vram_total"):
        try:
            sizes.append(int(file.read_text()))
        except (OSError, ValueError):
            pass
    return max(sizes) / 2**30


def amd_chips(place="/sys/class/drm"):
    """The graphics chips of the AMD cards in this PC as (major, minor, revision). 12.0.x: Radeon RX 9000."""
    chips = set()
    for device in Path(place).glob("card[0-9]*/device"):
        try:
            if (device / "vendor").read_text().strip() != "0x1002":
                continue
            try:
                chips.add(tuple(int((device / "ip_discovery/die/0/GC/0" / part).read_text()) for part in ("major", "minor", "revision")))
            except (OSError, ValueError):  # a kernel that does not tell: the RX 9000 cards by their numbers
                if (device / "device").read_text().strip().lower() in ("0x7550", "0x7551", "0x7590"):
                    chips.add((12, 0, 1))
        except OSError:
            pass
    return chips


def has_dlss(place=Path(__file__).resolve().parent.parent / "nvidia"):
    """Whether NVIDIA's files and the helper that opens them are there; without them the game plays with FSR."""
    return (place / "libj3nvidia.so").is_file() and any(place.glob("libnvidia-ngx-dlss.so.*"))


NVIDIA = has_nvidia()
MODEL = nvidia_model()
# Settings of the NVIDIA page this card cannot use. An unknown card keeps them all.
NOT_ON_THIS_CARD = set()
if 0 < MODEL < 0x2b00:  # before RTX 50: one generated picture at most
    DLSS_TIMES = {"2x": 2}
    NOT_ON_THIS_CARD.add("dlss_times")
if 0 < MODEL < 0x2600:  # before RTX 40: neither DLSS frame generation nor Smooth Motion
    NOT_ON_THIS_CARD.add("smooth_motion")
# Cards only: the graphics part of a processor (10.3.6 in many Ryzen, for one) must not count.
FSR4_CHIPS = {(10, 3, 0), (10, 3, 2), (10, 3, 4), (10, 3, 5),  # Radeon RX 6000
              (11, 0, 0), (11, 0, 2), (11, 0, 3),  # RX 7000
              (12, 0, 0), (12, 0, 1)}  # RX 9000
CHIPS = amd_chips()
RX_9000 = any(chip[:2] == (12, 0) for chip in CHIPS)  # only these have frame generation version 4
if not CHIPS & FSR4_CHIPS:
    del UPSCALERS["FSR 4"]
if NVIDIA and has_dlss():
    UPSCALERS["DLSS"] = ("0", "")  # if the card or driver refuses it, the emulator uses the game's own FSR 2
# Tuned on an AMD card: off for the first starts on NVIDIA. An empty value takes the switch away.
# KYTY_LDS_LOCKSTEP: NVIDIA works in groups of 32, the PS5 in 64; keeps the two halves in step.
NVIDIA_ENV = {"KYTY_LDS_LOCKSTEP": "1", "KYTY_PARTIAL_WAVE_REDUCTION": "2", "KYTY_HW_FLUSH": "", "KYTY_COARSE_PS": "", "KYTY_SHOW_QUEUE": "0", "KYTY_ANTI_LAG": ""}
# cfgGlobal.json has the values for smaller PCs. With 24 GB of memory and more:
ROOMY_ENV = {"KYTY_UPLOAD_RING_MB": "2048", "KYTY_GUEST_HUGE_VIEWS": "1", "KYTY_GUEST_HUGE_PAGES": ""}
# With a card of 16 GB and more:
BIG_CARD_ENV = {"KYTY_GC_TRIGGER_MB": "8500"}

# The recommended graphics; the launcher's reset button goes back to them.
RECOMMENDED = {"resolution": "1440p", "fullscreen": True, "hdr": False, "stretch": False, "sync": "VSync", "frame_rate": "60",
               "upscaler": "FSR 4", "frame_gen": False, "render": "1440p", "fsr_quality": "Quality", "anti_lag": True,
               "overlay": False, "crowd": True, "ice_reflections": False, "full_shadows": True, "strand_hair": False,
               "full_models": False, "quick_triggers": True, "game_first": True,
               "late_start": False}
if RX_9000:
    RECOMMENDED.update(hdr=True, frame_rate="120", fsr_quality="Native AA", late_start=True)
else:
    RECOMMENDED["upscaler"] = "FSR 3"  # RX 6000 and 7000 can do FSR 4 too, but it takes them clearly more time
if NVIDIA:
    # The careful first start. anti_lag is NVIDIA Reflex here.
    RECOMMENDED.update(upscaler="FSR 2", anti_lag=False, dlss_times="2x", smooth_motion=False)
DEFAULTS = {"game": "", **RECOMMENDED, "trophies": False, "skip_intro": False, "language": "English (US)", "keys": {},
            "splinter": False, "rig_ip": "", "rig_port": "20777", "rig_strength": "Gentle", "rig_feel": "Checks only"}
CHOICES = {"resolution": RESOLUTIONS, "render": RENDER, "fsr_quality": FSR_QUALITY, "frame_rate": FRAME_RATES, "upscaler": UPSCALERS, "sync": SYNC, "dlss_times": DLSS_TIMES,
           "rig_strength": ("Gentle", "Medium", "Full"), "rig_feel": ("Checks only", "Checks and skating"),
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
    build_env["KYTY_FSR4"], build_env["KYTY_FSR4_VERSION"] = UPSCALERS[settings["upscaler"]]
    build_env["KYTY_PRESENT_STRETCH"] = "1" if settings["stretch"] else ""
    build_env["KYTY_ANTI_LAG"] = "1" if settings["anti_lag"] else ""
    generate = settings["frame_gen"] and settings["upscaler"] in FRAME_GEN_UPSCALERS
    build_env["KYTY_FSR_FG"] = "1" if generate else ""
    if settings["upscaler"] != "FSR 4" or not RX_9000:
        build_env["KYTY_FSR_FG_VERSION"] = "3.1"  # version 4 needs a Radeon RX 9000 card
    rates = {**FRAME_RATES, **FRAME_GEN_RATES} if generate else FRAME_RATES
    build_env["KYTY_PLAY_VBLANK_HZ"] = rates[settings["frame_rate"]] or ""
    if memory_gb() >= 24:
        build_env.update(ROOMY_ENV)
    if card_memory_gb() >= 15:
        build_env.update(BIG_CARD_ENV)
    if NVIDIA:
        build_env.update(NVIDIA_ENV)
        build_env["KYTY_REFLEX"] = "1" if settings["anti_lag"] else ""
        # NVIDIA's driver makes pictures by itself. Never together with frame generation of the game.
        env.pop("NVPRESENT_ENABLE_SMOOTH_MOTION", None)
        if settings["smooth_motion"] and not generate and "smooth_motion" not in NOT_ON_THIS_CARD:
            env["NVPRESENT_ENABLE_SMOOTH_MOTION"] = "1"
    for name in [n for n in {**env, **build_env} if n.startswith(("KYTY_DLSS", "KYTY_XESS"))]:
        build_env[name] = ""  # another upscaler would take the frame before FSR
    if settings["upscaler"] == "DLSS":
        build_env["KYTY_DLSS"] = "1"
        if generate:  # KYTY_FSR_FG stays on: AMD's takes over where the card has no DLSS frame generation (RTX 20 and 30)
            times = DLSS_TIMES[settings["dlss_times"]]
            speed = max(60, int(FRAME_RATES[settings["frame_rate"]] or 60) // times)
            build_env["KYTY_NV_FG"] = str(times)
            build_env["KYTY_PLAY_VBLANK_HZ"] = "" if speed == 60 else str(speed)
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
