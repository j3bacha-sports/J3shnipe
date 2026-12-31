"""Playing with friends: the Online page, and tools/j3link, which has the connection."""
import ctypes
import json
import os
import secrets
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from gi.repository import Gdk, GLib, Gtk

import splinter

SIZES = {"1080p": "1920x1080", "1440p": "2560x1440"}
SPEEDS = {"15": 12, "30": 25, "50": 40, "100": 80}  # Mbit/s of upload for each friend: the video, without its repair data
FRIENDS = {"1": 1, "2": 2, "3": 3}
DEFAULTS = {"who": "", "name": "Player", "size": "1080p", "speed": "50", "friends": "1", "fair": True}
NO_ADDRESS = "Your address on the Internet could not be found: this code only works in your own home network. Check the connection and try again."
CHOICES = {"size": SIZES, "speed": SPEEDS, "friends": FRIENDS}


def program(home):
    return Path(home) / "tools/j3link"


def missing(home):
    """The system libraries j3link needs and this PC does not have."""
    try:
        text = subprocess.run(["ldd", str(program(home))], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return sorted({line.split()[0] for line in text.splitlines() if "not found" in line})


def load(path):
    """The saved choices; anything missing or unknown is the default."""
    try:
        saved = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        saved = {}
    result = dict(DEFAULTS)
    for name, default in DEFAULTS.items():
        value = saved.get(name) if isinstance(saved, dict) else None
        if type(value) is type(default) and (name not in CHOICES or value in CHOICES[name]):
            result[name] = value
    return result


def host_command(home, socket, choices, fps):
    return [str(program(home)), "host", "--socket", socket, "--size", SIZES[choices["size"]], "--fps", str(fps),
            "--mbit", str(SPEEDS[choices["speed"]]), "--guests", choices["friends"]]


def join_command(home, code, choices, motion_port=0):
    return [str(program(home)), "join", "--fullscreen", "--name", choices["name"][:24] or "Player", "--code", "".join(code.split()),
            *(["--motion-port", str(motion_port)] if motion_port else [])]


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as one:
        one.bind(("127.0.0.1", 0))
        return one.getsockname()[1]


def end_with_launcher():
    """In the new program: it gets SIGTERM when the launcher is gone, so no rig program stays behind."""
    ctypes.CDLL(None).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


def start_rig(home, settings, port):
    """Splinter Edition for a friend who joins: the program that feeds their motion rig. ValueError: the rig's address is wrong."""
    address, rig_port = splinter.check(settings["rig_ip"], settings["rig_port"])
    logs = Path(home) / "data/j3shnipe/logs"
    logs.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen([sys.executable, "-B", str(Path(home) / "launcher/splinter.py"), "--play", address, str(rig_port), settings["rig_strength"],
                             str(port), settings["rig_feel"]], env={**os.environ, "SPLINTER_RECORD": str(logs / "splinter-online.csv")},
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=end_with_launcher)


class Link:
    """One running j3link, or none. Its lines come to the listener on the window's thread."""

    def __init__(self, home):
        self.home, self.file = Path(home), Path(home) / "data/online.json"
        self.choices = load(self.file)
        self.socket = str(Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / f"j3sports-link-{os.getpid()}")
        self.process, self.mode, self.listener, self.rig = None, None, lambda event: None, None
        self.command, self.keep, self.again = [], {}, []

    def change(self, **values):
        self.choices.update(values)
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(self.choices, indent=2))

    def start(self, mode, command):
        self.stop()
        if len(self.choices["who"]) != 32:
            self.change(who=secrets.token_hex(16))
        # After a crash: the host's join code stays good, and the host knows a friend again.
        self.command, self.again = command, []
        self.keep = {"J3LINK_SECRET": secrets.token_hex(16)} if mode == "host" else {"J3LINK_WHO": self.choices["who"]}
        self.run()
        self.mode = mode

    def run(self):
        self.process = process = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                                  env={**os.environ, **self.keep})
        threading.Thread(target=self.read, args=(process,), daemon=True).start()

    def read(self, process):
        for line in process.stdout:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            GLib.idle_add(self.tell, process, event)
        GLib.idle_add(self.tell, process, {"event": "closed", "code": process.wait()})

    def tell(self, process, event):
        if process is self.process:  # not from one that was stopped before
            if event["event"] == "closed" and self.crashed(event["code"]):
                GLib.timeout_add(1200, self.restart, process)  # the host lets go of a silent seat after a second
                event = {"event": "restart"}
            elif event["event"] == "closed":
                self.process = self.mode = None
                self.rest()
            self.listener(event)
        return False

    def crashed(self, code):
        """It broke off (not: it ended, or somebody ended it), and not again and again."""
        self.again = [t for t in self.again if time.monotonic() - t < 300]
        if code >= 0 or code in (-signal.SIGTERM, -signal.SIGINT, -signal.SIGHUP) or len(self.again) >= 3:
            return False
        self.again.append(time.monotonic())
        return True

    def restart(self, process):
        if process is self.process:  # nobody pressed Stop meanwhile
            try:
                self.run()
            except OSError:
                self.tell(process, {"event": "closed", "code": 1})
        return False

    def say(self, line):
        try:
            self.process.stdin.write(line + "\n")
            self.process.stdin.flush()
        except (AttributeError, OSError, ValueError):
            pass

    def rest(self):
        """The rig program lets the rig come to rest and ends."""
        rig, self.rig = self.rig, None
        if rig:
            rig.terminate()
            threading.Thread(target=rig.wait, daemon=True).start()

    def stop(self):
        self.rest()
        process, self.process, self.mode = self.process, None, None
        if process:
            try:
                process.stdin.close()  # it says goodbye to the friends and closes the router's port
            except OSError:
                pass


