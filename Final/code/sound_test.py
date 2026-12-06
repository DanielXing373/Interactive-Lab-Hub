#!/usr/bin/env python3
"""
Listen to every line on the USB speaker and judge speed and loudness.

  python sound_test.py

Commands (type, then Enter):
  N        play line number N (see the list)
  all      play every line in order, 1 s apart
  b        the beep
  l        list the lines again
  q        quit

Too quiet: alsamixer (F6 picks the USB card), turn it up, Esc.
Too fast / slow: python render_sounds.py --slow 1.5   (bigger = slower)
"""

import time
import lines
import sound


def show(names):
    for i, n in enumerate(names, 1):
        print("  %2d %-14s %s" % (i, n, lines.LINES[n]))


def main():
    s = sound.Sound()
    print("speaker: %s" % (s.dev or "default (no USB card found!)"))
    names = list(lines.LINES)
    print(__doc__.split("Commands")[1].join(["Commands", ""]))
    show(names)
    try:
        while True:
            c = input("\nsound> ").strip().lower()
            if c == "q":
                break
            if c == "l":
                show(names)
            elif c == "b":
                s.say(lines.BEEP)
            elif c == "all":
                for n in names:
                    print("  %s" % lines.LINES[n])
                    s.say(n)
                    time.sleep(1)
            elif c.isdigit() and 1 <= int(c) <= len(names):
                n = names[int(c) - 1]
                print("  %s" % lines.LINES[n])
                s.say(n)
            elif c:
                print("  type a number, all, b, l or q")
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        s.stop()


if __name__ == "__main__":
    main()
