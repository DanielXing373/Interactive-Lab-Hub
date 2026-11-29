#!/usr/bin/env python3
"""
First-round check: every servo, one at a time, wiggles a little around home
and you answer whether it looked right. Prints a summary table at the end.

  python selftest.py           # all 8
  python selftest.py 0 4       # only these
  python selftest.py flip --sweep
        # flips only: also do one slow home -> +180 deg -> home sweep
        # (NO cards in the clips: a turning card hits its neighbours when stacked)

Swing wiggle: home, +10 deg, -10 deg, home (twice).
Flip wiggle:  home, +20 deg, home (twice) - flip home sits near the 500 us end.
"""

import sys
import time
import rig

SWING_WIGGLE_DEG = 10
FLIP_WIGGLE_DEG = 20


def wiggle(r, ch):
    home = r.pose(ch, "home")
    d = rig.deg_to_us(ch, SWING_WIGGLE_DEG if rig.SERVOS[ch][1] == "swing" else FLIP_WIGGLE_DEG)
    seq = [home + d, home - d, home] if rig.SERVOS[ch][1] == "swing" else [home + d, home]
    r.move(ch, home, quiet=True)
    time.sleep(0.5)
    for _ in range(2):
        for us in seq:
            r.move(ch, us, quiet=True)
            time.sleep(0.4)


def sweep_flip(r, ch):
    home = r.pose(ch, "home")
    far = r.clamp(ch, home + rig.deg_to_us(ch, 180))
    print("    sweep %d -> %d us (%.0f deg nominal). Watch: does it really turn ~180? any buzzing at the end?"
          % (home, far, rig.us_to_deg(ch, far - home)))
    r.move(ch, far, delay=0.02, quiet=True)
    time.sleep(1.5)
    r.move(ch, home, delay=0.02, quiet=True)


def ask(msg):
    while True:
        a = input(msg).strip().lower()
        if a in ("y", "n", "s", "r"):
            return a


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    chans = rig.parse_channels(args)
    do_sweep = "--sweep" in sys.argv
    r = rig.Rig()
    results = {}
    try:
        for ch in chans:
            print("\n== ch%d  %s  (home %d us) ==" % (ch, rig.label(ch), r.pose(ch, "home")))
            while True:
                wiggle(r, ch)
                if do_sweep and rig.SERVOS[ch][1] == "flip":
                    sweep_flip(r, ch)
                a = ask("  OK? [y]es / [n]o / [r]epeat / [s]kip: ")
                if a != "r":
                    break
            results[ch] = {"y": "OK", "n": "PROBLEM", "s": "skipped"}[a]
            note = input("  note (Enter for none): ").strip() if a == "n" else ""
            if note:
                results[ch] += " - " + note
            r.release(ch)   # only one servo powered/holding at a time
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        r.release_all()
        r.close()
    print("\n===== summary =====")
    for ch in chans:
        print("ch%d  %-28s %s" % (ch, rig.label(ch), results.get(ch, "not run")))


if __name__ == "__main__":
    main()
