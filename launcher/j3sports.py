#!/usr/bin/env python3
"""J3Sports: one launcher window (GTK 4) for all J3shnipe games. games.py lists them."""
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango

sys.dont_write_bytecode = True  # no caches in the build folders
import games
import launch
import online
import splinter

HOME = Path(__file__).resolve().parent.parent
TEST = HOME.name.endswith("Test")  # the folder for trying new builds

# GDK names of keys that SDL, and so --keymap, names differently.
SDL_KEYS = {"space": "Space", "BackSpace": "Backspace", "Shift_L": "Left Shift", "Shift_R": "Left Shift",
            "Control_L": "Left Ctrl", "Control_R": "Left Ctrl", "Alt_L": "Left Alt", "Alt_R": "Left Alt",
            "Page_Up": "PageUp", "Page_Down": "PageDown", "ISO_Left_Tab": "Tab", "KP_Enter": "Return",
            "minus": "-", "equal": "=", "comma": ",", "period": ".", "slash": "/", "semicolon": ";", "apostrophe": "'",
            "bracketleft": "[", "bracketright": "]", "backslash": "\\", "grave": "`"}
PLAIN_KEYS = {"Return", "Tab", "Up", "Down", "Left", "Right", "Insert", "Delete", "Home", "End", "Escape"}


def sdl_key(name):
    if name in SDL_KEYS:
        return SDL_KEYS[name]
    if name in PLAIN_KEYS or re.fullmatch(r"F\d+", name):
        return name
    if re.fullmatch(r"KP_\d", name):
        return "Keypad " + name[3]
    return name.upper() if re.fullmatch(r"[A-Za-z0-9]", name) else None


def emulators():
    """{process number: program file} of the running emulators."""
    found = {}
    for entry in Path("/proc").iterdir():
        try:
            if entry.name.isdigit():
                program = os.readlink(entry / "exe").removesuffix(" (deleted)")
                if program.rsplit("/", 1)[-1].startswith(("j3shnipe_emu", "kyty_emulator")):
                    found[int(entry.name)] = Path(program)
        except OSError:
            pass
    return found


def folder_size(path):
    total = sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file()) if Path(path).is_dir() else 0
    return f"{total / 1e6:,.1f} MB" if total < 1e7 else f"{total / 1e6:,.0f} MB"


def resizable_bar(place="/sys/class/drm"):
    """Whether the processor can reach all of the graphics card's memory; None if this PC does not tell."""
    cards = []
    for device in Path(place).glob("card[0-9]*/device"):
        try:
            regions = [[int(part, 16) for part in line.split()[:2]] for line in (device / "resource").read_text().splitlines()]
            window = max(end - start + 1 for start, end in regions if end)
            nvidia = (device / "vendor").read_text().strip() == "0x10de"  # does not tell its size here
            size = 0 if nvidia else int((device / "mem_info_vram_total").read_text())
        except (OSError, ValueError):
            continue
        cards.append((nvidia, size, window > 2**30 if nvidia else window >= size / 2))
    return max(cards)[2] if cards else None  # the card the game plays on, not the graphics part of the processor


