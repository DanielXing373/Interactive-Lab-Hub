#!/usr/bin/env python3
"""
Show test with sound: the two joystick choices pick the path, then the cards
do the three reveals, in step with the lines.

  python show_test.py          by hand over SSH (asks for Enter first)
  python show_test.py --auto   on its own at boot (bwave.service): no Enter,
                               no typing; two beeps when the cards are home

Between rounds it waits at home. Push the stick DOWN, or press it in and let
go, to start a round; after the round it comes back and waits again.
Waiting at home, the stick pressed in and held for 10 s: two beeps, cards go
home, servos go limp and (with --auto) the Pi shuts down. Unplug it once the
green light has stopped blinking.

Terminal commands while waiting (type, then Enter; not with --auto):
  go      start a round, same as DOWN / pressing the stick
  home    all cards back to the stack
  q       quit (goes home first, then all servos go limp)

A round:
  1. cards go home first if they are not there
  2. welcome, Q1; Q2 (red: pick a suit / black: remove a suit)
     - left / right count from the ^ in the question (just before "Push left
       for ..."), ANSWER_EARLY s early; an answer stops the question at once.
       A stick already held left / right when answers open counts too.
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
The press that started the round never counts as a reset, however long it is
held: the stick has to be let go and pressed again.
DOWN and short presses do nothing during a round.

Ctrl+C stops at once (sound too); then type home (or q).
Uses the poses saved by poses.py and the sounds made by render_sounds.py.
"""

import select
import signal
import subprocess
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
ANSWER_EARLY = 0.2  # s before a question's ^ that left / right start to count. The ^ sits
                    # after a "|" pause (0.25 s), so 0.2 s opens inside that silence: right
                    # after the sentence before it, never in the middle of a word
SHUTDOWN_HOLD = 10.0  # s holding the stick pressed in, at home, to power off. Much longer
                      # than the 3 s reset, so nobody does it by accident while playing
USB_WAIT = 30         # s to wait at boot for the USB speaker to show up
TICK = 0.02

QUESTIONS = {     # question -> (line, hint line)
    "q1": ("q1", "q1_hint"),
    "q2_red": ("q2_red", "q2_red_hint"),
    "q2_black": ("q2_black", "q2_black_hint"),
}


class Reset(Exception):
    """The stick was held pressed in long enough: abandon the round."""


