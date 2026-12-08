"""
Everything the show says, in one place. Edit the text freely, then run
render_sounds.py on the Pi to remake the WAV files.

  |   a short pause (about 0.25 s): put it where a comma alone sounds rushed,
      e.g. before naming one exact card, or between two thoughts.
  ^   summary and reveal lines: the cards start moving HERE, while the line
      keeps playing. A line without ^ finishes before its motion starts.
      Question lines: answers (left / right) count from HERE on, a moment
      early (show_test.ANSWER_EARLY); an answer cuts the question short.
      Without ^ a question has to finish first.
      Move the ^ to change the moment. Remake the WAVs after moving it.

Each line has an id (the WAV file name) and its text. The same text (without
the | and ^ marks, see text()) can later be shown as a subtitle on a screen.

The four paths (Q1 -> Q2 -> what the audience ends up with):
  red   -> hearts             path pick_h
  red   -> diamonds           path pick_d
  black -> remove hearts      path left_d   (left with diamonds)
  black -> remove diamonds    path left_h   (left with hearts)
Lines that differ per path end in the path name, e.g. r2_left_d.
"""

import re

PATHS = ("pick_h", "pick_d", "left_h", "left_d")

LINES = {
    # ---- start: Q1 --------------------------------------------------
    "welcome":   "Hello! | I am holding four queen cards in my arms right now. | "
                 "Among the queen cards, there are two colours: red, and black.",
    "q1":        "First, use the joystick to choose any colour you like. | "
                 "^ Push left for red, or push right for black.",
    "q1_hint":   "Push the joystick all the way. | ^ Left for red, or right for black.",

    # ---- Q2 after red: pick one red suit -----------------------------
    "q2_red":      "You have chosen red. | "
                   "Among the red queens, there are two suits: hearts, and diamonds. | "
                   "Please choose either one. | "
                   "^ Push left for hearts, or push right for diamonds.",
    "q2_red_hint": "Push the joystick all the way. | ^ Left for hearts, or right for diamonds.",

    # ---- Q2 after black: remove one red suit -------------------------
    "q2_black":      "You have chosen black. | "
                     "Now imagine we remove the black queens from the deck. | "
                     "We are left with the red ones: hearts, and diamonds. | "
                     "Please remove either one. | "
                     "^ Push left to remove hearts, or push right to remove diamonds.",
    "q2_black_hint": "Push the joystick all the way. | "
                     "^ Left removes hearts, or right removes diamonds.",

    # ---- the choice, said back before the reveals ---------------------
    # a pause before the exact card, none inside a list of removed cards
    "sum_pick_h": "So you have chosen, | ^ the red Queen of Hearts.",
    "sum_pick_d": "So you have chosen, | ^ the red Queen of Diamonds.",
    "sum_left_d": "So you removed the black queens and the Queen of Hearts. | "
                  "We are left with, | ^ the Queen of Diamonds.",
    "sum_left_h": "So you removed the black queens and the Queen of Diamonds. | "
                  "We are left with, | ^ the Queen of Hearts.",

    # ---- reveal 1 (fan): no line of its own, it opens on the ^ above ----

    # ---- reveal 2 (gimmick out + flip), starts at the ^ ------------------
    "r2_pick_h": "I knew you would pick, | the Queen of Hearts. | ^ That is why this card has a red back.",
    "r2_pick_d": "I knew you would pick, | the Queen of Diamonds. | ^ That is why this card has a red back.",
    "r2_left_d": "I knew we would be left with, | the Queen of Diamonds. | ^ That is why this card has a red back.",
    "r2_left_h": "I knew we would be left with, | the Queen of Hearts. | ^ That is why this card has a red back.",

    # ---- reveal 3 (blanks spread + flip), starts at the ^ ----------------
    "r3_pick_h": "I knew you would pick, | the Queen of Hearts. | ^ So the other cards have been blank, from the very beginning.",
    "r3_pick_d": "I knew you would pick, | the Queen of Diamonds. | ^ So the other cards have been blank, from the very beginning.",
    "r3_left_d": "I knew we would be left with, | the Queen of Diamonds. | ^ So the other cards have been blank, from the very beginning.",
    "r3_left_h": "I knew we would be left with, | the Queen of Hearts. | ^ So the other cards have been blank, from the very beginning.",

    # ---- end -----------------------------------------------------------
    "thanks":    "Thank you for playing!",
    "bye":       "No answer? | That's okay. Maybe next time. | Goodbye!",
}

BEEP = "beep"            # short tone played on every accepted push


def text(name):
    """The line as plain text (| and ^ removed), e.g. for subtitles."""
    return " ".join(p.strip() for p in re.split(r"[|^]", LINES[name]) if p.strip())


def path_of(q1, q2):
    """Joystick answers ('left'/'right') -> path name."""
    if q1 == "left":                                   # red: pick
        return "pick_h" if q2 == "left" else "pick_d"
    return "left_d" if q2 == "left" else "left_h"      # black: remove


def branch_of(path):
    """Path -> card branch for the motions: 'h' or 'd'."""
    return path[-1]
