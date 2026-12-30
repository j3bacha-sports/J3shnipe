"""The page of MLB The Show 26 until its build is here. games.json can name the folder of a finished build instead."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("launch_shared_mlb26", Path(__file__).resolve().parents[3] / "launcher/launch.py")
_shared = importlib.util.module_from_spec(_spec)  # a copy of its own: the names set below do not reach NHL 27
_spec.loader.exec_module(_shared)

RECOMMENDED = _shared.RECOMMENDED = {"resolution": "1440p", "fullscreen": True, "hdr": True, "stretch": False, "sync": "VSync",
                                     "frame_rate": "120", "anti_lag": False, "overlay": False}
DEFAULTS = _shared.DEFAULTS = {"game": "", **RECOMMENDED, "trophies": False, "skip_intro": False, "language": "English (US)", "keys": {}}
CHOICES = _shared.CHOICES = {"resolution": _shared.RESOLUTIONS, "frame_rate": {"60": "", "120": "120"}, "sync": _shared.SYNC,
                             "language": _shared.LANGUAGES}
CONTROLS, LANGUAGES = _shared.CONTROLS, _shared.LANGUAGES
load_settings, save_settings, keys_of, bind = _shared.load_settings, _shared.save_settings, _shared.keys_of, _shared.bind
game_info = _shared.game_info


def start_error(_emulator):
    return "the MLB 26 build is not finished yet"
