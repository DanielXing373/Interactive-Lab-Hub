#!/usr/bin/env python3
"""
Pose tester: step through the show poses of one branch with ALL servos
holding, and fine-tune any servo in place. Saves into calibration.json.

  python poses.py

Stages (branch h = hearts = counter-clockwise, d = diamonds = clockwise,
both as seen by the audience facing the cards):
  home  stack: every arm and card at home
  1     reveal 1: small fan, the gimmick corner peeks out
  2a    gimmick card swings out (the others stay as in 1)
  2b    gimmick card flips
  3a    the 3 blanks spread
  3b    the 3 blanks flip

Commands:
  h / d               switch branch (goes to home first)
  home 1 2a 2b 3a 3b  go to that stage of the current branch
  n / p               next / previous stage
  a0..a3              select swing of arm 0-3 (0 = front card)
  f0..f3              select flip of arm 0-3
  + - / ++ --         nudge the selected servo by 5 / 50 us
                      swing: + = counter-clockwise; flip: + = toward the back
  fan N               stage 1 only: even fan, N deg between cards (default 3.5)
  speed N             a 180 deg flip takes N seconds (default 1.0, saved)
  link                flips together / one at a time (toggle, starts: together)
  oneway              swing one-way approach on / off (toggle, starts: on)
  combo2              2a in one motion (gimmick out + flip) or old 2a/2b (toggle, starts: on)
  flipat2 N           2a: gimmick starts flipping when its swing is N of the way, 0-1
                      (default 1.0 = after it stops; saved)
  dodge N             2a: arm 3 steps N deg out of the gimmick's way before it flips and
                      stays there until 3a (hearts: clockwise, diamonds: counter-clockwise;
                      default 20, 0 = off, up to 45; saved)
  combo               3a in one motion (blanks spread + flip) or old 3a/3b (toggle, starts: on)
  seq                 3a: blanks flip one by one (front to back) or all together
                      (toggle, starts: one by one)
  flipat N            3a, together only: cards start flipping when the spread is N of
                      the way, 0-1 (default 1.0 = after every arm has stopped; saved)
  s                   save the servos you nudged in this stage
  r                   forget this stage's saved swing values (back to defaults)
  again               go home, then back to this stage (repeatability check)
  show                print all positions
  dir                 redo the direction check
  q                   quit (all servos go limp)
"""

import time
import rig

GIMMICK = 2                       # arm 2 = 3rd card from the front
STAGES = ["home", "1", "2a", "2b", "3a", "3b"]

# Hearts defaults: degrees from home, + = counter-clockwise seen by the audience.
# Diamonds use the same numbers mirrored. A string means "same as that stage".
SWING = {
    "1":  [-5.25, -1.75, 1.75, 5.25],
    "2a": ["1", "1", 40, "1"],
    "2b": ["2a", "2a", "2a", "2a"],
    # 3a: arm 0 stays far out, arm 1 closes up toward it (-18 keeps ~14 mm between
    # the flipping cards in the CAD model; -16 was the old tested value), arm 3 stays
    # at home (it hits the bracket at +12 and at -8), leaving a gap before the gimmick
    "3a": [-44, -18, "2b", 0],
    "3b": ["3a", "3a", "3a", "3a"],
}
# Which arms have their card flipped to the back in each stage.
FLIPPED = {"home": [], "1": [], "2a": [], "2b": [GIMMICK], "3a": [GIMMICK],
           "3b": [0, 1, 2, 3]}

