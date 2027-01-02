#!/usr/bin/env python3
"""F5 takes a screenshot while a game runs (KDE Plasma with Spectacle; elsewhere this does nothing).
start.py starts it next to the game and it ends with it: shots.py <game> <log of the game> <program> <folder>
The folder gets the pictures and played.txt: every game started, and for every picture the place in the log that belongs to it."""
import ctypes
import hashlib
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

F5 = 0x01000034  # as Qt numbers the keys
SERVICE, PATH, FACE = "org.kde.kglobalaccel", "/kglobalaccel", "org.kde.KGlobalAccel"
ACTION = ["j3sports-screenshot", "screenshot", "J3Sports", "Screenshot of the game"]


def note(folder, text):
    with (folder / "played.txt").open("a", encoding="utf-8") as book:
        book.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}\n")


def main():
    parent = os.getppid()
    ctypes.CDLL(None).prctl(1, signal.SIGTERM)  # ends with start.py, whatever happens to that
    game, log, program, folder = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    folder.mkdir(parents=True, exist_ok=True)
    try:
        mark = hashlib.sha256(program.read_bytes()).hexdigest()[:12]
    except OSError:
        mark = "unknown"
    note(folder, f"START {game} program={mark} log={log}")
    if not shutil.which("spectacle"):
        return
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    loop = GLib.MainLoop()
    running = []

    def call(method, kinds, *values):
        return bus.call_sync(SERVICE, PATH, FACE, method, GLib.Variant(kinds, values), None, Gio.DBusCallFlags.NONE, 3000, None)

    def taken(process, shot, text):
        if process.poll() is None:
            return True
        running.clear()
        note(folder, text if shot.is_file() else f"{text} FAILED code={process.returncode}")
        return False

    def press(*signal_data):
        if running or signal_data[5].unpack()[1] != ACTION[1]:
            return
        shot = folder / f"{game}-{time.strftime('%Y%m%d-%H%M%S')}.png"
        size = log.stat().st_size if log.is_file() else 0
        text = f"SHOT {shot.name} mono={time.monotonic():.3f} log={log} byte={size}"
        running.append(subprocess.Popen(["spectacle", "-b", "-n", "-a", "-o", str(shot)], stdin=subprocess.DEVNULL,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        GLib.timeout_add(200, taken, running[0], shot, text)

    call("doRegister", "(as)", ACTION)
    bus.signal_subscribe(SERVICE, "org.kde.kglobalaccel.Component", "globalShortcutPressed", None, ACTION[0],
                         Gio.DBusSignalFlags.NONE, press)
    got = call("setShortcutKeys", "(asa(ai)u)", ACTION, [([F5, 0, 0, 0],)], 2 | 4).unpack()[0]  # in use now; not what was stored
    note(folder, "F5 ready" if any(F5 in keys[0] for keys in got) else "F5 is taken by another program")
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)
    try:
        if os.getppid() == parent:
            loop.run()
    finally:  # F5 belongs to the other programs again
        call("unregister", "(ss)", ACTION[0], ACTION[1])
    if running:
        running[0].wait(10)


if __name__ == "__main__":
    main()
