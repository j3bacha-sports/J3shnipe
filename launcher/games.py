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
ONLINE = "nhl27"  # the game that can be played with friends
TOOLS = ("Response and tools", [
    ("anti_lag", "AMD Anti-Lag 2", "Newer input in each frame. Turn it off if frames are uneven"),
    ("quick_triggers", "Quick triggers", "L2 and R2 answer at once. Off: the game's own short delay, if a quick tap gets lost"),
    ("late_start", "Fresher controls", "Each picture starts later, with a newer controller read. Not with frame generation. Off if movement gets uneven"),
    ("game_first", "Game first", "Other programs, like a browser, wait while the game needs the processor"),
    ("overlay", "Performance overlay", "Shows the speed in the game"),
])

# (section, [(setting, name, note, what it needs)]). A setting the build does not have is left out.
NHL27 = [
    ("Display", [*DISPLAY, ("frame_rate", "Frame rate limit", "In play, menus and scenes. 120 is recommended")]),
    ("AMD upscaling", [
        ("upscaler", "Upscaler", "FSR 4: AMD's newest, made for Radeon RX 9000. On RX 6000 and 7000 it costs a lot of speed: 46 real pictures a second instead of 58 on an RX 6750 XT. FSR 3: for every card. FSR 2: the game's own, without frame generation"),
        ("frame_gen", "FSR frame generation", "Experimental. One generated picture per game frame: at 120 the game plays at 60. "
         "Looks smoother, answers a little later. Needs FSR 3 or FSR 4", ("upscaler", ("FSR 3", "FSR 4"))),
        ("fsr_quality", "FSR quality", "How much is drawn before FSR. Native AA: all of it, the sharpest"),
        ("render", "Render resolution", "The size FSR quality starts from. Lower is faster"),
    ]),
    ("Game detail", [
        ("crowd", "Crowd", "Fans in the stands, with the simplest models. Off is faster"),
        ("ice_reflections", "Ice reflections", "Players mirrored in the ice. Off is faster"),
        ("full_shadows", "Full shadows", "Off: shadows reach less far, faster"),
        ("strand_hair", "Strand hair", "Finer hair, drawn strand by strand. Costs speed: play can drop below 120"),
        ("full_models", "Full player models", "Jerseys, gloves and skates with all their detail in play. Not tested yet, costs speed"),
    ]),
    TOOLS,
]
# In place of the parts with these names on a PC with an NVIDIA card.
NVIDIA_PARTS = {
    "AMD upscaling": ("Upscaling", [
        ("upscaler", "Upscaler", "FSR 2: the game's own, start with it. DLSS: NVIDIA's, for RTX cards, not tried on a real one yet. FSR 3: AMD's, for every card. "
         "DLSS is missing here? NVIDIA's files are not in the folder nvidia"),
        ("frame_gen", "Frame generation", "Looks smoother, answers a little later. The game itself never plays under 60. With DLSS: NVIDIA's (RTX 40 and 50), AMD's on older cards",
         ("upscaler", ("DLSS", "FSR 3"))),
        ("dlss_times", "DLSS pictures", "2x: one generated picture per game frame. 3x and 4x: RTX 50 cards. For a 240 Hz screen: frame rate Unlimited and 4x", ("frame_gen", True)),
        ("smooth_motion", "NVIDIA Smooth Motion", "The driver makes pictures by itself, with any upscaler. RTX 40 and 50. Not together with frame generation", ("frame_gen", False)),
        ("fsr_quality", "Upscaling quality", "How much is drawn before upscaling. Native AA: all of it, the sharpest; with DLSS that is DLAA"),
        ("render", "Render resolution", "The size upscaling quality starts from. Lower is faster"),
    ]),
    TOOLS[0]: (TOOLS[0], [("anti_lag", "NVIDIA Reflex", "Newer input in each frame. Not tried on a real card yet. Turn it off if frames are uneven"), *TOOLS[1][1:]]),
}
MLB26 = [
    ("Display", [*DISPLAY, ("frame_rate", "Frame rate", "60 is the console's speed. 120 changes the game's frame time"),
                 ("draw_1440", "Game draws at 1440p", "Instead of 4K: sharper on a 1440p screen and much less work for the card")]),
    ("Maximum graphics", [
        ('max_graphics', 'Maximum graphics', "Everything as fine as it goes: 4K shrunk to your screen, 4K skin and shadows, finest players, full hair and clothes. The game runs at the console's 60 fps. It takes the place of the single graphics switches"),
        ('max_size', 'Maximum graphics: picture size', '4K is the finest and the heaviest. 3200x1800 is close to it and faster. 1440p fits your screen exactly and leaves the most room for frame generation', ('max_graphics', True)),
        ('fsr4_screen', 'Faster FSR 4 in 4K', 'The game still draws in 4K, but FSR 4 and reflections work at 1440p. Saves card time. Turn it off if moving things shimmer or look softer', ('fsr4', True)),
        ('wide_shading', 'Wider soft shading in 4K', 'Soft shadows on close players reach as far in 4K as at 1440p. New and not seen in a match yet. Only with Better soft shading', ('better_shading', True)),
    ]),
    ("Frame generation", [
        ('frame_gen', 'FSR frame generation', "60 real frames shown as 120. Looks smoother, answers a little later. Needs AMD FSR 4; the game runs at the console's 60 fps and with VSync", ('fsr4', True)),
        ('smooth_scenes', 'Smooth heavy cutscenes', 'With FSR frame generation: it stays on in scenes under 40 real frames, down to about 25. Moving hair and faces may smear a little there', ('frame_gen', True)),
        ('short_queue', 'Shorter wait for the screen', 'With FSR frame generation: fewer pictures wait for the screen. Quicker still, but motion may be less even. A trial', ('frame_gen', True)),
    ]),
    ("Neural rendering", [
        ('neural', 'Neural rendering', 'A neural network goes over the finished picture: light on faces, skin and cloth. Its files do not come with J3Sports: without games/mlb26/neural this does nothing', ('hdr', True)),
        ('neural_size', 'Neural rendering: detail', 'How finely the network works. 1080 gives cleaner skin and edges but costs about 4 ms more card time per picture, so the game may fall under 60 real frames', ('hdr', True)),
        ('neural_sharp', 'Sharpen after neural rendering', 'FSR 4 sharpness is applied after the network instead of before it, so the network does not make sharpening noise stronger. The score and text are left alone', ('hdr', True)),
        ('neural_outlines', 'Cleaner moving outlines', "Neural rendering keeps the motion of a player and the background apart at the player's outline", ('hdr', True)),
        ('neural_skin', 'Smoother skin', 'Neural rendering puts less detail of its own on skin, so faces get fewer patches. Clothes and the field keep all of it', ('hdr', True)),
        ('neural_faces', 'Clean faces', 'Takes out the small spots neural rendering paints on skin, and keeps skin and eyes from getting darker than the game draws them. Costs about half a millisecond per picture', ('hdr', True)),
        ('neural_queue', 'Neural rendering beside the drawing', 'The network works while the next picture is already being drawn. The same picture, more frames. A trial: turn it off if the controls feel slower or the picture less even', ('hdr', True)),
    ]),
    ("Sharpness", [
        ("fsr4", "AMD FSR 4", "Smooths edges over several pictures. Turn it off if moving players look smeared"),
        ("sharpness", "FSR 4 sharpness", "100 draws bright rims around edges", ("fsr4", True)),
        ("smooth_edges", "Smooth edges", "Smooths jagged edges. With FSR 4 and HDR: also the pitching meter and the score"),
    ]),
    ("Light and shadow", [
        ("ray_shadows", "Ray traced player shadows", "Costs the most speed of all: turn this off first for more fps", ("sharp_players", True)),
        ('clean_shadows', 'Cleaner shadow edges on players', 'The shadow of cap and head on a player gets a clear edge instead of a wide blur. Off: the wide, soft edge. Only with Ray traced shadows', ('ray_shadows', True)),
        ('ray_memory', 'Calmer ray shadows', 'The ray traced shadows on players remember the last pictures, for less grain. Turn it off if shadows drag behind moving players. Only with Ray traced shadows', ('ray_shadows', True)),
        ("bounce_light", "Bounced light on players", "Light from the ground and clothes near the camera", ("fsr4", True)),
        ("soft_shadows", "Lighter shadows on players", "Softer and less dark. Off: the game's own hard shadow", ("sharp_players", True)),
        ('skin_ground', 'Less ground colour on skin', "Faces, necks and eyes in the shade take on much less of the green of the grass and the orange of the clay. Sunlit skin, jerseys and brightness stay the same. Off: the game's own colour"),
        ('eye_ground', 'Less grass mirrored in the eyes', "Brown eyes stay brown: the grass and clay mirrored in them are much weaker. The sky and the shine stay. Off: the game's own mirror"),
        ('blur_edge', 'Smooth edges before a soft background', "Faces and caps get a clean edge where the background behind them is out of focus, instead of a dashed line. Off: the game's own edge"),
        ("better_shading", "Better soft shading", "In folds and where things touch. Turn it off if grass or crowd look grainy"),
        ("full_shading", "Full-size skin and soft shading", "At 1440p instead of 1080p", ("draw_1440", True)),
        ("sharp_reflections", "Sharper reflections", "Helmets, glasses and bats. Turn it off if they glitter from far away"),
    ]),
    ("Players and field", [
        ("sharp_players", "Sharper players", "More jersey cloth and sharper textures at an angle"),
        ("finer_players", "Finer players from far away", "Finer models at a distance. Close-ups stay the same"),
        ("player_budget", "More players in full detail", "More players at once with their finest model and skin"),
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
        ('card_flush', 'Lighter shaders', 'The card rounds tiny numbers to zero itself instead of being told to in every shader. Made to look the same'),
        ('scene_skip', 'Smoother scene changes', 'After a scene change, shadow and depth pictures that are about to be wiped are no longer sent to the card first. The picture stays the same'),
        ('input_hold', 'Quicker controls', 'When the card has room to spare, the game reads the controller a little later, so finished pictures do not wait with old button presses in them. The picture stays the same'),
        ('input_card', 'Quicker controls in heavy scenes', 'When the card is behind, the game reads the controller just before the card is free, so pictures do not wait in line with old button presses in them. The picture stays the same'),
    ]),
    ("Start", [("quick_start", "Quick start", "Straight into a match, without videos and menus")]),
    TOOLS,
]

