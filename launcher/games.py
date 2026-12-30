"""The games J3Sports knows: where each build is and what its settings are called.

A build folder holds launcher/launch.py (what the settings mean), launcher/start.py (starts the game), settings.json and data/.
"""
import importlib.util
import json
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent

# Covers with a round white maker's badge that ours takes the place of, in the launcher only:
# middle x, middle y and radius of ours as shares of the picture's width. A thin white rim stays around it.
BADGES = {"nhl27": (976 / 3840, 960 / 3840, 183 / 3840), "ufc6": (165 / 1600, 449.5 / 1600, 87 / 1600)}
TILE_BADGES = {"nhl27": (89.7 / 512, 81.8 / 512, 40 / 512), "ufc6": (329.5 / 1600, 261 / 1600, 166 / 1600)}

DISPLAY = [
    ("resolution", "Resolution", "The size of the picture on the screen"),
    ("fullscreen", "Fullscreen", "Off: in a window"),
    ("hdr", "HDR", "Needs HDR turned on in the desktop's display settings"),
    ("hdr_white", "HDR brightness", "Higher is brighter. 200 is the start value", ("hdr", True)),
    ("stretch", "Stretch", "Fill an ultrawide or 4:3 screen instead of black bars"),
    ("sync", "Screen sync", "VSync: every frame in order, the evenest. Mailbox: newest frame, no tearing. Off: may tear"),
]
TOOLS = ("Response and tools", [
    ("anti_lag", "AMD Anti-Lag 2", "Newer input in each frame. Turn it off if frames are uneven"),
    ("overlay", "Performance overlay", "Shows the speed in the game"),
])

# (section, [(setting, name, note, what it needs)]). A setting the build does not have is left out.
NHL27 = [
    ("Display", [*DISPLAY, ("frame_rate", "Frame rate limit", "In play, menus and scenes. 120 is recommended")]),
    ("AMD upscaling", [
        ("upscaler", "Upscaler", "FSR 4: AMD's newest, for RDNA 4. FSR 2: the game's own"),
        ("frame_gen", "FSR frame generation", "Experimental. One generated picture per game frame: at 120 the game plays at 60. "
         "Looks smoother, answers a little later", ("upscaler", "FSR 4")),
        ("fsr_quality", "FSR quality", "How much is drawn before FSR. Native AA: all of it, the sharpest"),
        ("render", "Render resolution", "The size FSR quality starts from. Lower is faster"),
    ]),
    ("Game detail", [
        ("crowd", "Crowd", "Fans in the stands, with the simplest models. Off is faster"),
        ("ice_reflections", "Ice reflections", "Players mirrored in the ice. Off is faster"),
        ("full_shadows", "Full shadows", "Off: shadows reach less far, faster"),
    ]),
    TOOLS,
]
MLB26 = [
    ("Display", [*DISPLAY, ("frame_rate", "Frame rate", "60 is the console's speed. 120 changes the game's frame time"),
                 ("draw_1440", "Game draws at 1440p", "Instead of 4K: sharper on a 1440p screen and much less work for the card")]),
    ("Sharpness", [
        ("fsr4", "AMD FSR 4", "Smooths edges over several pictures. Turn it off if moving players look smeared"),
        ("sharpness", "FSR 4 sharpness", "100 draws bright rims around edges", ("fsr4", True)),
        ("smooth_edges", "Smooth edges", "Smooths jagged edges. With FSR 4 and HDR: also the pitching meter and the score"),
    ]),
    ("Light and shadow", [
        ("ray_shadows", "Ray traced player shadows", "Costs the most speed of all: turn this off first for more fps", ("sharp_players", True)),
        ("bounce_light", "Bounced light on players", "Light from the ground and clothes near the camera", ("fsr4", True)),
        ("soft_shadows", "Lighter shadows on players", "Softer and less dark. Off: the game's own hard shadow", ("sharp_players", True)),
        ("better_shading", "Better soft shading", "In folds and where things touch. Turn it off if grass or crowd look grainy"),
        ("full_shading", "Full-size skin and soft shading", "At 1440p instead of 1080p", ("draw_1440", True)),
        ("sharp_reflections", "Sharper reflections", "Helmets, glasses and bats. Turn it off if they glitter from far away"),
    ]),
    ("Players and field", [
        ("sharp_players", "Sharper players", "More jersey cloth and sharper textures at an angle"),
        ("finer_players", "Finer players from far away", "Finer models at a distance. Close-ups stay the same"),
        ("sweat", "Players sweat", "In close-ups from 50 °F, fully from 85 °F"),
        ("thick_grass", "Thicker grass", "More blades of grass. Costs the card some time"),
        ("game_tables", "Faces and hair tables", "Skin colours and hair roots also reach the game itself"),
        ("real_buffers", "Hair and sleeves data", "Turn it off if something new flickers"),
    ]),
    ("Smooth play", [
        ("smooth_play", "No freeze before a pitch", "The stadium's lighting is worked out in the background"),
        ("smooth_cuts", "Smooth camera cuts", "Turn it off if hair or beards look wrong"),
        ("no_photo_wait", "No wait for lighting pictures", "Drawing no longer stops for the stadium's lighting"),
        ("no_wait", "Less waiting for the card", "Turn it off if clothes, crowd or props flicker"),
        ("card_draws", "Card counts for itself", "Turn it off if players or clothes are torn"),
        ("fast_clothes", "Fast clothes", "Shirts and trousers with a faster program, same result"),
        ("lighter", "Lighter small players", "Simpler hair shadow and clothes for players far away"),
        ("build_ahead", "Prepare effects ahead", "Fewer short stops when something new appears"),
    ]),
    ("Start", [("quick_start", "Quick start", "Straight into a match, without videos and menus")]),
    TOOLS,
]

