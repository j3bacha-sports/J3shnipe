#!/usr/bin/env python3
"""Splinter Edition: motion data for a rig, over UDP, in the layout of DiRT Rally 2.0 (extradata=3), which SimHub reads.

splinter.py --test IP PORT STRENGTH           about a minute of slow, small movement without a game: all six directions, one after the other
splinter.py --play IP PORT STRENGTH IN FEEL   while a game runs: reads the emulator's controller data on 127.0.0.1:IN

FEEL: "Checks only" = the controller's vibration (hits); "Checks and skating" = also a made-up motion from the left stick.
Nothing is read from the player in the game. In menus and scenes,
without data and at the end the rig glides back to rest.
"""
import ipaddress
import math
import os
import signal
import socket
import struct
import sys
import time

RATE = 100                                      # packets a second; SimHub wants 60 or more
STRENGTH = {"Gentle": .35, "Medium": .65, "Full": 1.0}
FEELS = ("Checks only", "Checks and skating")
MAX_G, MAX_JERK = .8, 6.0                       # never more than this, in g and g a second, at full strength
TOP_SPEED, REACH = 9.0, .7                      # m/s of a fast skater; seconds to follow the stick
TURN = 3.5                                      # rad/s, the fastest turn
QUIET = .3                                      # seconds without data before the rig goes to rest
INPUT = struct.Struct("<4sI6fII2f")             # J3T2, number, left x y, right x y, haptics left right, play, buttons, L2, R2

HIT = struct.Struct("<4s4I2f9fI")               # J3H1, number, kind, this player, other player, strength, seconds, this x y z, other x y z, facing x y z, flags


def check(address, port):
    """(address, port) as the sender takes them, or a ValueError in plain words."""
    try:
        ip = ipaddress.IPv4Address(str(address).strip())
    except ValueError:
        raise ValueError("The rig's IP address looks like 192.168.1.50") from None
    if ip.is_multicast or ip.is_unspecified or ip.is_reserved or str(ip).endswith(".255"):
        raise ValueError("That is not the address of one PC")
    if not str(port).strip().isdigit() or not 1024 <= int(port) <= 65535:
        raise ValueError("The port is a number from 1024 to 65535")
    return str(ip), int(port)


def toward(value, goal, step):
    return value + max(-step, min(step, goal - value))


