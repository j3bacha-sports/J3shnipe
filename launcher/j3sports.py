#!/usr/bin/env python3
"""J3Sports: the launcher window (GTK 4) for the J3shnipe build in the folder above this one."""
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango

import launch

HOME = Path(__file__).resolve().parent.parent
DATA = HOME / "data/j3shnipe"  # saves, shader cache and log
RUN, LOG = DATA / "run", DATA / "logs/game.log"
SETTINGS = HOME / "settings.json"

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
    """The process numbers of running emulators."""
    found = []
    for entry in Path("/proc").iterdir():
        try:
            if entry.name.isdigit() and os.readlink(entry / "exe").removesuffix(" (deleted)").rsplit("/", 1)[-1].startswith("j3shnipe_emu"):
                found.append(int(entry.name))
        except OSError:
            pass
    return found


def folder_size(path):
    total = sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file()) if Path(path).is_dir() else 0
    return f"{total / 1e6:,.0f} MB"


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
    name = re.search(r"deviceName\s*=\s*(.*?)(?: \(|$)", text, re.M)
    driver = re.search(r"driverInfo\s*=\s*(.*)", text)
    lines.append(("GRAPHICS CARD", name[1] if name else "Not known", driver[1] if driver else "Vulkan driver not known"))
    vram = max((int(read(p) or 0) for p in Path("/sys/class/drm").glob("card*/device/mem_info_vram_total")), default=0)
    lines.append(("VIDEO MEMORY", f"{vram / 2**30:.0f} GB" if vram else "Not known", ""))
    cpu = re.search(r"model name\s*:\s*(.*)", read("/proc/cpuinfo"))
    memory = {k: int(v) / 2**20 for k, v in re.findall(r"(\w+):\s+(\d+) kB", read("/proc/meminfo"))}
    lines.append(("PROCESSOR", cpu[1].strip() if cpu else "Not known", f"{memory.get('MemTotal', 0):.0f} GB of memory"))
    free = memory.get("MemAvailable", 0) + memory.get("SwapFree", 0)
    lines.append(("FREE MEMORY", f"{free:.0f} GB with swap", "Enough" if free >= 28 else "A big game can need 28 GB: close other programs"))
    dll = (HOME / "fsr4/amd_fidelityfx_upscaler_vk.dll").is_file()
    lines.append(("FSR 4", "Ready" if dll else "File missing", "AMD's upscaler, on this card's Vulkan driver" if dll else
                  "Without fsr4/amd_fidelityfx_upscaler_vk.dll the game uses FSR 2"))
    dll = (HOME / "fsr4/amd_fidelityfx_framegeneration_vk.dll").is_file()
    lines.append(("FRAME GENERATION", "Ready" if dll else "File missing", "" if dll else
                  "Without fsr4/amd_fidelityfx_framegeneration_vk.dll the game shows only its own frames"))
    return lines


def label(text, *classes, **props):
    return Gtk.Label(label=text, css_classes=list(classes), xalign=props.pop("xalign", 0), **props)


def box(*children, vertical=True, spacing=0, **props):
    result = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=spacing, **props)
    for child in children:
        result.append(child)
    return result


