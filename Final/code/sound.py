"""
Play the show's WAV files (made by render_sounds.py) on the USB speaker.

  s = sound.Sound()
  s.play("q1")          # starts playing, returns at once
  s.playing()           # True while it is still playing
  s.wait()              # block until it is done
  s.say("q1")           # play and wait
  s.stop()
  s.cue("r3_pick_h")    # seconds into the file where the motion starts ("^"), or None

Uses aplay (ALSA). The USB speaker is found by name in `aplay -l`; set
SOUND_DEV=plughw:2,0 (or similar) to force a device. Volume: alsamixer.
Run with SOUND_DRY=1 to print instead of playing.
"""

import json
import os
import re
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SOUNDS = os.path.join(HERE, "sounds")


def find_usb():
    """'plughw:N,0' for the first USB sound card in aplay -l, else None."""
    try:
        out = subprocess.run(["aplay", "-l"], capture_output=True, text=True).stdout
    except OSError:
        return None
    for line in out.splitlines():
        m = re.match(r"card (\d+): .*USB", line, re.I)
        if m:
            return "plughw:%s,0" % m.group(1)
    return None


class Sound:
    def __init__(self):
        self.dry = os.environ.get("SOUND_DRY") == "1"
        self.dev = os.environ.get("SOUND_DEV") or (None if self.dry else find_usb())
        self.proc = None
        self.started = 0.0
        try:
            with open(os.path.join(SOUNDS, "cues.json")) as f:
                self.cues = json.load(f)
        except (OSError, ValueError):
            self.cues = {}

    def cue(self, name):
        return self.cues.get(name)

    def elapsed(self):
        """Seconds since the current file started playing."""
        return time.time() - self.started

    def path(self, name):
        return os.path.join(SOUNDS, name + ".wav")

    def play(self, name):
        self.stop()
        self.started = time.time()
        p = self.path(name)
        if not os.path.exists(p):
            print("  [sound] missing %s.wav: run render_sounds.py" % name)
            return
        if self.dry:
            print("  [sound] %s" % name)
            return
        cmd = ["aplay", "-q"] + (["-D", self.dev] if self.dev else []) + [p]
        self.proc = subprocess.Popen(cmd)

    def playing(self):
        return self.proc is not None and self.proc.poll() is None

    def wait(self):
        while self.playing():
            time.sleep(0.02)

    def say(self, name):
        self.play(name)
        self.wait()

    def stop(self):
        if self.playing():
            self.proc.terminate()
            self.proc.wait()
        self.proc = None
