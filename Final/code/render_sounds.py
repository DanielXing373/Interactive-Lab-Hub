#!/usr/bin/env python3
"""
Turn every line in lines.py into a WAV file in sounds/, plus the beep.
Run it on the Pi after changing any line. Takes about a second per line.

  python render_sounds.py              # all lines
  python render_sounds.py q1 r3        # only these
  python render_sounds.py --slow 1.4   # slower speech (default 1.3; 1.0 = normal)

Voice: Piper (same as Lab 3), en_US-lessac-medium, from Lab 3/voices.
Every file is scaled so its loudest point is just under full volume, and
gets a short silence in front so USB speakers do not cut off the first word.
A "|" in a line is a short pause (PAUSE_S): the parts are spoken separately
and joined with silence, because a comma alone is often too short.
A "^" marks where the card motion starts while the line is still playing (or,
in a question, where answers start to count); its time (in seconds from the
start of the file) is saved in sounds/cues.json.
"""

import array
import json
import math
import re
import os
import subprocess
import sys
import wave

import lines

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sounds")
VOICES = os.path.normpath(os.path.join(HERE, "..", "..", "Lab 3", "voices"))
VOICE = "en_US-lessac-medium"
SLOW = 1.3          # Piper length scale: > 1 = slower
PEAK = 0.95         # loudest sample after scaling (1.0 = full scale)
LEAD_S = 0.15       # silence in front of every file
PAUSE_S = 0.25      # silence for each "|" in a line
RATE = 22050        # Piper medium voices are 22050 Hz, 16 bit, mono


def read(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1
        return w.getframerate(), array.array("h", w.readframes(w.getnframes()))


def write(path, rate, samples):
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(samples.tobytes())


def finish(rate, s):
    """Scale to PEAK and add the lead-in silence."""
    top = max(1, max(abs(x) for x in s))
    k = PEAK * 32767 / top
    out = array.array("h", [0]) * int(LEAD_S * rate)
    out.extend(int(x * k) for x in s)
    return out


def beep(path):
    """Confirm tone: 440 Hz (an octave below the old 880), 0.18 s. Fast attack,
    then it dies away like a struck note instead of a flat electronic beep;
    a little of the next octave up makes it rounder."""
    n = int(0.18 * RATE)
    attack = int(0.005 * RATE)
    s = array.array("h")
    for i in range(n):
        t = i / RATE
        env = min(1.0, i / attack) * math.exp(-t / 0.05) * min(1.0, (n - 1 - i) / attack)
        w = math.sin(2 * math.pi * 440 * t) + 0.3 * math.sin(2 * math.pi * 880 * t)
        s.append(int(25000 * env * w))
    write(path, RATE, finish(RATE, s))


def speak(text, slow, tmp):
    cmd = [sys.executable, "-m", "piper", "--model", VOICE, "--data-dir", VOICES,
           "--length-scale", str(slow), "--output-file", tmp, "--", text]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    rate, s = read(tmp)
    os.remove(tmp)
    return rate, s


def render(name, text, slow):
    """Returns (seconds, cue): cue = seconds from the file start where "^" is, or None."""
    tmp = os.path.join(OUT, name + ".raw.wav")
    rate, out = RATE, array.array("h")
    pause, cue_here, cue = 0.0, False, None
    for tok in re.split(r"(\||\^)", text):
        if tok == "|":
            pause += PAUSE_S
        elif tok == "^":
            cue_here = True
        elif tok.strip():
            rate, s = speak(tok.strip(), slow, tmp)
            if len(out):
                out.extend(array.array("h", [0]) * int(pause * rate))
            if cue_here:
                cue = LEAD_S + len(out) / rate
            out.extend(s)
            pause, cue_here = 0.0, False
    write(os.path.join(OUT, name + ".wav"), rate, finish(rate, out))
    return len(out) / rate, cue


def save_cues(new):
    path = os.path.join(OUT, "cues.json")
    try:
        with open(path) as f:
            cues = json.load(f)
    except (OSError, ValueError):
        cues = {}
    for k, v in new.items():
        if v is None:
            cues.pop(k, None)
        else:
            cues[k] = round(v, 2)
    with open(path, "w") as f:
        json.dump(cues, f, indent=2, sort_keys=True)


def main():
    args = sys.argv[1:]
    slow = SLOW
    if "--slow" in args:
        i = args.index("--slow")
        slow = float(args[i + 1])
        del args[i:i + 2]
    if not os.path.exists(os.path.join(VOICES, VOICE + ".onnx")):
        sys.exit("Voice not found: %s/%s.onnx\nDownload it once:\n"
                 "  python -m piper.download_voices %s --data-dir \"%s\""
                 % (VOICES, VOICE, VOICE, VOICES))
    try:
        import piper  # noqa: F401
    except ImportError:
        sys.exit("Piper is not installed in this venv:  pip install \"piper-tts~=1.8\"")
    os.makedirs(OUT, exist_ok=True)
    names = args or list(lines.LINES)
    for n in names:
        if n not in lines.LINES:
            sys.exit("no line called %s (see lines.py)" % n)
    cues = {}
    for n in names:
        secs, cues[n] = render(n, lines.LINES[n], slow)
        mark = "" if cues[n] is None else "  (^ at %.1f s)" % cues[n]
        print("  %-14s %4.1f s  %s%s" % (n, secs, lines.text(n), mark))
    save_cues(cues)
    beep(os.path.join(OUT, lines.BEEP + ".wav"))
    print("  %-14s  0.1 s  (tone)" % lines.BEEP)
    print("Done: %d files in %s" % (len(names) + 1, OUT))


if __name__ == "__main__":
    main()
