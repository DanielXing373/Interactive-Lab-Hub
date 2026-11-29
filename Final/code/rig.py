"""
Shared servo helpers for the B'Wave rig.

Hardware: SparkFun Pi Servo pHAT (PCA9685, fixed I2C address 0x40), 50 Hz.
Everything is done in pulse width (microseconds) so the 270-degree MS24 and
the 180-degree MG90S use the same code.

Safety rules baked in (same habits as Lab 4):
  * only one servo moves at a time;
  * moves crawl in small steps instead of jumping;
  * every pulse is clamped to the channel's limits.

Run any script with RIG_DRY=1 (or --dry) to try it without hardware.
"""

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CAL_FILE = os.path.join(HERE, "calibration.json")   # saved poses (commit this)
STATE_FILE = os.path.join(HERE, ".last_pulse.json")  # last pulse sent (scratch)

# channel -> (label, kind). Arm 0 = front card (tallest column), arm 2 = gimmick.
# Every other pair of headers is left empty so the plugs fit side by side.
SERVOS = {
    0: ("S0 swing, arm 0 (front)", "swing"),
    1: ("S1 swing, arm 1", "swing"),
    3: ("S2 swing, arm 2 (gimmick)", "swing"),
    4: ("S3 swing, arm 3 (back)", "swing"),
    6: ("F0 flip,  arm 0 (front)", "flip"),
    7: ("F1 flip,  arm 1", "flip"),
    9: ("F2 flip,  arm 2 (gimmick)", "flip"),
    10: ("F3 flip,  arm 3 (back)", "flip"),
}

KINDS = {
    # MS24-F: 500-2500 us = 270 deg  -> 0.135 deg/us
    "swing": {"min_us": 500, "max_us": 2500, "deg_per_us": 270 / 2000},
    # MG90S: roughly 500-2500 us = 180 deg -> 0.09 deg/us (to be checked)
    "flip": {"min_us": 500, "max_us": 2500, "deg_per_us": 180 / 2000},
}

# Default "home" before anything is calibrated:
#   swing: 1500 us = middle of 270 deg, so the arm can go both ways (Heart left / Diamond right)
#   flip:  550 us = near one end, so the card can turn ~180 deg toward the other end
HOME_US = {"swing": 1500, "flip": 550}
STEP_US = 5          # one PCA9685 tick at 50 Hz is ~4.9 us
STEP_DELAY = 0.015   # s per step -> 1000 us takes ~3 s
PERIOD_US = 20000    # 50 Hz


def _load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
    os.replace(tmp, path)


def kind(ch):
    return KINDS[SERVOS[ch][1]]


def label(ch):
    return SERVOS[ch][0]


def us_to_deg(ch, us_from_home):
    return us_from_home * kind(ch)["deg_per_us"]


def deg_to_us(ch, deg):
    return deg / kind(ch)["deg_per_us"]


def parse_channels(args):
    """'0 1 5' or '0-3' or 'swing' / 'flip' / 'all' -> list of channels."""
    if not args or args == ["all"]:
        return sorted(SERVOS)
    out = []
    for a in args:
        if a in ("swing", "flip"):
            out += [c for c in sorted(SERVOS) if SERVOS[c][1] == a]
        elif "-" in a:
            lo, hi = a.split("-")
            out += list(range(int(lo), int(hi) + 1))
        else:
            out.append(int(a))
    for c in out:
        if c not in SERVOS:
            sys.exit("unknown channel %d (used: %s)" % (c, " ".join(map(str, sorted(SERVOS)))))
    return out


class Rig:
    def __init__(self, dry=None):
        if dry is None:
            dry = os.environ.get("RIG_DRY") == "1" or "--dry" in sys.argv
        self.dry = dry
        self.pca = None
        if not dry:
            import board
            import busio
            from adafruit_pca9685 import PCA9685
            self.pca = PCA9685(busio.I2C(board.SCL, board.SDA), address=0x40)
            self.pca.frequency = 50
        self.cal = _load(CAL_FILE)
        self.pos = {int(k): v for k, v in _load(STATE_FILE).items()}
        self.live = set()   # channels we have sent a pulse to in this run

    # ---- poses -------------------------------------------------------
    def pose(self, ch, name="home"):
        """Saved pulse for a named pose; home falls back to HOME_US."""
        v = self.cal.get(str(ch), {}).get(name)
        if v is None and name == "home":
            return HOME_US[SERVOS[ch][1]]
        return v

    def save_pose(self, ch, name, us):
        self.cal.setdefault(str(ch), {})[name] = int(us)
        _save(CAL_FILE, self.cal)

    # ---- low level ---------------------------------------------------
    def clamp(self, ch, us):
        k = kind(ch)
        return max(k["min_us"], min(k["max_us"], int(round(us))))

    def write(self, ch, us):
        us = self.clamp(ch, us)
        if self.pca is not None:
            self.pca.channels[ch].duty_cycle = int(round(us * 0xFFFF / PERIOD_US))
        self.pos[ch] = us
        self.live.add(ch)
        return us

    def release(self, ch, quiet=False):
        """Stop sending pulses: the servo goes limp (no holding torque)."""
        if self.pca is not None:
            self.pca.channels[ch].duty_cycle = 0
        self.live.discard(ch)
        if self.dry and not quiet:
            print("  [dry] ch%d released" % ch)

    def release_all(self):
        for ch in SERVOS:
            self.release(ch, quiet=True)
        if self.dry:
            print("  [dry] all released")
        self._save_state()

    def _save_state(self):
        _save(STATE_FILE, {str(k): v for k, v in self.pos.items()})

    # ---- moves -------------------------------------------------------
    def move(self, ch, target_us, step=STEP_US, delay=STEP_DELAY, quiet=False):
        """Crawl one servo to target. The first move of a run starts from the
        last pulse saved on disk (servos usually stay where they were left);
        if there is none, the servo jumps, so keep hands clear."""
        target_us = self.clamp(ch, target_us)
        start = self.pos.get(ch)
        if start is None:
            if not quiet:
                print("  ch%d: no saved position, jumping to %d us" % (ch, target_us))
            self.write(ch, target_us)
        else:
            cur = start
            while cur != target_us:
                cur = min(cur + step, target_us) if target_us > cur else max(cur - step, target_us)
                self.write(ch, cur)
                if not self.dry:
                    time.sleep(delay)
        if self.dry and not quiet:
            print("  [dry] ch%d -> %d us" % (ch, target_us))
        self._save_state()
        return target_us

    def go(self, ch, name="home", **kw):
        us = self.pose(ch, name)
        if us is None:
            print("  ch%d has no '%s' pose saved yet" % (ch, name))
            return None
        return self.move(ch, us, **kw)

    def close(self):
        self._save_state()
        if self.pca is not None:
            self.pca.deinit()
