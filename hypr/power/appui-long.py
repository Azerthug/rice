#!/usr/bin/python3 -I
"""Éteint le PC quand le bouton d'alimentation reste enfoncé (service root).

Le bouton ACPI envoie « appuyé » et « relâché » en même temps : sa durée est
invisible. On attend donc un appui, puis on lit l'état réel du bouton dans le
contrôleur du Framework (/dev/cros_ec, lecture seule). Rien ne tourne au repos.

  appui-long.py         service
  appui-long.py --test  vérifie que l'appui long est bien vu, sans rien éteindre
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
    sys.exit("Bouton d'alimentation introuvable")


def held(ec):
    """Durée pendant laquelle le bouton reste enfoncé, plafonnée à HOLD."""
    start = time.monotonic()
    while pressed(ec):
        if time.monotonic() - start >= HOLD:
            return HOLD
        time.sleep(0.04)
    return time.monotonic() - start


def main():
    test = "--test" in sys.argv
    ec = os.open("/dev/cros_ec", os.O_RDWR | os.O_CLOEXEC)
    pressed(ec)                 # échoue tout de suite si la lecture n'est pas possible
    dev = os.open(button(), os.O_RDONLY | os.O_CLOEXEC)
    if test:
        print("Garde le bouton d'alimentation enfoncé 2 secondes, puis relâche…", flush=True)
    end = time.monotonic() + 30
    while True:
        if test and not select.select([dev], [], [], max(0, end - time.monotonic()))[0]:
            sys.exit("Aucun appui long détecté en 30 secondes.")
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
