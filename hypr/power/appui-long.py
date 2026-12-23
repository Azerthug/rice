#!/usr/bin/python3 -I
"""Shuts the PC down when the power button is held (root service).

The ACPI button sends "pressed" and "released" at the same time: how long it is
held is invisible. So we wait for a press, then read the button's real state in
the Framework controller (/dev/cros_ec, read-only). Nothing runs while idle.

  appui-long.py         service
  appui-long.py --test  checks that the long press is seen, without shutting anything down
"""
import fcntl, glob, os, select, struct, subprocess, sys, time

HOLD = 1.0                      # secondes
KEY_POWER = 116
EVENT = struct.Struct("llHHi")
READMEM = 0xC108EC01            # CROS_EC_DEV_IOCRDMEM : _IOWR(0xEC, 1, 264 octets)
SWITCHES, POWER_PRESSED = 0x30, 0x02


def pressed(ec):
    buf = bytearray(struct.pack("II", SWITCHES, 1) + bytes(256))
    fcntl.ioctl(ec, READMEM, buf)
    return bool(buf[8] & POWER_PRESSED)


def button():
    for d in glob.glob("/sys/class/input/event*"):
        with open(d + "/device/phys") as f:
            if f.read().startswith("PNP0C0C/"):
                return "/dev/input/" + os.path.basename(d)
    sys.exit("Power button not found")


def held(ec):
    """How long the button stays pressed, capped at HOLD."""
    start = time.monotonic()
    while pressed(ec):
        if time.monotonic() - start >= HOLD:
            return HOLD
        time.sleep(0.04)
    return time.monotonic() - start


def main():
    test = "--test" in sys.argv
    ec = os.open("/dev/cros_ec", os.O_RDWR | os.O_CLOEXEC)
    pressed(ec)                 # fails right away if reading isn't possible
    dev = os.open(button(), os.O_RDONLY | os.O_CLOEXEC)
    if test:
        print("Hold the power button for 2 seconds, then release…", flush=True)
    end = time.monotonic() + 30
    while True:
        if test and not select.select([dev], [], [], max(0, end - time.monotonic()))[0]:
            sys.exit("No long press detected in 30 seconds.")
        data = os.read(dev, EVENT.size * 64)
        if not any(t == 1 and c == KEY_POWER and v == 1 for _, _, t, c, v in EVENT.iter_unpack(data)):
            continue
        t = held(ec)
        if test:
            print(f"  appui de {t:.2f} s", flush=True)
        if t >= HOLD:
            if test:
                return
            subprocess.run(["systemctl", "poweroff"])


main()