def this_pc():
    """(heading, value, note) lines about the PC."""
    def read(path):
        try:
            return Path(path).read_text().strip()
        except OSError:
            return ""
    lines = []
    try:
        text = subprocess.run(["vulkaninfo", "--summary"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        text = ""
    cards = re.split(r"^GPU\d+:", text, flags=re.M)[1:]
    text = ([c for c in cards if "DISCRETE_GPU" in c] or cards or [text])[-1]  # the one the game takes, not the graphics part of the processor
    name = re.search(r"deviceName\s*=\s*(.*?)(?: \(|$)", text, re.M)
    driver = re.search(r"driverInfo\s*=\s*(.*)", text)
    note = driver[1] if driver else "Vulkan driver not known"
    if launch.NVIDIA and (version := launch.nvidia_driver()) is None:
        note = "NVIDIA's own driver is not running. The game needs it, 580 or newer"
    elif launch.NVIDIA and version[0] < 580:
        note = f"Driver {version[0]}.{version[1]:02} is too old: the game needs 580 or newer"
    lines.append(("GRAPHICS CARD", name[1] if name else "Not known", note))
    vram = launch.card_memory_gb()
    lines.append(("VIDEO MEMORY", f"{vram:.0f} GB" if vram else "Not known", ""))
    if (bar := resizable_bar()) is not None:
        lines.append(("RESIZABLE BAR", "On" if bar else "Off", "" if bar else
                      "The game is slower without it. In the BIOS turn on Above 4G Decoding and Re-Size BAR Support, and turn CSM off"))
    cpu = re.search(r"model name\s*:\s*(.*)", read("/proc/cpuinfo"))
    memory = {k: int(v) / 2**20 for k, v in re.findall(r"(\w+):\s+(\d+) kB", read("/proc/meminfo"))}
    lines.append(("PROCESSOR", cpu[1].strip() if cpu else "Not known", f"{memory.get('MemTotal', 0):.0f} GB of memory"))
    free = memory.get("MemAvailable", 0) + memory.get("SwapFree", 0)
    lines.append(("FREE MEMORY", f"{free:.0f} GB with swap", "Enough" if free >= 28 else "A big game can need 28 GB: close other programs"))
    return lines


def label(text, *classes, **props):
    return Gtk.Label(label=text, css_classes=list(classes), xalign=props.pop("xalign", 0), **props)


def box(*children, vertical=True, spacing=0, **props):
    result = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=spacing, **props)
    for child in children:
        result.append(child)
    return result


def button(text, action, *classes, **props):
    result = Gtk.Button(label=text, css_classes=list(classes), halign=Gtk.Align.START, valign=Gtk.Align.CENTER, **props)
    result.connect("clicked", lambda _b: action())
    return result


def with_badge(cover, place):
    """The cover with our badge at its place, if there is a white badge there (another cover stays as it is)."""
    x, y, radius = (value * cover.get_width() for value in place)
    left, top, size = round(x - radius), round(y - radius), round(2 * radius)
    if left < 0 or top < 0 or left + size > cover.get_width() or top + size > cover.get_height():
        return cover
    at = round(y) * cover.get_rowstride() + round(x - radius * .85) * cover.get_n_channels()
    if min(cover.get_pixels()[at:at + 3]) < 225:
        return cover
    ours = GdkPixbuf.Pixbuf.new_from_file(str(HOME / "assets/j3sports.png"))
    scale = size / ours.get_width()
    ours.composite(cover, left, top, size, size, left, top, scale, scale, GdkPixbuf.InterpType.HYPER, 255)
    return cover


def picture(file, width, height, badge=None):
    """A picture filling its place; an empty one when the file is missing or damaged."""
    result = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True, overflow=Gtk.Overflow.HIDDEN)
    if file is not None:
        try:
            pixels = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(file), width, height, True)
            result.set_paintable(Gdk.Texture.new_for_pixbuf(with_badge(pixels, badge) if badge else pixels))
        except GLib.Error:
            pass
    return result