class Skater:
    """A made-up skater that follows the stick."""

    def __init__(self, strength, skating=True):
        self.strength, self.skating = strength, skating
        self.side = self.lap = 0.0
        self.pitch = self.roll = self.lift = self.lift_speed = 0.0  # radians: nose up, right side down; meters: up
        self.t = self.heading = self.speed_x = self.speed_z = self.x = self.z = 0.0
        self.lat = self.lon = self.hit = self.last_haptic = self.level = self.distance = 0.0

    def step(self, dt, stick_x=0.0, stick_y=0.0, left=0.0, right=0.0, active=False):
        self.t += dt
        self.level = toward(self.level, 1.0 if active else 0.0, dt / (2.0 if active else .7))  # soft start and stop
        self.lap = self.lap + dt if self.level else 0.0
        length = math.hypot(stick_x, stick_y)
        if not active or not self.skating or length < .15:
            stick_x = stick_y = length = 0.0
        if length > 1:
            stick_x, stick_y = stick_x / length, stick_y / length
        old_x, old_z = self.speed_x, self.speed_z
        share = 1 - math.exp(-dt / REACH)
        self.speed_x += (stick_x * TOP_SPEED - self.speed_x) * share
        self.speed_z += (stick_y * TOP_SPEED - self.speed_z) * share
        ax, az = (self.speed_x - old_x) / dt / 9.81, (self.speed_z - old_z) / dt / 9.81
        if length and math.hypot(self.speed_x, self.speed_z) > .5:
            turn = (math.atan2(self.speed_x, self.speed_z) - self.heading + math.pi) % (2 * math.pi) - math.pi
            self.heading += max(-TURN * dt, min(TURN * dt, turn))
        s, c = math.sin(self.heading), math.cos(self.heading)
        # A hit: a sudden rise of the haptics gives a short push back that fades.
        haptic = max(left, right)
        if active and haptic - self.last_haptic > .25:
            self.hit = max(self.hit, min(1.0, haptic))
            self.side = (left - right) / haptic  # felt more on the left: pushed to the right
        self.last_haptic = max(haptic, self.last_haptic - 2 * dt)
        self.hit *= math.exp(-dt / .15)
        size, step = self.strength * self.level, MAX_JERK * self.strength * dt
        limit = lambda g: max(-MAX_G, min(MAX_G, g)) * size
        self.lon = toward(self.lon, limit((ax * s + az * c) * .6 - self.hit * .8), step)
        self.lat = toward(self.lat, limit((ax * c - az * s) * .6 + self.hit * self.side * .6), step)
        self.x, self.z = self.x + self.speed_x * dt, self.z + self.speed_z * dt
        self.distance += math.hypot(self.speed_x, self.speed_z) * dt
        return self.packet()

    def packet(self):
        f, s, c = [0.0] * 66, math.sin(self.heading), math.cos(self.heading)
        speed = math.hypot(self.speed_x, self.speed_z) * self.level
        f[0], f[1] = self.t, self.lap           # the lap time is 0 in menus
        f[2], f[4], f[6], f[7] = self.distance, self.x, self.z, speed
        f[8], f[10] = self.speed_x * self.level, self.speed_z * self.level
        up, flat, lean, level = math.sin(self.pitch), math.cos(self.pitch), math.sin(self.roll), math.cos(self.roll)
        f[11:14] = [c * level + s * up * lean, -flat * lean, -s * level + c * up * lean]  # to the right
        f[14:17] = [s * flat, up, c * flat]     # forward
        f[5], f[9] = self.lift, self.lift_speed
        f[17:21], f[21:25] = [self.lift] * 4, [self.lift_speed] * 4  # the suspension: some rigs take up and down from it
        f[25:29] = [speed] * 4
        f[33], f[34], f[35] = 1.0, self.lat, self.lon
        f[37], f[63], f[64], f[65] = 200.0, 700.0, 100.0, 5.0  # engine speeds are sent as rpm / 10
        f[60], f[61] = 1.0, 1000.0
        return struct.pack("<66f", *f)


class Tester(Skater):
    """All six directions, one after the other, 8 seconds each: forward and back, side to side, turn, nose up and down,
    lean to the sides, up and down."""

    LENGTH = 56.0

    def step(self, dt, **_):
        self.t += dt
        self.lap = self.t
        wave = lambda start: math.sin((self.t - start) * math.pi / 4) if start <= self.t < start + 8 else 0.0
        self.lon, self.lat = .25 * self.strength * wave(1), .25 * self.strength * wave(10)
        # Smooth at both ends, so that no turn or tilt starts with a jerk.
        soft = lambda start: wave(start) * math.sin((self.t - start) * math.pi / 8) ** 2
        self.heading = math.radians(20) * self.strength * soft(19)
        self.pitch, self.roll = math.radians(8) * self.strength * soft(28), math.radians(8) * self.strength * soft(37)
        lift, self.lift = self.lift, .03 * self.strength * soft(46)
        self.lift_speed = (self.lift - lift) / dt
        return self.packet()

    def fade(self):
        """Stopped by hand: back to rest within the last second."""
        for name in ("lon", "lat", "heading", "pitch", "roll", "lift", "lift_speed"):
            setattr(self, name, getattr(self, name) * .96)
        return self.packet()


class Recorder:
    """What the controller did around each vibration, for learning which one is a check: SPLINTER_RECORD=<file>. No more than 20,000 lines."""

    def __init__(self, path):
        self.file, self.start, self.until, self.lines = open(path, "w", buffering=1), time.monotonic(), 0.0, 0
        self.file.write("seconds,play,buttons,left_x,left_y,right_x,right_y,l2,r2,vibration_left,vibration_right\n")

    def note(self, now, flag, buttons, sticks, left, right):
        if max(left, right) > .02:
            self.until = now + .5
        if now < self.until and self.lines < 20000:
            self.lines += 1
            self.file.write(f"{now - self.start:.3f},{flag},{buttons:#x}," + ",".join(f"{v:.2f}" for v in (*sticks, left, right)) + "\n")