SWING_LIMIT_DEG = 70              # never further than this from home
SWING_DELAY = 0.03                # slower than default for big swings
FLIP_SECONDS = 1.0                # time for a 180 deg flip (change with: speed N)
FLIP_DELAY = 0.01                 # s per step while flipping
# One-way approach for swings: every swing move ends going UP in us (from the
# lower side). If it has to come down, it goes OVERSHOOT_US further first, then
# back up. Takes out gear backlash, so a pose lands the same way every time.
OVERSHOOT_US = 25                 # 5 PCA9685 ticks, about 3.4 deg
SIGN_KEY = "_swing_plus_us_is_ccw"
SPEED_KEY = "_flip_seconds"
FLIPAT_KEY = "_3a_flip_at"
FLIPAT2_KEY = "_2a_flip_at"
# 2a: the gimmick flips early, while it is still over arm 3, so arm 3 steps aside
# first (away from the gimmick) and stays there until 3a. Arm 1 does not move (a
# second arm moving would draw the eye); flip_at2 is kept late enough to clear it.
# Hearts degrees like SWING: hearts dodges clockwise (-), diamonds mirrored (+).
DODGE = {3: ("_2a_dodge_deg", 20)}   # arm: (cal key, default)
BLANKS = [a for a in range(4) if a != GIMMICK]
SWING_STAGGER = 0.08              # s between the three blank arms starting (eases the current surge)
SEQ_ORDER = [0, 1, 3]             # 3a one by one: blanks flip front to back
SEQ_GAP = 0.3                     # s pause between two blanks flipping

SW = sorted(c for c in rig.SERVOS if rig.SERVOS[c][1] == "swing")   # arm 0..3
FL = sorted(c for c in rig.SERVOS if rig.SERVOS[c][1] == "flip")


def yes(msg):
    while True:
        a = input(msg).strip().lower()
        if a in ("y", "n"):
            return a == "y"