def small(file, width, height, badge=None):
    """A picture of exactly this size, sharp on scaled screens too: as an overlay its own size does not count."""
    result = Gtk.Overlay(child=Gtk.Box(width_request=width, height_request=height), halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    result.add_overlay(picture(file, width * 3, height * 3, badge))
    return result


def page(*children):
    inner = box(*children, spacing=18, margin_top=26, margin_bottom=30, margin_start=36, margin_end=36, width_request=640)
    return Gtk.ScrolledWindow(child=inner, hscrollbar_policy=Gtk.PolicyType.NEVER, hexpand=True, vexpand=True, css_classes=["veil"])


def row(name, note, widget, first=False):
    return box(box(label(name, "name"), label(note, "dim", wrap=True), hexpand=True, valign=Gtk.Align.CENTER), widget, vertical=False,
               spacing=24, css_classes=["row", "first"] if first else ["row"])


class GameView(Gtk.Overlay):
    """Everything about one game: its picture and its pages."""

    def __init__(self, window, game):
        super().__init__()
        self.window, self.game = window, game
        self.waiting, self.key_buttons, self.log_seen, self.pc_asked = None, {}, None, False
        self.build()

    def build(self):
        self.dependent = []
        self.set_child(picture(self.game.art("pic0.png", "pic1.png"), 2560, 1440, games.BADGES.get(self.game.key)))
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=140)
        for name, content in (("Play", self.play_page()), ("Graphics", self.graphics_page()), ("Controls", self.controls_page()),
                              ("Game", self.game_page()), ("Log", self.log_page()), ("Online", self.online_page())):
            self.stack.add_named(content, name)
        self.add_overlay(self.stack)
        self.refresh()

    def rebuild(self, name=None):
        name = name or self.stack.get_visible_child_name()
        self.remove_overlay(self.stack)
        self.key_buttons, self.log_seen, self.pc_asked = {}, None, False
        self.build()
        self.show(name)

    # ---- Pages ----
    def play_page(self):
        self.title, self.info = label("", "title", wrap=True), label("", "dim")
        self.chips = box(vertical=False, spacing=8)
        self.play = button("", self.on_play, "play")
        words = box(self.info, self.title, self.chips, spacing=10, hexpand=True, valign=Gtk.Align.END)
        self.play.set_valign(Gtk.Align.END)
        line = box(words, self.play, vertical=False, spacing=30, valign=Gtk.Align.END, vexpand=True, margin_start=40, margin_end=40,
                   margin_bottom=22)
        parts = [line, self.splinter_card()] if "splinter" in self.game.settings else [line]
        return box(*parts, css_classes=["shade"], vexpand=True, hexpand=True)

    def online_page(self):
        """Playing with friends (online.py): NHL 27 for now."""
        if self.game.key == games.ONLINE and self.window.online:
            return online.page(self.window.online, self.window, sys.modules[__name__])
        return page(box(label("Playing with friends works with NHL 27 for now.", "dim"), css_classes=["card"]))

    def splinter_card(self):
        """Splinter Edition: motion data for a rig over UDP (splinter.py)."""
        s = self.game.settings
        on = Gtk.Switch(active=s["splinter"], valign=Gtk.Align.CENTER)
        address = Gtk.Entry(text=s["rig_ip"], placeholder_text="IP of the rig's PC", width_chars=16, valign=Gtk.Align.CENTER)
        port = Gtk.Entry(text=s["rig_port"], width_chars=6, max_length=5, valign=Gtk.Align.CENTER)

        def drop(setting):
            names = list(self.game.launch.CHOICES[setting])
            widget = Gtk.DropDown.new_from_strings(names)
            widget.set_selected(names.index(s[setting]))
            widget.set_valign(Gtk.Align.CENTER)
            widget.connect("notify::selected", lambda d, _p: self.change(**{setting: names[d.get_selected()]}))
            return widget
        address.connect("changed", lambda e: self.change(rig_ip=e.get_text().strip()))
        port.connect("changed", lambda e: self.change(rig_port=e.get_text().strip()))
        details = box(label("IP", "dim"), address, label("Port", "dim"), port, drop("rig_feel"), drop("rig_strength"), button("Test rig", self.on_test_rig),
                      vertical=False, spacing=12, visible=s["splinter"], css_classes=["rig"])

        def switched(widget, _p):
            details.set_visible(widget.get_active())
            self.change(splinter=widget.get_active())
        on.connect("notify::active", switched)
        note = "Experimental: sends motion to a rig over the network. In SimHub choose DiRT Rally 2.0. Keep the rig's stop button in reach"
        head = box(box(label("Splinter Edition", "name"), label(note, "dim", wrap=True), hexpand=True, valign=Gtk.Align.CENTER), on, vertical=False, spacing=20)
        return box(head, details, spacing=14, css_classes=["card"], margin_start=40, margin_end=40, margin_bottom=24)

    def on_test_rig(self):
        s, window = self.game.load(), self.window
        if window.rig_test and window.rig_test.poll() is None:
            window.rig_test.terminate()
            return window.say("The rig test stops.")
        if window.online and window.online.mode == "join":
            return window.say("Leave your friend's game before testing the rig.", bad=True)
        if window.running or window.process:
            return window.say("Close the game before testing the rig.", bad=True)
        try:
            address, port = splinter.check(s["rig_ip"], s["rig_port"])
            window.rig_test = subprocess.Popen([sys.executable, "-B", HOME / "launcher/splinter.py", "--test", address, str(port), s["rig_strength"]],
                                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, ValueError) as error:
            return window.say(str(error), bad=True)
        window.say("Rig test: about a minute, all six directions. Press again to stop.")

    def graphics_page(self):
        cards = []
        for title, rows in self.game.sections():
            card = box(css_classes=["card"])
            for i, (setting, name, note, needs) in enumerate(rows):
                line = self.setting(setting, name, note, i == 0)
                if needs and needs[0] in self.game.settings:
                    self.dependent.append((line, *needs))
                card.append(line)
            cards.append(box(label(title.upper(), "section"), card, spacing=8))
        end = box(label("Changes apply the next time you press Play.", "dim", hexpand=True), vertical=False)
        if self.game.reset:
            end.append(button("Recommended settings", self.on_reset))
        return page(*cards, end)

    def controls_page(self):
        cards = [label("Click a key, then press the new one. Escape cancels. Controllers work without setup.", "dim", wrap=True)]
        for heading, controls in self.game.launch.CONTROLS:
            flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, min_children_per_line=4, homogeneous=True,
                               column_spacing=14, row_spacing=10, css_classes=["card"])
            for control, text, _key in controls:
                self.key_buttons[control] = key = Gtk.Button(css_classes=["key"])
                key.connect("clicked", lambda _b, c=control: self.wait_for_key(c))
                flow.append(box(label(text, "dim"), key, spacing=5))
            cards.append(box(label(heading.upper(), "section"), flow, spacing=8))
        return page(*cards, button("Default keys", lambda: self.change(keys={})))

    def game_page(self):
        s, launch, run = self.game.settings, self.game.launch, self.game.run
        self.path = label("", "dim", ellipsize=Pango.EllipsizeMode.MIDDLE, selectable=True, hexpand=True)
        self.saves, self.cache = label("", "big"), label("", "big")
        language = Gtk.DropDown.new_from_strings(list(launch.LANGUAGES))
        language.set_selected(list(launch.LANGUAGES).index(s["language"]))
        language.set_valign(Gtk.Align.CENTER)
        language.connect("notify::selected", lambda d, _p: self.change(language=list(launch.LANGUAGES)[d.get_selected()]))
        folder = box(box(label("The folder that holds eboot.bin, from your own console", "name", wrap=True), self.path, hexpand=True, spacing=4),
                     button("Browse", self.on_browse), vertical=False, spacing=24, css_classes=["card"])
        options = box(self.setting("skip_intro", "Skip logos", "Start-up notices, where the game allows it", True),
                      self.setting("trophies", "Trophy pop-ups", "Show unlocks in the game"),
                      row("Language", "What the game is told", language), css_classes=["card"])
        files = box(row("Saves", "Only on this PC: they are not part of any upload",
                        box(self.saves, button("Open", lambda: self.open_folder(run / "_SaveData")), vertical=False, spacing=16), True),
                    row("Shader cache", "It grows as you see new scenes",
                        box(self.cache, button("Open", lambda: self.open_folder(run / "_PipelineCache")), vertical=False, spacing=16)),
                    css_classes=["card"])
        self.pc = box(label("Looking…", "dim"), css_classes=["card"])
        parts = [("GAME FOLDER", folder), ("OPTIONS", options), ("FILES", files), ("THIS PC", self.pc)]
        return page(*(box(label(title, "section"), card, spacing=8) for title, card in parts))

    def log_page(self):
        self.log = Gtk.TextView(editable=False, monospace=True, cursor_visible=False, wrap_mode=Gtk.WrapMode.CHAR)
        self.log_box = Gtk.ScrolledWindow(child=self.log, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, css_classes=["card"])
        inner = box(label("LAST RUN", "section"), label(str(self.game.log), "dim", selectable=True, ellipsize=Pango.EllipsizeMode.MIDDLE),
                    self.log_box, spacing=8, margin_top=26, margin_bottom=26, margin_start=36, margin_end=36)
        return box(inner, css_classes=["veil"], vexpand=True)

    # ---- Settings ----
    def setting(self, setting, name, note, first=False):
        value = self.game.settings[setting]
        if setting not in self.game.launch.CHOICES:
            widget = Gtk.Switch(active=value, valign=Gtk.Align.CENTER)
            widget.connect("notify::active", lambda w, _p: self.change(**{setting: w.get_active()}))
            return row(name, note, widget, first)
        choices = list(self.game.launch.CHOICES[setting])
        widget = Gtk.Grid(css_classes=["choice"], column_homogeneous=True, width_request=420, valign=Gtk.Align.CENTER, hexpand=False)
        widget.set_hexpand(False)  # the same width in every row, whatever the buttons want
        group = None
        for i, text in enumerate(choices):
            one = Gtk.ToggleButton(label=text, group=group, active=text == value, hexpand=True)
            group = group or one
            one.connect("toggled", lambda b, v=text: b.get_active() and self.change(**{setting: v}))
            per_row = 3 if len(choices) > 5 else 5
            widget.attach(one, i % per_row, i // per_row, 1, 1)
        return row(name, note, widget, first)

    def change(self, **values):
        try:
            self.game.change(**values)
        except OSError as error:
            return self.window.say(f"Settings not saved: {error}", bad=True)
        self.refresh()

    def on_reset(self):
        self.change(**self.game.launch.RECOMMENDED)
        self.rebuild()
        self.window.say("The recommended settings are back.")

    # ---- State ----
    def refresh(self):
        game, s = self.game, self.game.settings
        self.found = game.info()
        self.title.set_label((self.found[0] if self.found else game.short).replace("®", "").replace("™", ""))
        self.info.set_label("  ·  ".join(x for x in self.found[1:] if x) if self.found else "Choose the folder that holds your copy of the game")
        while child := self.chips.get_first_child():
            self.chips.remove(child)
        for text in game.summary():
            self.chips.append(label(text, "chip"))
        self.path.set_label(s["game"] or "No game chosen yet")
        for line, setting, value in self.dependent:
            line.set_sensitive(s[setting] in value if isinstance(value, tuple) else s[setting] == value)
        for control, key in game.launch.keys_of(s).items():
            self.key_buttons[control].set_label("Press a key…" if control == self.waiting else key)
        self.window.update_play()

    def show(self, name):
        self.waiting = None
        self.stack.set_visible_child_name(name)
        if name == "Controls":
            self.refresh()
        if name == "Game":
            self.saves.set_label(folder_size(self.game.run / "_SaveData"))
            self.cache.set_label(folder_size(self.game.run / "_PipelineCache"))
            if not self.pc_asked:
                self.pc_asked = True
                threading.Thread(target=lambda: GLib.idle_add(self.show_pc, this_pc()), daemon=True).start()
        self.read_log()

    def show_pc(self, lines):
        dll = (self.game.folder / "fsr4/amd_fidelityfx_upscaler_vk.dll").is_file()
        self.pc.remove(self.pc.get_first_child())
        for i, (heading, value, note) in enumerate([*lines, ("FSR 4", "Ready" if dll else "File missing", "AMD's upscaler")]):
            self.pc.append(row({"FSR 4": "FSR 4", "RESIZABLE BAR": "Resizable BAR"}.get(heading, heading.capitalize()), note, label(value, "big"), i == 0))
        return False

    def read_log(self):
        if self.stack.get_visible_child_name() != "Log":
            return
        try:
            stat = self.game.log.stat()
            if (stat.st_mtime_ns, stat.st_size) == self.log_seen:
                return
            self.log_seen = stat.st_mtime_ns, stat.st_size
            with self.game.log.open("rb") as file:
                file.seek(max(0, stat.st_size - 200_000))
                text = file.read().decode("utf-8", "replace").replace("\0", "")
        except OSError:
            text = "Nothing yet: press Play."
        self.log.get_buffer().set_text(text)
        GLib.idle_add(lambda: self.log.scroll_to_iter(self.log.get_buffer().get_end_iter(), 0, False, 0, 0) and False)

    # ---- Actions ----
    def open_folder(self, path):
        path.mkdir(parents=True, exist_ok=True)
        Gtk.FileLauncher(file=Gio.File.new_for_path(str(path))).launch(self.window, None, None)

    def on_browse(self):
        dialog = Gtk.FileDialog(title=f"{self.game.short}: choose the folder that holds eboot.bin")
        if self.game.settings["game"] and Path(self.game.settings["game"]).is_dir():
            dialog.set_initial_folder(Gio.File.new_for_path(self.game.settings["game"]))

        def done(dialog, result):
            try:
                self.change(game=dialog.select_folder_finish(result).get_path() or "")
            except GLib.Error:
                return  # cancelled
            self.rebuild()
            self.window.fill_tiles()
            if not self.found:
                self.window.say("No eboot.bin in this folder: choose another one.", bad=True)
        dialog.select_folder(self.window, None, done)

    def on_play(self):
        if not self.found and self.window.running is not self.game:
            return self.on_browse()
        self.window.play_or_stop(self.game)

    def wait_for_key(self, control):
        self.waiting = control
        self.refresh()
        self.window.say("Press the new key, or Escape to cancel.")

    def take_key(self, keyval):
        control, self.waiting = self.waiting, None
        key = sdl_key(Gdk.keyval_name(keyval) or "")
        self.game.load()
        error = None if key == "Escape" else "The emulator does not know that key." if key is None else self.game.launch.bind(self.game.settings, control, key)
        if key not in (None, "Escape") and not error:
            self.change(keys=self.game.settings["keys"])
        self.refresh()
        self.window.say(error or "", bad=bool(error))


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="J3Sports Test" if TEST else "J3Sports", default_width=1360, default_height=820)
        self.games, problems = games.all_games()
        self.online = online.Link(HOME) if online.program(HOME).is_file() else None
        self.process, self.starting, self.running, self.stopping, self.since, self.views, self.tiles = None, None, None, False, 0.0, {}, {}
        self.rig_test = None
        self.status = label("", "dim", ellipsize=Pango.EllipsizeMode.END, xalign=1)
        self.status.set_size_request(250, -1)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=220, hexpand=True, vexpand=True)
        logo = box(small(HOME / "assets/j3sports-mark.png", 80, 58), vertical=False, spacing=14)
        if TEST:
            logo.append(label("TEST", "chip", valign=Gtk.Align.CENTER))
        tabs, self.tabs = box(vertical=False, css_classes=["tabs"]), {}
        for name in ("Play", *(["Online"] if self.online else []), "Graphics", "Controls", "Game", "Log"):
            tab = Gtk.ToggleButton(label=name, group=next(iter(self.tabs.values()), None))
            tab.connect("toggled", lambda b, n=name: b.get_active() and self.view and self.view.show(n))
            tabs.append(tab)
            self.tabs[name] = tab
        top = Gtk.CenterBox(css_classes=["top"], start_widget=logo, center_widget=tabs, end_widget=self.status)
        self.view = None
        rail = box(spacing=14, css_classes=["rail"])
        for game in self.games:
            self.views[game.key] = GameView(self, game)
            self.stack.add_named(self.views[game.key], game.key)
            tile = Gtk.ToggleButton(css_classes=["tile"], group=next(iter(self.tiles.values()), None), tooltip_text=game.short)
            tile.connect("toggled", lambda b, g=game: b.get_active() and self.select(g))
            rail.append(tile)
            self.tiles[game.key] = tile
        self.fill_tiles()
        self.set_child(box(top, box(rail, self.stack, vertical=False, vexpand=True)))
        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self.on_key)
        self.add_controller(keys)
        self.tabs["Play"].set_active(True)
        last = self.last_game()
        if self.games:
            self.tiles[last if last in self.tiles else self.games[0].key].set_active(True)
        if problems or not self.games:
            self.say(" ".join(problems) or "No game build found.", bad=True)
        self.tick()
        GLib.timeout_add(1000, self.tick)

    def fill_tiles(self):
        for game in self.games:
            cover = game.art("icon0.png")  # our logo until the game folder is chosen
            art = small(cover, 104, 104, games.TILE_BADGES.get(game.key)) if cover else small(HOME / "assets/j3sports.png", 104, 104)
            self.tiles[game.key].set_child(box(art, label(game.short, xalign=0.5)))

    @staticmethod
    def last_game():
        try:
            return (HOME / "data/last-game").read_text().strip()
        except OSError:
            return ""

    def select(self, game):
        self.view = self.views[game.key]
        old = dict(game.settings)
        if game.load() != old:  # changed by another window since
            self.view.rebuild()
        self.stack.set_visible_child(self.view)
        self.view.show(next(name for name, tab in self.tabs.items() if tab.get_active()))
        self.say("")
        self.update_play()

    def say(self, text, bad=False):
        self.status.set_label(text)
        self.status.set_tooltip_text(text or None)
        self.status.set_css_classes(["dim", "bad"] if bad else ["dim"])

    # ---- Playing: one game at a time ----
    def running_game(self):
        for number, program in emulators().items():
            for game in self.games:
                if program.parent == game.folder:  # exactly: UFC 6 lies inside the folder of NHL 27
                    return game, number
            return None, number
        return None, None

    def update_play(self):
        for view in self.views.values():
            mine = view.game is self.running
            view.play.set_label(f"■  Stop   {self.clock()}" if mine else "▶  Play" if view.found else "Choose folder")
            view.play.set_sensitive(mine or self.running is None)
            (view.play.add_css_class if mine else view.play.remove_css_class)("stop")

    def clock(self):
        seconds = max(0, int(time.time() - self.since))
        return f"{seconds // 60}:{seconds % 60:02}"

    def tick(self):
        if self.view:
            self.view.read_log()
        before, (game, number) = self.running, self.running_game()
        code = self.process.poll() if self.process else None
        if self.process and code is None:
            game = self.starting  # also between two tries, when no emulator is there for a moment
        elif number and game and not before:  # started by another window, or before this one was opened
            self.since = os.stat(f"/proc/{number}").st_ctime if os.path.exists(f"/proc/{number}") else time.time()
        self.running = game
        if number and self.status.get_label() == "Starting…":
            self.say("The first start is slow while shaders are built.")
        if self.process and code is not None:
            self.process = None
            if code == 0 or self.stopping:
                self.say(f"Closed after {self.clock()}.")
            else:
                reason = f"signal {-code}" if code < 0 else f"code {code}"
                self.say(f"The game stopped with {reason}: see Log.", bad=True)
        if self.running or before:
            self.update_play()
        return True

    def play_or_stop(self, game):
        active = emulators()
        if self.running is game:
            # The first press asks the emulator to close, the next one ends it.
            for number, program in active.items():  # start.py ends by itself after the emulator
                if program.parent == game.folder:
                    os.kill(number, signal.SIGKILL if self.stopping else signal.SIGTERM)
            self.stopping = True
            return self.say("Closing…")
        if self.rig_test and self.rig_test.poll() is None:
            return self.say("The rig test is still running.", bad=True)
        if self.online and self.online.mode == "join":
            return self.say("Leave your friend's game first: page Online.", bad=True)
        if active or self.process:
            return self.say("A game is already running: close it first.", bad=True)
        if (error := game.launch.start_error(game.emulator)) is not None:
            return self.say(f"Could not start: {error}", bad=True)
        try:
            for folder in (game.run, game.log.parent, HOME / "data"):
                folder.mkdir(parents=True, exist_ok=True)
            (HOME / "data/last-game").write_text(game.key)
            # A session of its own: the game stays open when the launcher closes.
            hosting = self.online and self.online.mode == "host" and game.key == games.ONLINE
            link = {"J3SPORTS_LINK": self.online.socket} if hosting else {}
            self.process = subprocess.Popen([sys.executable, "-B", game.folder / "launcher/start.py"], cwd=game.folder, env={**os.environ, **link}, stdin=subprocess.DEVNULL,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as error:
            return self.say(f"Could not start: {error}", bad=True)
        self.starting = self.running = game
        self.since, self.stopping = time.time(), False
        self.update_play()
        self.say("Starting…")

    def on_key(self, _controller, keyval, _code, _state):
        if self.view is None or self.view.waiting is None:
            return False
        self.view.take_key(keyval)
        return True


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="j3sports.launcher.test" if TEST else "j3sports.launcher")

    def do_activate(self):
        window = self.get_active_window()
        if window is None:
            css = Gtk.CssProvider()
            css.load_from_path(str(Path(__file__).with_name("j3sports.css")))
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
            # The logo is also the icon of the window where the desktop asks the icon theme for it.
            Gtk.IconTheme.get_for_display(Gdk.Display.get_default()).add_search_path(str(HOME / "assets"))
            Gtk.Window.set_default_icon_name("j3sports")
            window = Window(self)
        window.present()


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