class HitRecorder:
    """Every hit the game worked out, with the sticks and the vibration of that moment: SPLINTER_HITS=<file>. Recorded only, the
    rig does not move from it: the directions are not known yet. A line without a hit, 20 times a second, shows the sticks."""

    def __init__(self, path):
        self.file, self.start, self.next, self.lines = open(path, "w", buffering=1), time.monotonic(), 0.0, 0
        self.file.write("seconds,left_x,left_y,vibration_left,vibration_right,number,kind,this,other,strength,game_seconds,"
                        "this_x,this_y,this_z,other_x,other_y,other_z,facing_x,facing_y,facing_z,flags\n")

    def note(self, now, sticks, haptic, hit=()):
        if self.lines < 200000 and (hit or now >= self.next):
            self.next, self.lines = now + .05 if not hit else self.next, self.lines + 1
            self.file.write(f"{now - self.start:.3f}," + ",".join(f"{v:.5g}" if isinstance(v, float) else str(v) for v in (*sticks, *haptic, *hit)) + "\n")


def main(args):
    if len(args) < 4 or len(args) != {"--test": 4, "--play": 6}.get(args[0]) or args[3] not in STRENGTH or args[5:] and args[5] not in FEELS:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        target = check(args[1], args[2])
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    test, going = args[0] == "--test", [True]
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, lambda *_: going.clear())
    model = Tester(STRENGTH[args[3]]) if test else Skater(STRENGTH[args[3]], args[5] == FEELS[1])
    out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    source = None
    if not test:
        source = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        source.bind(("127.0.0.1", int(args[4])))
        source.setblocking(False)
    try:
        record = Recorder(os.environ["SPLINTER_RECORD"]) if source and os.environ.get("SPLINTER_RECORD") else None
    except OSError:
        record = None
    try:
        hits = HitRecorder(os.environ["SPLINTER_HITS"]) if source and os.environ.get("SPLINTER_HITS") else None
    except OSError:
        hits = None
    sticks, haptic, play, heard, before, end = (0.0, 0.0), (0.0, 0.0), False, -9.0, time.monotonic(), None
    while True:
        now = time.monotonic()
        dt, before = min(.05, max(.001, now - before)), now
        while source:
            try:
                data = source.recv(256)
            except OSError:
                break
            if hits and len(data) == HIT.size and data[:4] == b"J3H1":
                hits.note(now, sticks, haptic, HIT.unpack(data)[1:])
            if len(data) == INPUT.size and data[:4] == b"J3T2":
                _, _, lx, ly, rx, ry, large, small, flag, buttons, l2, r2 = INPUT.unpack(data)
                if record:
                    record.note(now, flag, buttons, (lx, ly, rx, ry, l2, r2), large, small)
                if all(map(math.isfinite, (lx, ly, large, small))):
                    sticks, haptic, play, heard = (max(-1, min(1, lx)), max(-1, min(1, ly))), (max(0, min(1, large)), max(0, min(1, small))), flag == 1, now
        if hits and play:
            hits.note(now, sticks, haptic)
        if not going and end is None:
            end = now + 1.0                     # a second to come to rest
        active = play and now - heard < QUIET and end is None
        if test and end is not None:
            packet = model.fade()
        else:
            packet = model.step(dt, stick_x=sticks[0], stick_y=sticks[1], left=haptic[0], right=haptic[1], active=active)
        try:
            out.sendto(packet, target)
        except OSError:
            pass                                # the rig's PC is off or not reachable: try again
        if (end is not None and now >= end) or (test and model.t >= Tester.LENGTH):
            return 0
        time.sleep(max(0, 1 / RATE - (time.monotonic() - now)))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
