#!/usr/bin/env python3
"""
Joystick test: find out which raw axis and sign each physical push gives.

  python joystick_test.py          # normal test
  python joystick_test.py --raw    # also print the raw values 5 times a second

SparkFun Qwiic Joystick (I2C 0x20), plugged into the Qwiic port on the Servo pHAT.
Raw values: horizontal and vertical about 0-1023, about 512 in the middle,
button 1 = up, 0 = pressed.

1. Hands off: it measures the middle for 1 second.
2. Push the stick all the way in one direction, then let it spring back.
   Each push prints ONE line, after the stick is back in the middle:
       push 3: H-   (horizontal went LOW)   peak H 4  V 515  | other axis moved 3
   Push each physical direction (left, right, up, down) 3 times, in that order,
   and tell me which code (H+ H- V+ V-) each one gave.
3. Button presses print their own line. Ctrl+C to quit.
"""

import sys
import time

PUSH = 250      # this far from the middle counts as a push (raw units, about half way)
BACK = 100      # this close to the middle on both axes = released, ready for the next push
RATE = 0.02     # s between reads (50 per second)


class SimJoystick:
    """For testing the script without the joystick: JOY_SIM=1 python joystick_test.py"""
    def __init__(self):
        seq = [(512, 512)] * 60
        for h, v in [(1023, 520), (3, 500), (515, 1020), (500, 2), (900, 700)]:
            seq += [(h, v)] * 10 + [(512, 512)] * 10
        self.seq, self.i = seq, 0
        self.connected = True

    def begin(self):
        pass

    def _now(self):
        s = self.seq[min(self.i, len(self.seq) - 1)]
        return s

    @property
    def horizontal(self):
        return self._now()[0]

    @property
    def vertical(self):
        h, v = self._now()
        self.i += 1
        if self.i > len(self.seq) + 5:
            raise KeyboardInterrupt
        return v

    @property
    def button(self):
        return 0 if 110 <= self.i < 115 else 1


def open_joystick():
    import os
    if os.environ.get("JOY_SIM") == "1":
        return SimJoystick()
    try:
        import qwiic_joystick
    except ImportError:
        sys.exit("qwiic_joystick is not installed in this venv.\n"
                 "  pip install sparkfun-qwiic-joystick")
    j = qwiic_joystick.QwiicJoystick()
    if not j.connected:
        sys.exit("Joystick not found at I2C 0x20. Check the Qwiic cable, then: i2cdetect -y 1")
    j.begin()
    return j


def read(j):
    return j.horizontal, j.vertical, j.button


def main():
    raw = "--raw" in sys.argv
    j = open_joystick()
    print("1. Hands off" + __doc__.split("1. Hands off")[1])
    input("\nHands OFF the stick, then press Enter... ")
    hs, vs = [], []
    for _ in range(50):
        h, v, _b = read(j)
        hs.append(h); vs.append(v)
        time.sleep(RATE)
    ch, cv = sum(hs) / len(hs), sum(vs) / len(vs)
    print("middle: H %.0f  V %.0f   (noise: H %d-%d, V %d-%d)" % (ch, cv, min(hs), max(hs), min(vs), max(vs)))
    print("Now push left, right, up, down, 3 times each. Ctrl+C to quit.\n")

    n = 0
    pushing = False
    peak = None          # (dev, code, h, v, other) of the biggest reading in this push
    last_b = 1
    last_raw = 0.0
    try:
        while True:
            h, v, b = read(j)
            dh, dv = h - ch, v - cv
            if raw and time.time() - last_raw > 0.2:
                print("  raw H %4d  V %4d  button %d" % (h, v, b))
                last_raw = time.time()
            if b != last_b:
                if b == 0:
                    print("button: pressed")
                last_b = b
            big = max(abs(dh), abs(dv))
            if not pushing and big > PUSH:
                pushing = True
                peak = None
            if pushing:
                if abs(dh) >= abs(dv):
                    code, dev, other = ("H+" if dh > 0 else "H-"), abs(dh), abs(dv)
                else:
                    code, dev, other = ("V+" if dv > 0 else "V-"), abs(dv), abs(dh)
                if peak is None or dev > peak[0]:
                    peak = (dev, code, h, v, other)
                if abs(dh) < BACK and abs(dv) < BACK:
                    n += 1
                    dev, code, ph, pv, other = peak
                    axis = "horizontal" if code[0] == "H" else "vertical"
                    print("push %d: %s   (%s went %s)   peak H %d  V %d  | other axis moved %d"
                          % (n, code, axis, "HIGH" if code[1] == "+" else "LOW", ph, pv, other))
                    pushing = False
            time.sleep(RATE)
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
