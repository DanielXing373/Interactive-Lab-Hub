#!/usr/bin/env python3
"""
Show test with sound: the two joystick choices pick the path, then the cards
do the three reveals, in step with the lines.

  python show_test.py

Between rounds it waits at home. Push the stick DOWN to start a round; after
the round it comes back and waits again.

Terminal commands while waiting (type, then Enter):
  go      start a round, same as pushing DOWN
  home    all cards back to the stack
  q       quit (goes home first, then all servos go limp)

A round:
  1. cards go home first if they are not there
  2. welcome, Q1; Q2 (red: pick a suit / black: remove a suit)
     - left / right only count after the question has finished playing
     - UP replays the question (any time during a question)
     - every accepted push beeps
     - 15 s without an answer: the hint plays; after 3 silent tries: bye
  3. the choice is said back; the fan (reveal 1) opens at the ^ in that line
  4. 2 s, reveal 2 line; the gimmick moves at its ^
  5. 2 s, reveal 3 line; the blanks move at its ^
  6. 3 s, thanks. The cards stay out 5 s more, then go home by themselves.

The stick PRESSED in and held for 3 s, any time in a round (the 5 s finale
too): reset now (sound stops, cards go home).
A motion that is already running finishes first, so keep holding.
DOWN does nothing during a round.

Ctrl+C stops at once (sound too); then type home (or q).
Uses the poses saved by poses.py and the sounds made by render_sounds.py.
"""

import select
import sys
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
RESET_HOLD = 3.0  # s holding the stick pressed in to reset
FINALE_HOLD = 5.0   # s the finished reveal stays out before going home by itself
TICK = 0.02

QUESTIONS = {     # question -> (line, hint line)
    "q1": ("q1", "q1_hint"),
    "q2_red": ("q2_red", "q2_red_hint"),
    "q2_black": ("q2_black", "q2_black_hint"),
}


class Reset(Exception):
    """DOWN was held long enough: abandon the round."""


class Show:
    def __init__(self):
        self.r = rig.Rig()
        self.p = poses.Poses(self.r)
        self.stick = stick.Stick()
        self.snd = sound.Sound()

    # ---- joystick, read all the time between motions ------------------
    def check(self):
        """Read the stick once. Returns a new push, if any; raises Reset
        once the stick has been held pressed in for RESET_HOLD."""
        ev = self.stick.poll()
        if self.stick.held("button") >= RESET_HOLD:
            raise Reset()
        return ev

    def sleep(self, secs):
        end = time.time() + secs
        while time.time() < end:
            self.check()
            time.sleep(TICK)

    def beep(self):
        self.snd.play(lines.BEEP)
        while self.snd.playing():          # let it finish, or the next line cuts it off
            self.check()
            time.sleep(TICK)

    def say(self, name, motion=None, ask=False):
        """Play a line. motion (a function) starts at the line's ^ cue, or after
        the line if it has none. With ask=True an UP push during the line
        returns 'up' at once (the caller replays). Other pushes are ignored."""
        print('   "%s"' % lines.text(name))
        self.snd.play(name)
        cue = self.snd.cue(name) if motion else None
        while self.snd.playing():
            if motion and cue is not None and self.snd.elapsed() >= cue:
                motion()
                motion = None
            ev = self.check()
            if ask and ev == "up":
                return "up"
            time.sleep(TICK)
        if motion:
            motion()
        return None

    def ask(self, q):
        """Play the question, then wait for left/right. None after TRIES silent
        tries. UP replays the question and restarts the 15 s."""
        line, hint = QUESTIONS[q]
        tries, name = 0, line
        while tries < TRIES:
            ev = self.say(name, ask=True)
            if ev != "up":
                end = time.time() + TIMEOUT
                while time.time() < end:
                    ev = self.check()
                    if ev in ("left", "right"):
                        self.beep()
                        print("   got: %s" % ev.upper())
                        return ev
                    if ev == "up":
                        break
                    time.sleep(TICK)
            if ev == "up":
                self.beep()
                print("   (replay)")
                name = line
                continue
            print("   (no answer in %d s)" % TIMEOUT)
            tries += 1
            name = hint
        return None

    # ---- cards ------------------------------------------------------
    def move(self, stage, what):
        print("\n== %s" % what)
        self.p.goto(stage)

    def go_home(self):
        if self.p.stage != "home":
            self.p.goto("home")

    # ---- one round ---------------------------------------------------
    def round(self):
        try:
            self._round()
        except Reset:
            self.snd.stop()
            print("\n== reset (stick pressed %d s): cards go home" % RESET_HOLD)
            self.snd.say(lines.BEEP)
            self.go_home()

    def _round(self):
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
        self.say("sum_" + path, motion=lambda: self.move("1", "reveal 1: fan"))
        self.sleep(PAUSE)
        self.say("r2_" + path, motion=lambda: self.move("2a", "reveal 2: gimmick out and flip"))
        self.sleep(PAUSE)
        self.say("r3_" + path, motion=lambda: self.move("3a", "reveal 3: blanks spread and flip"))
        self.sleep(THANKS_AFTER)
        self.say("thanks")
        print("\n== finale: cards stay out %d s, then go home (hold the stick pressed to go now)" % FINALE_HOLD)
        self.sleep(FINALE_HOLD)
        print("\n== going home")
        self.go_home()

    # ---- waiting between rounds -------------------------------------
    def typed(self):
        """A line typed in the terminal, or None if nothing is waiting.
        (End of input counts as 'q'.)"""
        if not select.select([sys.stdin], [], [], 0)[0]:
            return None
        line = sys.stdin.readline()
        return line.strip().lower() if line else "q"

    def wait_start(self):
        """Wait at home for a DOWN push, or a typed command.
        Returns 'go', 'home', 'q' or other typed text."""
        print("\n== waiting (%s): push the stick DOWN to start, or type go / home / q"
              % self.p.name(self.p.stage).split(" ")[0])
        while True:
            if self.stick.poll() == "down":
                self.snd.say(lines.BEEP)
                print("   DOWN: start")
                return "go"
            line = self.typed()
            if line is not None:
                return line
            time.sleep(TICK)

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
                line = show.wait_start()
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
                print("\n  stopped. Servos still hold. Type home, go or q.")
        show.go_home()
    except EOFError:
        print()
    finally:
        show.close()
        print("Released all.")


if __name__ == "__main__":
    main()
