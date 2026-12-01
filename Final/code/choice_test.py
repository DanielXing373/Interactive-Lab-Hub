#!/usr/bin/env python3
"""
Try the two audience choices with the joystick. Nothing moves, no sound yet:
the questions are printed, and at the end it prints which branch the show
would take.

  python choice_test.py

Flow (left / right as seen by the audience):
  Q1  red or black?           left = red             right = black
  red   -> Q2 pick one:       left = hearts   -> H   right = diamonds        -> D
  black -> Q2 remove one:     left = hearts   -> D   right = diamonds        -> H
          (removing hearts leaves diamonds, removing diamonds leaves hearts)

Each question waits 15 s. No answer: it asks again with a hint. After 3
silent tries it gives up and starts over. Press Enter to start each round,
Ctrl+C to quit.
"""

import stick

TIMEOUT = 15
TRIES = 3

# placeholder lines; the real wording comes later with the speaker
Q1 = "Pick a colour. Push LEFT for red, RIGHT for black."
Q2_PICK = "Red it is. Now pick a suit. LEFT for hearts, RIGHT for diamonds."
Q2_REMOVE = "Black it is. Remove one red suit. LEFT removes hearts, RIGHT removes diamonds."
HINT = "(Push the stick all the way to the left or to the right.)"


def ask(s, line):
    """Ask, wait for left/right. Returns 'left', 'right' or None after 3 silent tries."""
    for i in range(TRIES):
        print("\n>> " + line + ("  " + HINT if i else ""))
        ev = s.wait(("left", "right"), TIMEOUT)
        if ev:
            print("   got: %s" % ev.upper())
            return ev
        print("   (no answer in %d s)" % TIMEOUT)
    return None


def round_(s):
    a1 = ask(s, Q1)
    if a1 is None:
        return None, "no answer to Q1"
    if a1 == "left":
        a2 = ask(s, Q2_PICK)
        if a2 is None:
            return None, "no answer to Q2"
        return ("h" if a2 == "left" else "d"), "red, picked " + ("hearts" if a2 == "left" else "diamonds")
    a2 = ask(s, Q2_REMOVE)
    if a2 is None:
        return None, "no answer to Q2"
    return ("d" if a2 == "left" else "h"), "black, removed " + ("hearts" if a2 == "left" else "diamonds")


def main():
    s = stick.Stick()
    print(__doc__.split("Flow")[1].split("Each question")[0].join(["Flow", ""]))
    try:
        while True:
            input("\nEnter = start a round ")
            branch, why = round_(s)
            if branch is None:
                print("\n== %s: bye, back to waiting" % why)
            else:
                print("\n== %s  ->  branch %s (%s)"
                      % (why, branch.upper(), "hearts" if branch == "h" else "diamonds"))
    except (KeyboardInterrupt, EOFError):
        print("\nbye")


if __name__ == "__main__":
    main()