class Poses:
    def __init__(self, r):
        self.r = r
        self.branch = "h"
        self.stage = None
        self.sel = None
        self.touched = set()
        self.flip_seconds = r.cal.get(SPEED_KEY, FLIP_SECONDS)
        self.link = True              # flips move together
        self.combo = True             # 3a: blanks spread and flip in one motion
        self.seq3 = True              # 3a: blanks flip one by one after the spread
        self.flip_at = r.cal.get(FLIPAT_KEY, 1.0)
        self.combo2 = True            # 2a: gimmick swings out and flips in one motion
        self.flip_at2 = r.cal.get(FLIPAT2_KEY, 1.0)
        self.dodge = {a: r.cal.get(k, d) for a, (k, d) in DODGE.items()}
        self.one_way = True           # swings use the one-way approach

    def flip_kw(self):
        """step size so that 2000 us (180 deg) takes flip_seconds."""
        steps = max(1, self.flip_seconds / FLIP_DELAY)
        return {"step": max(rig.STEP_US, int(round(2000 / steps))), "delay": FLIP_DELAY}

    # ---- targets ----------------------------------------------------
    def sign(self):
        return 1 if self.r.cal.get(SIGN_KEY, True) else -1

    def key(self, stage):
        return "home" if stage == "home" else self.branch + stage

    def swing_limit(self, ch, us):
        home = self.r.pose(ch, "home")
        lim = rig.deg_to_us(ch, SWING_LIMIT_DEG)
        return int(round(max(home - lim, min(home + lim, us))))

    def swing_target(self, arm, stage):
        ch = SW[arm]
        home = self.r.pose(ch, "home")
        if stage == "home":
            return home
        saved = self.r.cal.get(str(ch), {}).get(self.key(stage))
        if saved is not None:
            return saved
        if stage == "2a" and self.dodge.get(arm):
            return self.dodge_target(arm, self.swing_target(arm, "1"))
        spec = SWING[stage][arm]
        if isinstance(spec, str):
            return self.swing_target(arm, spec)
        deg = spec if self.branch == "h" else -spec
        return self.swing_limit(ch, home + self.sign() * rig.deg_to_us(ch, deg))

    def dodge_target(self, arm, us):
        """2a pose of a dodging arm: its stage-1 pose, moved away from the gimmick."""
        ch = SW[arm]
        deg = -self.dodge[arm] if self.branch == "h" else self.dodge[arm]
        return self.swing_limit(ch, us + self.sign() * rig.deg_to_us(ch, deg))

    def flip_back(self, ch):
        v = self.r.pose(ch, "back")
        if v is None:
            v = self.r.clamp(ch, self.r.pose(ch, "home") + rig.deg_to_us(ch, 180))
        return v

    def flip_target(self, arm, stage):
        ch = FL[arm]
        return self.flip_back(ch) if arm in self.flipped(stage) else self.r.pose(ch, "home")

    def flipped(self, stage):
        if stage == "3a" and self.combo:
            return [0, 1, 2, 3]
        if stage == "2a" and self.combo2:
            return [GIMMICK]
        return FLIPPED[stage]

    # ---- moving -----------------------------------------------------
    def _move(self, ch, target, **kw):
        r = self.r
        if ch not in r.live and ch in r.pos:
            r.write(ch, r.pos[ch])          # start holding where it was left
        if ch in SW and self.one_way:
            cur = r.pos.get(ch)
            if cur is None or cur > target:
                r.move(ch, target - OVERSHOOT_US, quiet=True, **kw)
        r.move(ch, target, quiet=True, **kw)

    def _move_together(self, targets):
        """Flip servos only: all start and arrive together, at flip speed."""
        r = self.r
        targets = {c: r.clamp(c, t) for c, t in targets.items()}
        start = {}
        for c, t in targets.items():
            if c in r.pos:
                start[c] = r.pos[c]
                if c not in r.live:
                    r.write(c, r.pos[c])
            else:
                r.write(c, t)               # unknown position: jump
        moving = {c: t for c, t in targets.items() if c in start and start[c] != t}
        if not moving:
            r._save_state()
            return
        span = max(abs(t - start[c]) for c, t in moving.items())
        n = max(1, int(round(self.flip_seconds * span / 2000 / FLIP_DELAY)))
        for k in range(1, n + 1):
            for c, t in moving.items():
                r.write(c, start[c] + (t - start[c]) * k / n)
            if not r.dry:
                time.sleep(FLIP_DELAY)
        r._save_state()

    def _combined(self, swing_t, flip_t, flip_at):
        """Swings (staggered starts) and flips on one timeline. A card starts
        flipping once its own arm and the whole spread are flip_at of the way.
        Swings still end with the one-way approach."""
        r = self.r
        dt = FLIP_DELAY
        for c in list(swing_t) + list(flip_t):
            if c not in r.pos:
                r.move(c, (swing_t.get(c) or flip_t.get(c)), quiet=True)   # unknown: jump
            elif c not in r.live:
                r.write(c, r.pos[c])
        plan = {}                      # ch -> (start_us, end_us, t_start, t_len)
        for i, (c, t) in enumerate(swing_t.items()):
            a, b = r.pos[c], t
            if self.one_way and b < a:
                b = t - OVERSHOOT_US
            length = abs(b - a) / rig.STEP_US * SWING_DELAY
            plan[c] = (a, b, i * SWING_STAGGER, length)
        t_all = max([s0 + l for _, _, s0, l in plan.values()] or [0.0])
        for c, t in flip_t.items():
            # wait until BOTH its own arm and the whole spread are flip_at of the way
            # (flip_at = 1.0: no card turns until every arm has stopped)
            arm = FL.index(c)
            _, _, s0, l = plan.get(SW[arm], (0, 0, 0.0, 0.0))
            a = r.pos[c]
            start = max(s0 + flip_at * l, flip_at * t_all)
            plan[c] = (a, t, start, self.flip_seconds * abs(t - a) / 2000)
        total = max(s + l for _, _, s, l in plan.values()) if plan else 0
        n = int(total / dt) + 1
        for k in range(1, n + 1):
            now = k * dt
            for c, (a, b, s0, l) in plan.items():
                f = 1.0 if l <= 0 else min(1.0, max(0.0, (now - s0) / l))
                r.write(c, a + (b - a) * f)
            if not r.dry:
                time.sleep(dt)
        for c, t in swing_t.items():       # finish the one-way approach
            r.move(c, t, quiet=True, delay=SWING_DELAY)
        r._save_state()

    def _flips(self, chans, flip):
        if not chans:
            return
        if self.link and len(chans) > 1:
            print("  flipping together: %s" % " ".join(self.tag(c) for c in chans))
            self._move_together({c: flip[c] for c in chans})
        else:
            for c in chans:
                self._move(c, flip[c], **self.flip_kw())

    def goto(self, stage):
        swing = {SW[a]: self.swing_target(a, stage) for a in range(4)}
        flip = {FL[a]: self.flip_target(a, stage) for a in range(4)}
        pos = self.r.pos
        # un-flip first, then swing, then flip: cards only turn where they are
        down = [c for c in FL if pos.get(c) is None or flip[c] < pos[c]]
        up = [c for c in FL if c not in down]
        print("  -> %s" % self.name(stage))
        down = [c for c in down if pos.get(c) != flip[c] or c not in self.r.live]
        up = [c for c in up if pos.get(c) != flip[c] or c not in self.r.live]
        self._flips(down, flip)
        arms, at = None, 1.0
        if stage == "3a" and self.combo:
            arms, at = BLANKS, self.flip_at
        elif stage == "2a" and self.combo2:
            arms, at = [GIMMICK], self.flip_at2
        if arms:
            m_sw = [SW[a] for a in arms]
            m_fl = [FL[a] for a in arms if FL[a] in up]
            for c in SW:
                if c not in m_sw:
                    self._move(c, swing[c], delay=SWING_DELAY)   # 2a: arms 1 and 3 dodge here
            seq = stage == "3a" and self.seq3
            if seq:
                print("  3a: blanks spread, then flip one by one")
                self._combined({c: swing[c] for c in m_sw}, {}, at)
                for a in SEQ_ORDER:
                    if FL[a] in m_fl:
                        if not self.r.dry:
                            time.sleep(SEQ_GAP)
                        self._move(FL[a], flip[FL[a]], **self.flip_kw())
            else:
                print("  %s in one motion: swing out and flip, flips start at %.0f%% of the swing"
                      % (stage, at * 100))
                self._combined({c: swing[c] for c in m_sw}, {c: flip[c] for c in m_fl}, at)
            up = [c for c in up if c not in m_fl]
        else:
            # going home: back arm first, so the gimmick (arm 2) is home second,
            # not third, and spends less time out after the show
            for c in (SW[::-1] if stage == "home" else SW):
                self._move(c, swing[c], delay=SWING_DELAY)
        self._flips(up, flip)
        self.stage = stage
        self.touched = set()
        self.show()

    def leave_ok(self):
        if not self.touched:
            return True
        return yes("  unsaved nudges in this stage (s to save). Leave anyway? [y/n] ")

    def nudge(self, cmd):
        ch = self.sel
        d = rig.STEP_US * (10 if len(cmd) == 2 else 1) * (1 if cmd[0] == "+" else -1)
        cur = self.r.pos.get(ch, self.r.pose(ch, "home"))
        if rig.SERVOS[ch][1] == "swing":
            target = self.swing_limit(ch, cur + d * self.sign())
        else:
            target = self.r.clamp(ch, cur + d)
        if target == cur:
            print("  at the limit")
            return
        self._move(ch, target)
        self.touched.add(ch)
        self.show_one(ch)

    def save(self):
        if not self.touched:
            print("  nothing nudged in this stage")
            return
        for ch in sorted(self.touched):
            us = self.r.pos[ch]
            if rig.SERVOS[ch][1] == "swing":
                name = self.key(self.stage)
            else:
                arm = FL.index(ch)
                name = "back" if arm in self.flipped(self.stage) else "home"
            self.r.save_pose(ch, name, us)
            print("  saved %s %s = %d us" % (self.tag(ch), name, us))
        self.touched = set()

    def fan(self, step_deg):
        """Stage 1 only: set all four arms to an even fan, step_deg apart."""
        for a in range(4):
            ch = SW[a]
            deg = (a - 1.5) * step_deg * (1 if self.branch == "h" else -1)
            target = self.swing_limit(ch, self.r.pose(ch, "home") + self.sign() * rig.deg_to_us(ch, deg))
            self._move(ch, target, delay=SWING_DELAY)
            self.touched.add(ch)
        print("  even fan, %.1f deg between cards (not saved yet: s to save)" % step_deg)
        self.show()

    def reset(self):
        if self.stage == "home":
            print("  home is the stack calibration; nudge and s to change it")
            return
        k = self.key(self.stage)
        for ch in SW:
            self.r.cal.get(str(ch), {}).pop(k, None)
        rig._save(rig.CAL_FILE, self.r.cal)
        print("  %s back to defaults" % k)
        self.goto(self.stage)

    def check_dir(self):
        ch = SW[0]
        home = self.r.pose(ch, "home")
        print("\n  Direction check: arm 0 turns 8 deg and back. Watch it.")
        self._move(ch, home + rig.deg_to_us(ch, 8), delay=SWING_DELAY)
        ccw = yes("  Seen from the audience (facing the cards), did arm 0 turn "
                  "COUNTER-CLOCKWISE? [y/n] ")
        self._move(ch, home, delay=SWING_DELAY)
        self.r.cal[SIGN_KEY] = ccw
        rig._save(rig.CAL_FILE, self.r.cal)
        print("  saved: + us is %s" % ("counter-clockwise" if ccw else "clockwise"))

    # ---- printing ---------------------------------------------------
    def name(self, stage):
        return "home (stack)" if stage == "home" else \
            "%s%s (%s)" % (self.branch, stage, "hearts" if self.branch == "h" else "diamonds")

    def tag(self, ch):
        return ("a%d" % SW.index(ch)) if ch in SW else ("f%d" % FL.index(ch))

    def show_one(self, ch):
        us = self.r.pos.get(ch)
        home = self.r.pose(ch, "home")
        if us is None:
            print("  %s ch%-2d  ?" % (self.tag(ch), ch))
            return
        deg = rig.us_to_deg(ch, us - home)
        if ch in SW:
            deg *= self.sign()
            txt = "%+6.1f deg %s" % (deg, "(ccw)" if deg > 0 else "(cw)" if deg < 0 else "")
        else:
            txt = "%5.0f deg from home" % deg
        print("  %s ch%-2d %4d us  %s%s" % (self.tag(ch), ch, us, txt,
                                           "  *" if ch in self.touched else ""))

    def show(self):
        for a in range(4):
            print("  arm %d%s" % (a, " (gimmick)" if a == GIMMICK else ""))
            self.show_one(SW[a])
            self.show_one(FL[a])


