#!/usr/bin/env python3
"""
Show test with sound: the two joystick choices pick the path, then the cards
do the three reveals, each line spoken before its motion.
Home and quitting are typed in the terminal.

  python show_test.py

Terminal commands (type, then Enter):
  go      start a round (welcome, Q1, Q2, the three reveals, thanks)
  home    all cards back to the stack
  q       quit (goes home first, then all servos go limp)

A round:
  1. cards go home first if they are not there
  2. welcome, Q1; Q2 (red: pick a suit / black: remove a suit)
     - a push only counts after the question has finished playing
     - every accepted push beeps
     - 15 s without an answer: the hint plays; after 3 silent tries: bye
  3. the choice is said back, then reveal 1 (fan)
  4. 2 s, reveal 2 line, gimmick out + flip
  5. 2 s, reveal 3 line, blanks spread + flip
  6. 3 s, thanks. The cards stay out until you type home.

Ctrl+C stops at once (sound too); then type home (or q).
Uses the poses saved by poses.py and the sounds made by render_sounds.py.
"""

import time
import rig
import poses
import stick
import sound
import lines

TIMEOUT = 15      # s to answer, counted from the end of the question
TRIES = 3         # silent tries before giving up
PAUSE = 2.0       # s between reveals
THANKS_AFTER = 3.0

QUESTIONS = {     # question -> (line, hint line)
    "q1": ("q1", "q1_hint"),
    "q2_red": ("q2_red", "q2_red_hint"),
    "q2_black": ("q2_black", "q2_black_hint"),
}


class Show:
    def __init__(self):
        self.r = rig.Rig()
        self.p = poses.Poses(self.r)
        self.stick = stick.Stick()
        self.snd = sound.Sound()

    def say(self, name):
        print('   "%s"' % lines.text(name))
        self.snd.say(name)

    def ask(self, q):
        """Play the question, then wait for left/right. None after TRIES silent tries."""
        line, hint = QUESTIONS[q]
        for i in range(TRIES):
            self.say(line if i == 0 else hint)
            ev = self.stick.wait(("left", "right"), TIMEOUT)   # pushes during the line don't count
            if ev:
                self.snd.say(lines.BEEP)          # let it finish, or the next line cuts it off
                print("   got: %s" % ev.upper())
                return ev
            print("   (no answer in %d s)" % TIMEOUT)
        return None

    def go_home(self):
        if self.p.stage != "home":
            self.p.goto("home")

    def round(self):
        self.go_home()
        self.say("welcome")
        a1 = self.ask("q1")
        if a1 is None:
            self.say("bye")
            return
        a2 = self.ask("q2_red" if a1 == "left" else "q2_black")
        if a2 is None:
            self.say("bye")
            return
        path = lines.path_of(a1, a2)
        self.p.branch = lines.branch_of(path)
        print("\n== path %s -> branch %s" % (path, self.p.branch.upper()))
        self.say("sum_" + path)
        print("\n== reveal 1: fan")
        self.p.goto("1")
        time.sleep(PAUSE)
        print("\n== reveal 2: gimmick out and flip")
        self.say("r2_" + path)
        self.p.goto("2a")
        time.sleep(PAUSE)
        print("\n== reveal 3: blanks spread and flip")
        self.say("r3_" + path)
        self.p.goto("3a")
        time.sleep(THANKS_AFTER)
        self.say("thanks")
        print("\n== done. Type home when you have looked.")

    def close(self):
        self.snd.stop()
        self.r.release_all()
        self.r.close()


def main():
    show = Show()
    print(__doc__.split("Terminal commands")[1].join(["Terminal commands", ""]))
    print("speaker: %s" % (show.snd.dev or "default (no USB card found!)"))
    try:
        input("All servos go to the stack pose, one at a time. Hands clear, then Enter... ")
        show.p.goto("home")
        while True:
            try:
                line = input("\nshow (%s)> " % show.p.name(show.p.stage).split(" ")[0]).strip().lower()
                if line == "q":
                    break
                if line == "home":
                    show.p.goto("home")
                elif line == "go":
                    show.round()
                elif line:
                    print("  type go, home or q")
            except KeyboardInterrupt:
                show.snd.stop()
                print("\n  stopped. Servos still hold. Type home (or q).")
        show.go_home()
    except EOFError:
        print()
    finally:
        show.close()
        print("Released all.")


if __name__ == "__main__":
    main()
