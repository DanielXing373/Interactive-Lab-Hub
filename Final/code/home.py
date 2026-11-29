#!/usr/bin/env python3
"""
Move servos to their home pose, one at a time, and HOLD there until Enter.
Use it before pressing horns / arms onto the splines, and as a reset.

  python home.py            # all 8
  python home.py swing      # channels 0-3
  python home.py 4 5        # just these
  python home.py --no-hold  # go home, then release right away

Home = saved 'home' pose from calibration.json, else swing 1500 us / flip 550 us.
"""

import sys
import time
import rig


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    chans = rig.parse_channels(args)
    r = rig.Rig()
    try:
        for ch in chans:
            us = r.pose(ch, "home")
            print("ch%d  %-28s -> home %d us" % (ch, rig.label(ch), us))
            r.go(ch, "home", quiet=True)
            time.sleep(0.3)
        if "--no-hold" in sys.argv:
            return
        input("\nHolding. Mount horns / check positions now. Press Enter to release... ")
    except KeyboardInterrupt:
        print()
    finally:
        r.release_all()
        r.close()
        print("Released.")


if __name__ == "__main__":
    main()
