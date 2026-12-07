"""
Joystick input for the show: turns raw readings into single pushes.

SparkFun Qwiic Joystick (I2C 0x20) on the Servo pHAT's Qwiic port.
The stick is mounted turned on the cardboard, so the raw axes are swapped.
Measured with joystick_test.py (seen from the audience):
    left  -> vertical LOW      right -> vertical HIGH
    up    -> horizontal HIGH   down  -> horizontal LOW
All 12 test pushes went to full scale (0 / 1023) with the other axis moving <= 11.

One push = one event: the stick has to come back to the middle before the
next push counts. Holding it out does nothing more.

Run any script with JOY_SIM=1 to type the pushes instead (l r u d b + Enter).
"""

import os
import sys
import time

MAP = {"V-": "left", "V+": "right", "H+": "up", "H-": "down"}
MIDDLE = 512     # raw middle (measured: H ~509, V ~514)
PUSH = 400       # this far from the middle = a push (full push reaches ~512, so ~80% of
                 # the travel; was 250 = half way, too easy to trigger by accident)
BACK = 100       # both axes this close to the middle = released
RATE = 0.02      # s between reads


class Stick:
    def __init__(self):
        self.sim = os.environ.get("JOY_SIM") == "1"
        self.j = None
        if not self.sim:
            try:
                import qwiic_joystick
            except ImportError:
                sys.exit("qwiic_joystick is not installed: pip install sparkfun-qwiic-joystick")
            self.j = qwiic_joystick.QwiicJoystick()
            if not self.j.connected:
                sys.exit("Joystick not found at I2C 0x20. Check the Qwiic cable, then: i2cdetect -y 1")
            self.j.begin()
        self.armed = False       # True once the stick has been seen in the middle
        self.pushed = None       # direction of the push in progress
        self.since = 0.0         # when that push started
        self.last_b = 1
        self.b_since = 0.0       # when the button went down

    def poll(self):
        """Read once. Returns 'left' / 'right' / 'up' / 'down' / 'button' at the
        moment a push starts (or the button goes down), else None."""
        if self.sim:
            return None
        h, v, b = self.j.horizontal, self.j.vertical, self.j.button
        ev = None
        if b != self.last_b:
            self.last_b = b
            if b == 0:
                ev = "button"
                self.b_since = time.time()
        dh, dv = h - MIDDLE, v - MIDDLE
        if abs(dh) < BACK and abs(dv) < BACK:
            self.armed = True
            self.pushed = None
        elif self.armed and self.pushed is None and max(abs(dh), abs(dv)) > PUSH:
            code = ("H+" if dh > 0 else "H-") if abs(dh) >= abs(dv) else ("V+" if dv > 0 else "V-")
            self.pushed = MAP[code]
            self.since = time.time()
            self.armed = False
            ev = ev or self.pushed
        return ev

    def held(self, direction):
        """Seconds the stick has been held out in this direction, or the button
        held in for direction 'button' (0 if not). Only as fresh as the last poll()."""
        if direction == "button":
            return time.time() - self.b_since if self.last_b == 0 else 0.0
        return time.time() - self.since if self.pushed == direction else 0.0

    def flush(self):
        """Forget anything pushed so far: the next push must start from the middle."""
        self.armed = False
        self.pushed = None

    def wait(self, wanted, timeout=None):
        """Wait for one of the wanted events. Returns it, or None on timeout.
        Other directions are ignored."""
        if self.sim:
            return self._sim_wait(wanted, timeout)
        self.flush()
        end = None if timeout is None else time.time() + timeout
        while end is None or time.time() < end:
            ev = self.poll()
            if ev in wanted:
                return ev
            time.sleep(RATE)
        return None

    def _sim_wait(self, wanted, timeout):
        keys = {"l": "left", "r": "right", "u": "up", "d": "down", "b": "button", "": None}
        while True:
            k = input("  [sim] push (l r u d b, Enter = let it time out): ").strip().lower()
            if k not in keys:
                continue
            ev = keys[k]
            if ev is None:
                return None
            if ev in wanted:
                return ev
            print("  [sim] %s ignored here" % ev)