def page(link, window, ui):
    """The page. ui: j3sports.py, for its building blocks."""
    label, box, button = ui.label, ui.box, ui.button

    def choice(name):
        widget, group = Gtk.Box(css_classes=["choice"], homogeneous=True, width_request=300, valign=Gtk.Align.CENTER), None
        for text in CHOICES[name]:
            one = Gtk.ToggleButton(label=text, group=group, active=text == link.choices[name], hexpand=True)
            group = group or one
            one.connect("toggled", lambda b, v=text: b.get_active() and link.change(**{name: v}))
            widget.append(one)
        widget.set_hexpand(False)  # the same width in every row
        return widget

    def copy(entry):
        Gdk.Display.get_default().get_clipboard().set(entry.get_text())
        window.say("Copied.")

    def code_line(name, note):
        entry = Gtk.Entry(editable=False, hexpand=True)
        return entry, box(label(name, "name"), label(note, "dim", wrap=True),
                          box(entry, button("Copy", lambda: copy(entry)), vertical=False, spacing=10), spacing=6, visible=False, margin_top=8, margin_bottom=8)

    # ---- Host ----
    host = button("Host a game", lambda: on_host())
    host_state = label("You run the game, your friend sees it and plays along as Player 2.", "dim", wrap=True)
    code, code_box = code_line("Join code", "Send it only to your friend: whoever has it can join. It is new every time.")
    reply = Gtk.Entry(hexpand=True, placeholder_text="J3R.…")
    reply_box = box(label("If your friend cannot connect", "name"), label("Paste the reply code from their launcher here: it lets them through your router and firewall.", "dim", wrap=True),
                    box(reply, button("Let in", lambda: link.say("reply " + "".join(reply.get_text().split()))), vertical=False, spacing=10), spacing=6, visible=False,
                    margin_top=8, margin_bottom=8)
    players = box(spacing=4)
    fair = Gtk.Switch(active=link.choices["fair"], valign=Gtk.Align.CENTER)

    def on_fair(widget, _p):
        link.change(fair=widget.get_active())
        if link.mode == "host":
            link.say("fair on" if widget.get_active() else "fair off")
    fair.connect("notify::active", on_fair)
    options = box(ui.row("Friends", "How many may join. 3 for 2 against 2", choice("friends"), True),
                  ui.row("Picture for friends", "1440p needs a fast upload", choice("size")),
                  ui.row("Upload for each friend", "In Mbit/s, counted once for each friend: 3 friends at 15 need 45. Stay well below what your line can do. If a friend has about 100 Mbit/s of download, 30 answers about 3 ms sooner than 50", choice("speed")))
    host_card = box(box(box(label("Host", "big"), host_state, hexpand=True, spacing=2), host, vertical=False, spacing=24), code_box, reply_box, players, options,
                    ui.row("Fair Play", "Everyone reacts equally fast: you and near friends wait for the farthest one, near friends 15 ms at most. Off: everyone as fast as possible, you the fastest", fair),
                    css_classes=["card"], spacing=8)

    # ---- Join ----
    join = button("Join", lambda: on_join())
    join_state = label("Your friend runs the game. You need no copy here, only a controller.", "dim", wrap=True)
    given = Gtk.Entry(hexpand=True, placeholder_text="J3H.…")
    name = Gtk.Entry(text=link.choices["name"], max_length=24, valign=Gtk.Align.CENTER)
    name.connect("changed", lambda e: link.change(name=e.get_text()))
    answer, answer_box = code_line("Reply code", "Only if it does not connect within a few seconds: send this to the host.")
    numbers = label("", "name", wrap=True)
    join_card = box(box(box(label("Join", "big"), join_state, hexpand=True, spacing=2), join, vertical=False, spacing=24), box(given, spacing=6), answer_box, numbers,
                    ui.row("Your name", "What the host sees", name), css_classes=["card"], spacing=8)

    def clear(widget):
        while child := widget.get_first_child():
            widget.remove(child)

    def update():
        mode = link.mode
        host.set_label("Stop hosting" if mode == "host" else "Host a game")
        join.set_label("Leave" if mode == "join" else "Join")
        host.set_sensitive(mode != "join")
        join.set_sensitive(mode != "host")
        options.set_sensitive(mode is None)
        if mode != "host":
            code_box.set_visible(False)
            reply_box.set_visible(False)
            clear(players)
        if mode != "join":
            answer_box.set_visible(False)
            numbers.set_label("")

    def on_host():
        if link.mode == "host":
            link.stop()
            host_state.set_label("Stopped.")
            return update()
        if window.running:
            return window.say("Close the game first: hosting starts before it.", bad=True)
        rate = window.games[0].load()["frame_rate"]
        begin("host", host_command(link.home, link.socket, link.choices, int(rate) if rate.isdigit() else 120))
        if link.mode:
            host_state.set_label("Finding your address on the Internet and asking your router for a way in…")
            if getattr(window.games[0].launch, "NVIDIA", False):
                window.say("Hosting on NVIDIA is new and not tried on a real card yet.")

    def on_join():
        if link.mode == "join":
            link.stop()
            join_state.set_label("You left.")
            return update()
        if not given.get_text().strip():
            return window.say("Paste the join code first.", bad=True)
        if window.running:
            return window.say("Close the game first, then join.", bad=True)
        settings, rig, motion_port = window.games[0].load(), None, 0
        if settings.get("splinter"):
            if window.rig_test and window.rig_test.poll() is None:
                return window.say("The rig test is still running.", bad=True)
            try:
                motion_port = free_port()
                rig = start_rig(link.home, settings, motion_port)
            except (OSError, ValueError) as error:  # it never keeps anybody from playing
                rig, motion_port = None, 0
                window.say(f"The motion rig stays off: {error}", bad=True)
        begin("join", join_command(link.home, given.get_text(), link.choices, motion_port))
        link.rig = rig
        if link.mode is None:
            link.rest()
        if link.mode:
            join_state.set_label("Connecting…")

    def begin(mode, command):
        if lacks := missing(link.home):
            return window.say(f"This PC lacks {', '.join(lacks)}. On Arch or CachyOS: sudo pacman -Syu sdl3 ffmpeg opus libsodium", bad=True)
        try:
            link.start(mode, command)
        except OSError as error:
            window.say(f"Could not start: {error}", bad=True)
        update()

    def hear(event):
        kind, state = event["event"], host_state if link.mode == "host" else join_state
        if kind == "code":
            code.set_text(event["code"])
            code_box.set_visible(True)
            reply_box.set_visible(True)
            state.set_label("Ready. Send the join code, then press Play. HDR stays off while you host. Keep this window open."
                            + ("" if event["router"] else " Your router did not open a way in by itself: your friend's reply code may be needed."))
            if not event["internet"]:
                state.set_label(NO_ADDRESS)
                window.say("No Internet address found.", bad=True)
            link.say("fair on" if link.choices["fair"] else "fair off")
        elif kind == "reply" and "code" in event:
            answer.set_text(event["code"])
            answer_box.set_visible(True)
            if not event["internet"]:
                window.say("No Internet address found: the reply code only works at home.", bad=True)
        elif kind == "reply":
            if event["ok"]:
                reply.set_text("")  # room for the next friend's
            window.say("Your friend can connect now." if event["ok"] else "That is not a complete reply code.", bad=not event["ok"])
        elif kind == "joined":
            window.say(f"{event['name']} joined as Player {event['player']}.")
        elif kind == "left":
            window.say(f"Player {event['player']}: {event['why']}.")
        elif kind == "connected":
            answer_box.set_visible(False)
            state.set_label(f"Connected as Player {event['player']} over {event['way']}. F11: fullscreen, F2: numbers, F3: no tearing (a little slower).")
        elif kind == "away":
            state.set_label("Connection lost. Reconnecting by itself, for up to three minutes…")
            numbers.set_label("")
        elif kind == "restart":
            state.set_label("The connection program stopped. Starting it again…")
        elif kind == "status" and "players" in event:
            clear(players)
            for p in event["players"]:
                players.append(label(f"Player {p['player']}  {p['name']}:  ping {p['ping']:.0f} ms,  sees the picture after {p['picture']:.0f} ms,  {p['fps']} fps", "name"))
            if event["fair"]:
                players.append(label(f"Fair Play: your controller waits {event['fair']:.0f} ms", "dim"))
        elif kind == "status":
            numbers.set_label(f"Ping {event['ping']:.0f} ms,  picture after {event['picture']:.0f} ms,  {event['fps']} fps" + ("" if event["controller"] else "  -  no controller found"))
        elif kind == "error":
            state.set_label(event["text"])
            window.say(event["text"], bad=True)
        elif kind == "ended":
            state.set_label(f"Ended: {event['why']}.")
        elif kind == "closed":
            if event["code"]:
                window.say(f"The connection program stopped (code {event['code']}).", bad=True)
            update()

    link.listener = hear
    update()
    hosts = [box(label("HOST", "section"), host_card, spacing=8)] if window.games[0].emulator.is_file() else []
    return ui.page(*hosts, box(label("JOIN A FRIEND", "section"), join_card, spacing=8),
                   label("To find the way between you, J3Sports asks a public server (Cloudflare, or Google) for your Internet address, and your router for an open port "
                         "while you host. The game itself goes directly from PC to PC, encrypted.", "dim", wrap=True))
