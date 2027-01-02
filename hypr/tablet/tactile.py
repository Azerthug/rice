"""Reads the touchscreen directly, to catch a finger tap or swipe even when Hyprland ignores it.

Used by the stylus button (all touch is off, except a short clean tap on that button), and by
the swipe up from the bottom that leaves fullscreen (works whatever is on screen).
Needs the udev rule installed by tactile-install.sh.
"""
import fcntl
import glob
import os
import struct

EVENT = struct.Struct("llHHi")
EV_SYN, EV_ABS = 0, 3
SLOT, X, Y, TRACKING = 0x2f, 0x35, 0x36, 0x39
MAX_TIME, MAX_MOVE = 0.7, 0.03     # seconds; share of the screen (beyond that: palm or swipe)


def find():
    """the touchscreen's device file, or None if it can't be read"""
    for link in glob.glob("/sys/class/input/event*"):
        try:
            with open(f"/run/udev/data/c{open(link + '/dev').read().strip()}") as f:
                if "E:ID_INPUT_TOUCHSCREEN=1\n" not in f:
                    continue
        except OSError:
            continue
        path = "/dev/input/" + os.path.basename(link)
        if os.access(path, os.R_OK):
            return path
    return None


def axis_range(fd, axis):
    buf = bytearray(24)
    fcntl.ioctl(fd, 0x80184540 + axis, buf)        # EVIOCGABS
    _, low, high, *_ = struct.unpack("6i", buf)
    return low, high


def rotate(u, v, transform):
    """raw coordinates (0 to 1) → rotated screen; same matrices as Hyprland"""
    return [(u, v), (1 - v, u), (1 - u, 1 - v), (v, 1 - u)][transform]


class Taps:
    """receives the device bytes, calls on_tap(u, v) for each short one-finger tap, and
    on_swipe(u0, v0, u1, v1) for each one-finger touch that moved (raw coordinates, 0 to 1)"""

    def __init__(self, x_range, y_range, on_tap, on_swipe=None):
        self.ranges, self.on_tap, self.on_swipe = {X: x_range, Y: y_range}, on_tap, on_swipe
        self.single = False          # one finger from start to end (for swipes)
        self.slot, self.fingers, self.pos = 0, set(), {}
        self.start = None            # (time, slot, u, v) of the current touch
        self.last = (-1, -1)         # where that finger was last seen
        self.valid = False

    def feed(self, data):
        for sec, usec, kind, code, value in EVENT.iter_unpack(data):
            if kind == EV_ABS and code == SLOT:
                self.slot = value
            elif kind == EV_ABS and code == TRACKING:
                self.fingers.add(self.slot) if value >= 0 else self.fingers.discard(self.slot)
            elif kind == EV_ABS and code in self.ranges:
                low, high = self.ranges[code]
                self.pos[self.slot, code] = (value - low) / (high - low)
            elif kind == EV_SYN:
                self.sync(sec + usec / 1e6)

    def sync(self, now):
        if self.start is None:
            if self.fingers:
                slot = min(self.fingers)
                self.valid = self.single = len(self.fingers) == 1
                self.start = now, slot, self.pos.get((slot, X), -1), self.pos.get((slot, Y), -1)
            return
        began, slot, u, v = self.start
        if len(self.fingers) > 1:
            self.single = False
        if len(self.fingers) > 1 or now - began > MAX_TIME \
                or abs(self.pos.get((slot, X), -1) - u) > MAX_MOVE or abs(self.pos.get((slot, Y), -1) - v) > MAX_MOVE:
            self.valid = False
        if self.fingers:
            self.last = self.pos.get((slot, X), -1), self.pos.get((slot, Y), -1)
        else:
            self.start = None
            if self.valid:
                self.on_tap(u, v)
            elif self.single and self.on_swipe and now - began < MAX_TIME * 2:
                self.on_swipe(u, v, *self.last)


class Reader:
    """reads the touchscreen in the GLib loop, until close()"""

    def __init__(self, path, on_tap, on_swipe=None):
        from gi.repository import GLib
        self.glib = GLib
        self.fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        self.taps = Taps(axis_range(self.fd, X), axis_range(self.fd, Y), on_tap, on_swipe)
        self.source = GLib.io_add_watch(self.fd, GLib.PRIORITY_DEFAULT,
                                        GLib.IOCondition.IN | GLib.IOCondition.HUP | GLib.IOCondition.ERR, self.ready)

    def ready(self, *_):
        try:
            self.taps.feed(os.read(self.fd, EVENT.size * 64))
        except BlockingIOError:
            pass
        except OSError:              # device gone
            self.source = None
            self.close()
            return False
        return self.source is not None

    def close(self):
        if self.source:
            self.glib.source_remove(self.source)
            self.source = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
