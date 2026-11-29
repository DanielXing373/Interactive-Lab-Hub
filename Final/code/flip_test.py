#!/usr/bin/env python3
"""
Interactive test for the 4 small flip servos (MG90S) only.

Uses the flip channels in rig.SERVOS (servo 1 = arm 0 ... servo 4 = arm 3).
Plug them in, then type a number and press Enter:

  1 / 2 / 3 / 4   that servo wiggles (+20 deg and back) - see which one moves
  1s .. 4s        that servo does a slow ~180 deg sweep and comes back
  a               wiggle all four, in order 1 -> 4
  h               all four to home, one at a time, then release
  u 3 1200        servo 3 to 1200 us (500-2500), then stays there
  o               release all (servos go limp)
  q               quit

Only one servo moves at a time. After each action the servo is released.
"""

import sys
import time
import rig

FLIPS = sorted(c for c in rig.SERVOS if rig.SERVOS[c][1] == "flip")   # servo 1..4
WIGGLE_DEG = 20
SWEEP_DEG = 180


def ch_of(n):
    return FLIPS[n - 1]


def wiggle(r, n):
    ch = ch_of(n)
    home = r.pose(ch, "home")
    print("  servo %d (ch%d): home %d -> +%d deg -> home" % (n, ch, home, WIGGLE_DEG))
    r.move(ch, home, quiet=True)
    time.sleep(0.3)
    for _ in range(2):
        r.move(ch, home + rig.deg_to_us(ch, WIGGLE_DEG), quiet=True)
        time.sleep(0.3)
        r.move(ch, home, quiet=True)
        time.sleep(0.3)
    r.release(ch, quiet=True)


def sweep(r, n):
    ch = ch_of(n)
    home = r.pose(ch, "home")
    far = r.clamp(ch, home + rig.deg_to_us(ch, SWEEP_DEG))
    print("  servo %d (ch%d): sweep %d -> %d us (nominal %.0f deg), hold 2 s, back"
          % (n, ch, home, far, rig.us_to_deg(ch, far - home)))
    print("  watch: really half a turn? buzzing at the end? (Ctrl+C if it buzzes)")
    r.move(ch, home, quiet=True)
    time.sleep(0.3)
    r.move(ch, far, delay=0.02, quiet=True)
    time.sleep(2)
    r.move(ch, home, delay=0.02, quiet=True)
    r.release(ch, quiet=True)


def main():
    if len(FLIPS) != 4:
        sys.exit("rig.SERVOS must have 4 flip channels")
    r = rig.Rig()
    print(__doc__.split("Plug them in, then")[1].split("Only one")[0])
    try:
        while True:
            line = input("flip> ").strip().lower()
            if not line:
                continue
            if line == "q":
                break
            parts = line.split()
            if line in ("1", "2", "3", "4"):
                wiggle(r, int(line))
            elif len(line) == 2 and line[0] in "1234" and line[1] == "s":
                sweep(r, int(line[0]))
            elif line == "a":
                for n in range(1, 5):
                    wiggle(r, n)
                    time.sleep(0.5)
            elif line == "h":
                for n in range(1, 5):
                    ch = ch_of(n)
                    print("  servo %d (ch%d) -> home %d us" % (n, ch, r.pose(ch, "home")))
                    r.go(ch, "home", quiet=True)
                    time.sleep(0.3)
                r.release_all()
            elif parts[0] == "u" and len(parts) == 3 and parts[1] in ("1", "2", "3", "4"):
                n, ch = int(parts[1]), ch_of(int(parts[1]))
                us = r.move(ch, int(parts[2]), quiet=True)
                print("  servo %d (ch%d) at %d us (%+.0f deg from home), holding. 'o' to release"
                      % (n, ch, us, rig.us_to_deg(ch, us - r.pose(ch, "home"))))
            elif line == "o":
                r.release_all()
                print("  all released")
            else:
                print("  ? type 1-4, 1s-4s, a, h, u N US, o, q")
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        r.release_all()
        r.close()
        print("Released all.")


if __name__ == "__main__":
    main()