def scrolled(child):
    return Gtk.ScrolledWindow(child=child, hscrollbar_policy=Gtk.PolicyType.NEVER, hexpand=True, vexpand=True)


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="J3Sports", default_width=1240, default_height=860)
        self.settings = launch.load_settings(SETTINGS)
        self.process, self.started, self.waiting, self.key_buttons, self.log_seen = None, 0.0, None, {}, None
        self.stack = Gtk.Stack(vexpand=True, transition_type=Gtk.StackTransitionType.CROSSFADE)
        tabs = box(vertical=False, halign=Gtk.Align.CENTER, css_classes=["tabs"])
        self.tabs = {}
        for name, page in (("Play", self.play_page()), ("Graphics", self.graphics_page()), ("Controls", self.controls_page()),
                           ("Log", self.log_page())):
            self.stack.add_named(page, name)
            tab = Gtk.ToggleButton(label=name.upper(), group=next(iter(self.tabs.values()), None))
            tab.connect("toggled", lambda b, n=name: b.get_active() and self.show(n))
            tabs.append(tab)
            self.tabs[name] = tab
        self.play = Gtk.Button(label="▶  PLAY", css_classes=["play"], halign=Gtk.Align.END, valign=Gtk.Align.CENTER)
        self.play.connect("clicked", self.on_play)
        logo = Gtk.Label(css_classes=["logo"], use_markup=True, label='J3<span foreground="#ef3347">SPORTS</span>')
        head = Gtk.CenterBox(margin_top=16, margin_start=28, margin_end=28)
        head.set_start_widget(label("LINUX  ·  AMD RADEON", "sub"))
        head.set_center_widget(logo)
        head.set_end_widget(self.play)
        self.status = label("", ellipsize=Pango.EllipsizeMode.END, hexpand=True)
        self.set_child(box(head, tabs, self.stack, box(self.status, css_classes=["status"])))
        self.tabs["Play"].set_active(True)
        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self.on_key)
        self.add_controller(keys)
        self.refresh()
        GLib.timeout_add(1000, self.tick)

    # ---- Pages ----
    def play_page(self):
        self.title_label = label("", "title", wrap=True)
        self.info = label("", "dim")
        self.path = Gtk.Entry(hexpand=True, editable=False, placeholder_text="No game chosen yet")
        browse = Gtk.Button(label="BROWSE")
        browse.connect("clicked", self.on_browse)
        self.cache, self.saves = label("", "big"), label("", "big")

        def open_button(text, path):
            button = Gtk.Button(label=text, halign=Gtk.Align.START)
            button.connect("clicked", lambda _b: (path.mkdir(parents=True, exist_ok=True), Gtk.FileLauncher(
                file=Gio.File.new_for_path(str(path))).launch(self, None, None)))
            return button
        folders = box(
            box(label("SHADER CACHE", "sub"), self.cache, label("It grows as you see new scenes", "dim"),
                open_button("OPEN", RUN / "_PipelineCache"), spacing=8, hexpand=True),
            box(label("SAVES", "sub"), self.saves, label("Kept in this folder", "dim"),
                open_button("OPEN", RUN / "_SaveData"), spacing=8, hexpand=True), vertical=False, spacing=24, margin_top=24)
        left = box(label("J3SHNIPE  ·  NHL 27", "section"), self.title_label, self.info,
                   label("GAME FOLDER", "sub", margin_top=24), box(self.path, browse, vertical=False, spacing=10),
                   label("The folder that holds eboot.bin, from your own console.", "dim"), folders,
                   spacing=10, css_classes=["card"], hexpand=True)
        self.summary = label("", "big", wrap=True)
        change = Gtk.Button(label="CHANGE GRAPHICS", halign=Gtk.Align.START)
        change.connect("clicked", lambda _b: self.tabs["Graphics"].set_active(True))
        language = Gtk.DropDown.new_from_strings(list(launch.LANGUAGES))
        language.set_selected(list(launch.LANGUAGES).index(self.settings["language"]))
        language.set_valign(Gtk.Align.CENTER)
        language.connect("notify::selected", lambda d, _p: self.set("language", list(launch.LANGUAGES)[d.get_selected()]))
        right = box(label("SETTINGS", "head"), self.summary, change,
                    self.switch("trophies", "Trophy pop-ups", "Show unlocks in the game"),
                    self.switch("skip_intro", "Skip logos", "Start-up notices, in games that support it"),
                    self.row("Language", "What the game is told", language),
                    label("A controller works too: plug it in before you press Play.", "dim", wrap=True),
                    spacing=12, css_classes=["card"], width_request=400)
        return scrolled(box(left, right, vertical=False, spacing=22, margin_top=20, margin_bottom=20, margin_start=28, margin_end=28))

    def graphics_page(self):
        left = box(
            label("GRAPHICS", "head"), label("DISPLAY", "section", margin_top=10),
            self.choice("resolution", "Resolution", "The size of the picture on the screen"),
            self.switch("fullscreen", "Fullscreen", "Off: in a window"),
            self.switch("hdr", "HDR", "Needs HDR turned on in the desktop's display settings"),
            self.switch("stretch", "Stretch", "Fill an ultrawide or 4:3 screen instead of black bars"),
            self.choice("sync", "Screen sync", "VSync: every frame in order, the evenest. Mailbox: newest frame, no tearing"),
            self.choice("frame_rate", "Frame rate limit", "In play, menus and scenes. 120 is recommended"),
            label("AMD UPSCALING", "section", margin_top=18),
            self.choice("upscaler", "Upscaler", "FSR 4: AMD's newest, for RDNA 4. FSR 2: the game's own"),
            self.switch("frame_gen", "FSR frame generation", "Experimental, needs FSR 4. One generated picture per game frame: "
                        "at 120 the game plays at 60. Looks smoother, answers a little later"),
            self.choice("fsr_quality", "FSR quality", "How much is drawn before FSR. Native AA: all of it, the sharpest. "
                        "Each step after it is lighter for the card and softer", per_row=3),
            self.choice("render", "Render resolution", "The size FSR quality starts from. Lower is faster"),
            label("GAME DETAIL", "section", margin_top=18),
            self.switch("crowd", "Crowd", "Fans in the stands, with the simplest models. Off is faster"),
            self.switch("ice_reflections", "Ice reflections", "Players mirrored in the ice. Off is faster"),
            self.switch("full_shadows", "Full shadows", "Off: shadows reach less far, faster"),
            label("AMD LATENCY AND TOOLS", "section", margin_top=18),
            self.switch("anti_lag", "AMD Anti-Lag 2", "Newer input in each frame. Experimental: turn it off if frames are uneven"),
            self.switch("overlay", "Performance overlay", "F2 in the game does the same"),
            label("Changes apply the next time you press Play.", "dim", margin_top=10), self.reset_button(), css_classes=["card"], hexpand=True)
        self.pc = box(label("THIS PC", "head"), spacing=6, css_classes=["card"], width_request=360, valign=Gtk.Align.START)
        for heading, value, note in this_pc():
            self.pc.append(label(heading, "sub", margin_top=12))
            self.pc.append(label(value, "big", wrap=True))
            if note:
                self.pc.append(label(note, "dim", wrap=True))
        return scrolled(box(left, self.pc, vertical=False, spacing=22, margin_top=20, margin_bottom=20, margin_start=28, margin_end=28))

    def reset_button(self):
        button = Gtk.Button(label="RECOMMENDED SETTINGS", halign=Gtk.Align.START)
        button.connect("clicked", self.on_reset)
        return button

    def on_reset(self, _button):
        if self.process is not None:
            return self.refresh("Close the game first.")
        self.settings.update(launch.RECOMMENDED)
        self.save()
        old = self.stack.get_child_by_name("Graphics")
        self.stack.remove(old)
        self.stack.add_named(self.graphics_page(), "Graphics")
        self.stack.set_visible_child_name("Graphics")
        self.refresh("The recommended settings are back.", bad=False)

    def controls_page(self):
        page = box(label("CONTROLS", "head"), label("Click a key, then press the new one. Escape cancels. Controllers work without setup.", "dim"),
                   spacing=8, css_classes=["card"], margin_top=20, margin_bottom=20, margin_start=28, margin_end=28)
        for heading, controls in launch.CONTROLS:
            page.append(label(heading.upper(), "section", margin_top=14))
            flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=5, min_children_per_line=5,
                               homogeneous=True, column_spacing=14, row_spacing=8)
            for control, text, _key in controls:
                button = Gtk.Button(css_classes=["key"])
                button.connect("clicked", lambda _b, c=control: self.wait_for_key(c))
                self.key_buttons[control] = button
                flow.append(box(label(text, "dim"), button, spacing=4))
            page.append(flow)
        reset = Gtk.Button(label="RESET TO DEFAULTS", halign=Gtk.Align.START, margin_top=16)
        reset.connect("clicked", lambda _b: (self.settings.update(keys={}), self.save()))
        page.append(reset)
        return scrolled(page)

    def log_page(self):
        self.log = Gtk.TextView(editable=False, monospace=True, cursor_visible=False, wrap_mode=Gtk.WrapMode.CHAR)
        return box(label("LAST RUN", "head"), label(str(LOG), "dim", selectable=True), scrolled(self.log), spacing=8,
                   css_classes=["card"], margin_top=20, margin_bottom=20, margin_start=28, margin_end=28)

    # ---- Setting rows ----
    def row(self, name, note, widget):
        return box(box(label(name, "name"), label(note, "dim", wrap=True), hexpand=True), widget, vertical=False, spacing=16,
                   css_classes=["row"])

    def switch(self, setting, name, note):
        widget = Gtk.Switch(active=self.settings[setting], valign=Gtk.Align.CENTER)
        widget.connect("notify::active", lambda w, _p: self.set(setting, w.get_active()))
        return self.row(name, note, widget)

    def choice(self, setting, name, note, per_row=9):
        buttons = Gtk.Grid(css_classes=["choice"], column_homogeneous=True, width_request=400, valign=Gtk.Align.CENTER)
        first = None
        for i, value in enumerate(launch.CHOICES[setting]):
            button = Gtk.ToggleButton(label=value, group=first, active=value == self.settings[setting])
            first = first or button
            button.connect("toggled", lambda b, v=value: b.get_active() and self.set(setting, v))
            button.set_hexpand(True)
            buttons.attach(button, i % per_row, i // per_row, 1, 1)
        return self.row(name, note, buttons)

    def set(self, name, value):
        self.settings[name] = value
        self.save()

    def save(self):
        try:
            launch.save_settings(SETTINGS, self.settings)
        except OSError as error:
            return self.refresh(f"Settings not saved: {error}")
        self.refresh()

    # ---- State ----
    def refresh(self, message=None, bad=True):
        s = self.settings
        info = launch.game_info(s["game"])
        self.path.set_text(s["game"])
        self.title_label.set_label(info[0] if info else "CHOOSE A GAME")
        self.info.set_label("  ·  ".join(x for x in info[1:] if x) if info else "")
        self.summary.set_label(f"{s['resolution']} {'fullscreen' if s['fullscreen'] else 'window'}{' · HDR' if s['hdr'] else ''}\n"
                               f"{s['upscaler']} {s['fsr_quality']}{'' if s['render'] == s['resolution'] else ' from ' + s['render']}{' + frame generation' if s['frame_gen'] and s['upscaler'] == 'FSR 4' else ''} · {s['frame_rate']}{'' if s['frame_rate'] == 'Unlimited' else ' fps'}")
        self.cache.set_label(folder_size(RUN / "_PipelineCache"))
        self.saves.set_label(folder_size(RUN / "_SaveData"))
        for control, key in launch.keys_of(s).items():
            button = self.key_buttons[control]
            button.set_label("Press a key…" if control == self.waiting else key)
            (button.add_css_class if control == self.waiting else button.remove_css_class)("wait")
        if self.process is None:
            self.play.set_sensitive(info is not None)
            if message is None:
                emulator = (HOME / "j3shnipe_emu").is_file()
                bad = info is None or not emulator
                message = ("The emulator is missing from " + str(HOME) if not emulator else
                           "Ready when you are." if info else "No eboot.bin in this folder: choose another one." if s["game"] else
                           "Choose your game folder with Browse.")
        if message is not None:
            self.status.set_label(message)
            self.status.set_css_classes(["bad" if bad else "good"])

    def show(self, name):
        self.waiting = None
        self.stack.set_visible_child_name(name)
        self.refresh() if self.process is None else None
        self.read_log()

    def read_log(self):
        if self.stack.get_visible_child_name() != "Log":
            return
        try:
            stat = LOG.stat()
            if (stat.st_mtime_ns, stat.st_size) == self.log_seen:
                return
            self.log_seen = stat.st_mtime_ns, stat.st_size
            with LOG.open("rb") as file:
                file.seek(max(0, stat.st_size - 200_000))
                text = file.read().decode("utf-8", "replace").replace("\0", "")
        except OSError:
            text = "Nothing yet: press Play."
        self.log.get_buffer().set_text(text)
        GLib.idle_add(lambda: self.log.scroll_to_iter(self.log.get_buffer().get_end_iter(), 0, False, 0, 0) and False)

    def tick(self):
        self.read_log()
        if self.process is not None:
            code = self.process.poll()
            seconds = int(time.monotonic() - self.started)
            if code is None:
                self.play.set_label(f"■  STOP   {seconds // 60}:{seconds % 60:02}")
            else:
                stopped = self.process_stopped
                self.process = None
                self.play.set_label("▶  PLAY")
                self.play.remove_css_class("stop")
                reason = f"signal {signal.Signals(-code).name}" if code < 0 else f"code {code}"
                if code == 0 or stopped:
                    self.refresh(f"Closed after {seconds // 60}:{seconds % 60:02}.", bad=False)
                else:
                    self.refresh(f"The emulator stopped with {reason}. The Log tab shows the end of the run.")
        return True

    # ---- Actions ----
    def on_browse(self, _button):
        dialog = Gtk.FileDialog(title="Choose the folder that holds eboot.bin")
        if Path(self.settings["game"]).is_dir() and self.settings["game"]:
            dialog.set_initial_folder(Gio.File.new_for_path(self.settings["game"]))

        def done(dialog, result):
            try:
                self.set("game", dialog.select_folder_finish(result).get_path() or "")
            except GLib.Error:
                pass  # cancelled
        dialog.select_folder(self, None, done)

    def on_play(self, _button):
        if self.process is not None:
            # The first press asks the emulator to close, the next one ends it.
            sign = signal.SIGKILL if self.process_stopped else signal.SIGTERM
            for number in emulators():  # start.py ends by itself after the emulator
                os.kill(number, sign)
            self.process_stopped = True
            return
        if emulators():
            return self.refresh("The emulator is already running: close it first.")
        if (error := launch.start_error(HOME / "j3shnipe_emu")) is not None:
            return self.refresh(f"Could not start: {error}")
        try:
            launch.save_settings(SETTINGS, self.settings)
            # A session of its own: the game stays open when the launcher closes.
            self.process = subprocess.Popen([sys.executable, HOME / "launcher/start.py"], cwd=HOME, stdin=subprocess.DEVNULL,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as error:
            return self.refresh(f"Could not start: {error}")
        self.has_started()

    def has_started(self):
        self.started, self.process_stopped = time.monotonic(), False
        self.play.add_css_class("stop")
        self.play.set_label("■  STOP   0:00")
        self.refresh("Running. The first start is slow while shaders compile.", bad=False)

    def wait_for_key(self, control):
        self.waiting = control
        self.refresh("Press the new key, or Escape to cancel.", bad=False)

    def on_key(self, _controller, keyval, _code, _state):
        if self.waiting is None:
            return False
        control, self.waiting = self.waiting, None
        key = sdl_key(Gdk.keyval_name(keyval) or "")
        if key == "Escape":
            self.refresh()
        elif key is None:
            self.refresh("The emulator does not know that key.")
        elif error := launch.bind(self.settings, control, key):
            self.refresh(error)
        else:
            self.save()
        return True


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="j3sports.launcher")

    def do_activate(self):
        window = self.get_active_window()
        if window is None:
            css = Gtk.CssProvider()
            css.load_from_path(str(Path(__file__).with_name("j3sports.css")))
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
            window = Window(self)
        window.present()


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
