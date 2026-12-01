#!/usr/bin/env python3
"""
First real run: the two joystick choices pick the branch, then the cards do
the three reveals of that branch. No sound yet (questions are printed).
Home and quitting are typed in the terminal.

  python show_test.py

Terminal commands (type, then Enter):
  go      start a round: Q1 and Q2 on the joystick, then reveal 1 -> 2 -> 3
  home    all cards back to the stack
  q       quit (goes home first, then all servos go limp)

A round:
  1. if the cards are not at home, they go home first
  2. Q1 and Q2 on the joystick (same as choice_test.py)
  3. reveal 1 (fan), 2 s, reveal 2 (gimmick out + flip), 2 s, reveal 3 (blanks)
  4. it stays there until you type home

Ctrl+C stops at once; then type home (or q).
Uses the poses and settings saved by poses.py (calibration.json).
"""

import time
import rig
import poses
import stick
import choice_test

PAUSE = 2.0                          # s between reveals
REVEALS = [("1", "reveal 1: fan"), ("2a", "reveal 2: gimmick out and flip"),
           ("3a", "reveal 3: blanks spread and flip")]


def reveal(p, branch):
    if p.stage != "home":
        p.goto("home")
    p.branch = branch
    for i, (stage, what) in enumerate(REVEALS):
        if i:
            time.sleep(PAUSE)
        print("\n== %s" % what)
        p.goto(stage)


def main():
    r = rig.Rig()
    p = poses.Poses(r)
    s = stick.Stick()
    print(__doc__.split("Terminal commands")[1].join(["Terminal commands", ""]))
    try:
        input("All servos go to the stack pose, one at a time. Hands clear, then Enter... ")
        p.goto("home")
        while True:
            try:
                line = input("\nshow (%s)> " % p.name(p.stage).split(" ")[0]).strip().lower()
                if line == "q":
                    break
                if line == "home":
                    p.goto("home")
                elif line == "go":
                    if p.stage != "home":
                        print("  cards go home first")
                        p.goto("home")
                    branch, why = choice_test.round_(s)
                    if branch is None:
                        print("\n== %s: nothing moves" % why)
                        continue
                    print("\n== %s  ->  branch %s (%s)"
                          % (why, branch.upper(), "hearts" if branch == "h" else "diamonds"))
                    reveal(p, branch)
                    print("\n== done. Type home when you have looked.")
                elif line:
                    print("  type go, home or q")
            except KeyboardInterrupt:
                print("\n  stopped. Servos still hold. Type home (or q).")
        if p.stage != "home":
            p.goto("home")
    except EOFError:
        print()
    finally:
        r.release_all()
        r.close()
        print("Released all.")


if __name__ == "__main__":
    main()
