#!/usr/bin/env python3
"""
Interactive calibration: nudge one servo at a time and save named poses
into calibration.json.

  python calibrate.py

Commands (type, then Enter):
  ch N        select channel N (see rig.SERVOS); moves it to its current home
  + / -       nudge 1 step  (5 us; swing ~0.7 deg, flip ~0.45 deg)
  ++ / --     nudge 10 steps (50 us)
  u N         go to N us
  g NAME      go to saved pose NAME
  s NAME      save current pulse as pose NAME   (home, face, back, ...)
  off         release this channel (goes limp)
  l           list all saved poses
  q           quit (releases everything)

Poses used so far:
  swing  home = arm in the stacked position (card lined up with the others)
  flip   home = card face toward the audience (clip parallel to the board)
  flip   back = card back toward the audience (~180 deg from home)
"""

import rig

HELP = __doc__.split("Commands (type, then Enter):")[1].split("Poses used")[0]


def show(r, ch):
    us = r.pos.get(ch)
    home = r.pose(ch, "home")
    print("  ch%d %s | now %s us | %+.1f deg from home (%d us)"
          % (ch, rig.label(ch), us, rig.us_to_deg(ch, (us or home) - home), home))


def main():
    r = rig.Rig()
    ch = None
    print(HELP)
    try:
        while True:
            line = input("cal%s> " % ("" if ch is None else " ch%d" % ch)).strip()
            if not line:
                continue
            cmd, _, arg = line.partition(" ")
            arg = arg.strip()
            if cmd == "q":
                break
            if cmd == "l":
                for c in sorted(rig.SERVOS):
                    print("  ch%d %-28s %s" % (c, rig.label(c), r.cal.get(str(c), {}) or "-"))
                continue
            if cmd == "ch":
                if ch is not None:
                    r.release(ch)
                ch = int(arg)
                if ch not in rig.SERVOS:
                    print("  use one of: %s" % " ".join(map(str, sorted(rig.SERVOS)))); ch = None; continue
                r.go(ch, "home", quiet=True)
                show(r, ch)
                continue
            if ch is None:
                print("  pick a channel first: ch N"); continue
            cur = r.pos.get(ch, r.pose(ch, "home"))
            if cmd in ("+", "-", "++", "--"):
                step = rig.STEP_US * (10 if len(cmd) == 2 else 1)
                r.move(ch, cur + (step if cmd[0] == "+" else -step), quiet=True)
            elif cmd == "u":
                r.move(ch, int(arg), quiet=True)
            elif cmd == "g":
                r.go(ch, arg or "home", quiet=True)
            elif cmd == "s":
                if not arg:
                    print("  give a name, e.g. s home"); continue
                r.save_pose(ch, arg, cur)
                print("  saved ch%d %s = %d us" % (ch, arg, cur))
            elif cmd == "off":
                r.release(ch)
                print("  released"); continue
            else:
                print(HELP); continue
            show(r, ch)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        r.release_all()
        r.close()
        print("Released all. Poses are in calibration.json")


if __name__ == "__main__":
    main()