class Show:
    def __init__(self, auto=False):
        self.auto = auto          # started at boot: no terminal to type in
        self.r = rig.Rig()
        self.p = poses.Poses(self.r)
        self.stick = stick.Stick()
        self.snd = sound.Sound()
        self.start_press = None   # b_since of the press that started the round

    # ---- joystick, read all the time between motions ------------------
    def check(self):
        """Read the stick once. Returns a new push, if any; raises Reset
        once the stick has been held pressed in for RESET_HOLD (not the
        press that started the round)."""
        ev = self.stick.poll()
        if (self.stick.held("button") >= RESET_HOLD
                and self.stick.b_since != self.start_press):
            raise Reset()
        return ev

    def holding(self, since):
        """'left' / 'right' if the stick is being held out that way now, by a push
        that started after `since` (so a stick still held from the last answer
        does not answer the next question by itself)."""
        if self.stick.pushed in ("left", "right") and self.stick.since >= since:
            return self.stick.pushed
        return None

    def sleep(self, secs):
        end = time.time() + secs
        while time.time() < end:
            self.check()
            time.sleep(TICK)

    def two_beeps(self):
        self.snd.say(lines.BEEP)
        time.sleep(0.15)
        self.snd.say(lines.BEEP)

    def wait_speaker(self):
        """At boot the USB speaker can show up a little after this starts."""
        end = time.time() + USB_WAIT
        while not self.snd.dev and not self.snd.dry and time.time() < end:
            time.sleep(1)
            self.snd.dev = sound.find_usb()
        print("speaker: %s" % (self.snd.dev or "default (no USB card found!)"))

    def beep(self):
        self.snd.play(lines.BEEP)
        while self.snd.playing():          # let it finish, or the next line cuts it off
            self.check()
            time.sleep(TICK)

    def say(self, name, motion=None, ask=False):
        """Play a line. motion (a function) starts at the line's ^ cue, or after
        the line if it has none.
        With ask=True (a question): UP returns 'up' at once (the caller replays);
        from ANSWER_EARLY s before the ^ on, left / right return at once too
        (and a stick already held out counts). Without a ^ only UP counts."""
        print('   "%s"' % lines.text(name))
        self.snd.play(name)
        began = time.time()
        cue = self.snd.cue(name) if (motion or ask) else None
        opened = False
        while self.snd.playing():
            at = self.snd.elapsed()
            if motion and cue is not None and at >= cue:
                motion()
                motion = None
            ev = self.check()
            if ask and ev == "up":
                return "up"
            if ask and cue is not None and not opened and at >= cue - ANSWER_EARLY:
                opened = True
                print("   (answers open)")
                ev = ev if ev in ("left", "right") else self.holding(began)
            if opened and ev in ("left", "right"):
                return ev
            time.sleep(TICK)
        if motion:
            motion()
        return None

    def ask(self, q):
        """Play the question and wait for left/right (from the ^ in the line,
        then 15 s after it). None after TRIES silent tries. UP replays the
        question and restarts the 15 s."""
        line, hint = QUESTIONS[q]
        tries, name = 0, line
        while tries < TRIES:
            began = time.time()
            ev = self.say(name, ask=True) or self.holding(began)
            if ev in ("left", "right"):
                self.beep()                    # also cuts the question short
                print("   got: %s" % ev.upper())
                return ev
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
        (End of input counts as 'q'.) Always None with --auto."""
        if self.auto:
            return None
        if not select.select([sys.stdin], [], [], 0)[0]:
            return None
        line = sys.stdin.readline()
        return line.strip().lower() if line else "q"

    def wait_start(self):
        """Wait at home for a DOWN push, a press (starts when let go), or a
        typed command. Returns 'go', 'off' (held SHUTDOWN_HOLD s), 'home',
        'q' or other typed text."""
        print("\n== waiting (%s): push the stick DOWN or press it to start, "
              "hold it pressed %d s to power off%s"
              % (self.p.name(self.p.stage).split(" ")[0], SHUTDOWN_HOLD,
                 "" if self.auto else ", or type go / home / q"))
        self.start_press = None
        pressed = None                         # b_since of a press not let go yet
        while True:
            ev = self.stick.poll()
            if ev == "down":
                self.snd.say(lines.BEEP)
                print("   DOWN: start")
                return "go"
            if ev == "button":
                pressed = self.stick.b_since
            if pressed is not None:
                if self.stick.last_b != 0:     # let go: start
                    self.start_press = pressed
                    self.snd.say(lines.BEEP)
                    print("   pressed: start")
                    return "go"
                if time.time() - pressed >= SHUTDOWN_HOLD:
                    print("   held %d s: power off" % SHUTDOWN_HOLD)
                    return "off"
            line = self.typed()
            if line is not None:
                return line
            time.sleep(TICK)

    def close(self):
        self.snd.stop()
        self.r.release_all()
        self.r.close()


def _stopped(signum, frame):
    """systemctl stop (or the system shutting down) sends SIGTERM."""
    raise SystemExit("stopped by SIGTERM")


def main():
    auto = "--auto" in sys.argv[1:]
    show = Show(auto)
    signal.signal(signal.SIGTERM, _stopped)
    off = False
    if not auto:
        print(__doc__.split("Terminal commands")[1].join(["Terminal commands", ""]))
    show.wait_speaker()
    try:
        if auto:
            print("All servos go to the stack pose, one at a time.")
        else:
            input("All servos go to the stack pose, one at a time. Hands clear, then Enter... ")
        show.p.goto("home")
        if auto:
            show.two_beeps()                   # ready
        while True:
            try:
                line = show.wait_start()
                if line == "q":
                    break
                if line == "off":
                    if auto:
                        off = True
                        break
                    print("  (power off only with --auto; type q to quit)")
                    continue
                if line == "home":
                    show.p.goto("home")
                elif line == "go":
                    show.round()
                elif line:
                    print("  type go, home or q")
            except KeyboardInterrupt:
                show.snd.stop()
                print("\n  stopped. Servos still hold. Type home, go or q.")
        if off:
            show.two_beeps()
        show.go_home()
    except EOFError:
        print()
    except SystemExit:
        print("\n== stopped: cards go home, then servos go limp")
        show.snd.stop()
        show.p.goto("home")            # from wherever the servos are now
        raise
    finally:
        show.close()
        print("Released all.")
    if off:
        print("Shutting down. Unplug once the green light stops blinking.")
        subprocess.run(["sudo", "-n", "shutdown", "-h", "now"])


if __name__ == "__main__":
    main()