UFC6 = [
    ("Display", [*DISPLAY, ("frame_rate", "Frame rate", "60 is the console's speed, and FSR frame generation shows it as 120. The game itself at 120 is not tried yet")]),
    ("Picture", [("fixed_size", "Steady 1440p picture", "The game keeps one picture size. Its own changing size caused picture errors and used up graphics memory for others"),
                 ("ray_lighting", "Ray traced lighting", "The game's own lighting. Very heavy: others got about 26 fps in the menu with it"),
                 ("all_hair", "Detailed hair for everybody", "Off: only the two fighters have it, the referee and the corner get simpler hair"),
                 ("short_intro", "Short start", "Cuts the EA movie and the wait on the legal screen")]),
    TOOLS,
]


def nhl_summary(s):
    size = "" if s["render"] == s["resolution"] else f" from {s['render']}"
    return [f"{s['upscaler']} {s['fsr_quality']}{size}", *(["Frame generation"] if s["frame_gen"] and s["upscaler"] in ("FSR 3", "FSR 4", "DLSS") else [])]


def mlb_summary(s):
    names = (("fsr4", "FSR 4"), ("ray_shadows", "Ray traced shadows"), ("quick_start", "Quick start"))
    return [text for name, text in names if s.get(name) and (name != "ray_shadows" or s.get("sharp_players"))]


class Game:
    def __init__(self, key, short, folder, data, emulator, pages, summary, hidden=(), reset=True):
        self.key, self.short, self.folder, self.emulator = key, short, Path(folder), Path(folder) / emulator
        self.run, self.log, self.file = self.folder / data / "run", self.folder / data / "logs/game.log", self.folder / "settings.json"
        self.pages, self.summary_of, self.hidden, self.reset = pages, summary, {*hidden, "game", "keys", "trophies", "skip_intro", "language", "splinter", "rig_strength", "rig_feel"}, reset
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
        pages = [NVIDIA_PARTS.get(part[0], part) for part in self.pages] if "smooth_motion" in have else self.pages
        shown = have - getattr(self.launch, "NOT_ON_THIS_CARD", set())
        result = [(title, [(*row, None)[:4] for row in rows if row[0] in shown]) for title, rows in pages]
        known = {row[0] for _, rows in pages for row in rows}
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