UFC6 = [
    ("Display", [*DISPLAY, ("frame_rate", "Frame rate", "60 is the console's speed. 120 is not tried yet")]),
    TOOLS,
]


def nhl_summary(s):
    size = "" if s["render"] == s["resolution"] else f" from {s['render']}"
    return [f"{s['upscaler']} {s['fsr_quality']}{size}", *(["Frame generation"] if s["frame_gen"] and s["upscaler"] == "FSR 4" else [])]


def mlb_summary(s):
    names = (("fsr4", "FSR 4"), ("ray_shadows", "Ray traced shadows"), ("quick_start", "Quick start"))
    return [text for name, text in names if s.get(name) and (name != "ray_shadows" or s.get("sharp_players"))]


class Game:
    def __init__(self, key, short, folder, data, emulator, pages, summary, hidden=(), reset=True):
        self.key, self.short, self.folder, self.emulator = key, short, Path(folder), Path(folder) / emulator
        self.run, self.log, self.file = self.folder / data / "run", self.folder / data / "logs/game.log", self.folder / "settings.json"
        self.pages, self.summary_of, self.hidden, self.reset = pages, summary, {*hidden, "game", "keys", "trophies", "skip_intro", "language"}, reset
        spec = importlib.util.spec_from_file_location(f"launch_{key}", self.folder / "launcher/launch.py")
        self.launch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.launch)
        self.load()

    def load(self):
        self.settings = self.launch.load_settings(self.file)
        return self.settings

    def change(self, **values):
        """Saves these settings only: whatever else was changed in the file since stays."""
        self.load().update(values)
        self.launch.save_settings(self.file, self.settings)

    def sections(self):
        """The graphics page: the described settings this build has, then those without a description yet."""
        have = {k for k in self.launch.DEFAULTS if k not in self.hidden}
        result = [(title, [(*row, None)[:4] for row in rows if row[0] in have]) for title, rows in self.pages]
        known = {row[0] for _, rows in self.pages for row in rows}
        new = [k for k in self.launch.DEFAULTS if k in have - known and (k in self.launch.CHOICES or isinstance(self.launch.DEFAULTS[k], bool))]
        result.append(("New trials", [(k, k.replace("_", " ").capitalize(), "New in this build, no description yet", None) for k in new]))
        return [(title, rows) for title, rows in result if rows]

    def summary(self):
        s = self.settings
        rate = s["frame_rate"] + ("" if s["frame_rate"] == "Unlimited" else " fps")
        return [s["resolution"], *(["HDR"] if s["hdr"] else []), rate, *self.summary_of(s)]

    def info(self):
        return self.launch.game_info(self.settings["game"])

    def art(self, *names):
        """The first of these pictures in the build's own data/art, else in the player's own game folder, or None."""
        ours = next((self.folder / "data/art" / n for n in names if (self.folder / "data/art" / n).is_file()), None)
        if ours:
            return ours
        if not self.settings["game"]:
            return None
        try:
            here = {e.name.lower(): e for e in Path(self.settings["game"]).iterdir()}
            system = here.get("sce_sys") or next(e for e in here["ps5"].iterdir() if e.name.lower() == "sce_sys")
            files = {e.name.lower(): e for e in system.iterdir()}
        except (OSError, KeyError, StopIteration):
            return None
        return next((files[n] for n in names if n in files), None)


def all_games():
    """(games, problems). games.json can name another folder for a build; without it, builds are in games/."""
    try:
        places = json.loads((HOME / "games.json").read_text())
    except (OSError, ValueError):
        places = {}
    known = [
        ("nhl27", dict(short="NHL 27", data="data/j3shnipe", emulator="j3shnipe_emu", pages=NHL27, summary=nhl_summary), HOME),
        # reset=False: that build's own "recommended" is still its careful first set, not the one that is played.
        ("mlb26", dict(short="MLB 26", data="data/kytyps5", emulator="kyty_emulator", pages=MLB26, summary=mlb_summary,
                       hidden=("skip_network",), reset=False), HOME / "games/mlb26"),
        ("ufc6", dict(short="UFC 6", data="data/j3shnipe", emulator="j3shnipe_emu", pages=UFC6, summary=lambda s: []), HOME / "games/ufc6"),
    ]
    games, problems = [], []
    for key, look, folder in known:
        # The build named in games.json, else the page that comes with J3Sports: every game is always shown.
        named = Path(places.get(key, folder))
        folder = named if (named / "launcher/launch.py").is_file() else folder
        if not (folder / "launcher/launch.py").is_file():
            continue
        try:
            games.append(Game(key, folder=folder, **look))
        except Exception as error:  # one broken build must not take the other game away
            problems.append(f"{look['short']} could not be loaded: {error}")
    return games, problems