def main():
    if len(SW) != 4 or len(FL) != 4:
        raise SystemExit("rig.SERVOS must have 4 swing and 4 flip channels")
    r = rig.Rig()
    p = Poses(r)
    print(__doc__.split("Commands:")[1])
    try:
        input("All servos go to the stack pose, one at a time. Hands clear, then Enter... ")
        p.goto("home")
        if SIGN_KEY not in r.cal:
            p.check_dir()
        while True:
            sel = "" if p.sel is None else " [%s]" % p.tag(p.sel)
            line = input("poses %s%s> " % (p.name(p.stage).split(" ")[0], sel)).strip().lower()
            if not line:
                continue
            if line == "q":
                if p.leave_ok():
                    break
                continue
            if line in ("h", "d"):
                if line != p.branch and p.leave_ok():
                    if p.stage != "home":
                        p.goto("home")
                    p.branch = line
                    print("  branch: %s" % ("hearts" if line == "h" else "diamonds"))
                continue
            if line in STAGES or line == "0":
                stage = "home" if line == "0" else line
                if p.leave_ok():
                    p.goto(stage)
                continue
            if line in ("n", "p"):
                i = STAGES.index(p.stage) + (1 if line == "n" else -1)
                if not 0 <= i < len(STAGES):
                    print("  no stage there")
                elif p.leave_ok():
                    p.goto(STAGES[i])
                continue
            if len(line) == 2 and line[0] in "af" and line[1] in "0123":
                arm = int(line[1])
                p.sel = SW[arm] if line[0] == "a" else FL[arm]
                p.show_one(p.sel)
                continue
            if line in ("+", "-", "++", "--"):
                if p.sel is None:
                    print("  select a servo first: a0..a3 or f0..f3")
                else:
                    p.nudge(line)
                continue
            parts = line.split()
            if parts[0] in ("fan", "speed", "flipat", "flipat2", "dodge") and len(parts) == 2:
                try:
                    v = float(parts[1])
                except ValueError:
                    print("  give a number, e.g. %s 6" % parts[0]); continue
                if parts[0] == "dodge":
                    if not 0 <= v <= 45:
                        print("  use 0-45 deg (0 = off)"); continue
                    arm = 3
                    p.dodge[arm] = v
                    r.cal[DODGE[arm][0]] = v
                    rig._save(rig.CAL_FILE, r.cal)
                    print("  saved: in 2a arm 3 steps %.1f deg aside (go to 1, then 2a to see it)" % v)
                    continue
                if parts[0] == "flipat2":
                    if not 0 <= v <= 1:
                        print("  use 0-1 (1 = flip after it is out, 0.5 = halfway)"); continue
                    p.flip_at2 = v
                    r.cal[FLIPAT2_KEY] = v
                    rig._save(rig.CAL_FILE, r.cal)
                    print("  saved: 2a gimmick flips at %.0f%% of its swing" % (v * 100))
                    continue
                if parts[0] == "flipat":
                    if not 0 <= v <= 1:
                        print("  use 0-1 (1 = flip after the spread, 0.5 = halfway)"); continue
                    p.flip_at = v
                    r.cal[FLIPAT_KEY] = v
                    rig._save(rig.CAL_FILE, r.cal)
                    print("  saved: 3a cards flip at %.0f%% of their own swing" % (v * 100))
                    continue
                if parts[0] == "speed":
                    if not 0.3 <= v <= 10:
                        print("  use 0.3-10 seconds"); continue
                    p.flip_seconds = v
                    r.cal[SPEED_KEY] = v
                    rig._save(rig.CAL_FILE, r.cal)
                    print("  saved: a 180 deg flip takes about %.1f s" % v)
                elif p.stage != "1":
                    print("  fan only works in stage 1: type 1 first")
                elif not 0 <= v <= 20:
                    print("  use 0-20 deg")
                else:
                    p.fan(v)
                continue
            if line == "link":
                p.link = not p.link
                print("  flips: %s" % ("together" if p.link else "one at a time"))
                continue
            if line == "combo2":
                if p.stage not in ("home", "1"):
                    print("  go to 1 first, then toggle"); continue
                p.combo2 = not p.combo2
                print("  2a: %s" % ("gimmick out + flip in one motion" if p.combo2 else "out only (flip in 2b)"))
                continue
            if line == "combo":
                if p.stage in ("3a", "3b"):
                    print("  go to 2b first, then toggle"); continue
                p.combo = not p.combo
                print("  3a: %s" % ("spread + flip in one motion" if p.combo else "spread only (flip in 3b)"))
                continue
            if line == "seq":
                p.seq3 = not p.seq3
                print("  3a blanks flip: %s" % ("one by one" if p.seq3 else "together"))
                continue
            if line == "oneway":
                p.one_way = not p.one_way
                print("  swing one-way approach: %s" % ("on" if p.one_way else "off"))
                continue
            if line == "s":
                p.save()
            elif line == "r":
                p.reset()
            elif line == "again":
                if p.leave_ok():
                    stage = p.stage
                    p.goto("home")
                    p.goto(stage)
            elif line == "show":
                p.show()
            elif line == "dir":
                if p.stage != "home":
                    if not p.leave_ok():
                        continue
                    p.goto("home")
                p.check_dir()
            else:
                print(__doc__.split("Commands:")[1])
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        r.release_all()
        r.close()
        print("Released all. Poses are in calibration.json")


if __name__ == "__main__":
    main()
