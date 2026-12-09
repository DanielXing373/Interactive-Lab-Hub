# Documentation notes (working file, not the write-up)

Raw material for the final README. Facts are collected from the build sessions and the git
history. Items marked **TODO** need input or media from Daniel. Write-up due **Dec 14**.

The course rubric (FinalProject.md) this has to cover: planning · project selection ·
exploration of ideas (own sketches, **no AI**) · idea development · functional interaction
with people · technical evidence on GitHub · iteration · **user testing (20 %)** ·
final design communication (text + photo + video, replicable) · reflection · team split.

Possible outline, modeled on Lab 6 (description → architecture → build → testing → reflection):
1. Concept and motivation  2. Research and early decisions  3. Mechanism (CAD, prints, parts)
4. Software and show flow  5. Interaction design (joystick, voice, box sheet)
6. User testing rounds and what changed  7. Final result (photos, video)  8. Reflection  9. How to rebuild/run

---

## 1. Concept (Nov 14)

- Solo project. A Raspberry Pi 5 drives a mechanism that performs the classic card trick
  **B'Wave** with four queens. The audience makes choices; the machine reveals that their
  queen was predicted.
- Starting point: Daniel's hand sketch, `bw草稿.pdf` (Downloads). **TODO: add it to the repo**;
  it is the "own sketches, no AI" evidence for the exploration criterion.
- The original trick has **three reveals**, each a bigger surprise: (1) a corner of the chosen
  card, (2) its back is a different colour (red), (3) the other cards are blank on the face.
  Goal from day one: keep all three reveals.
- The gimmick: one red-backed card whose face shows **hearts in the top-left corner and
  diamonds in the bottom-right**. Swinging it out clockwise or counter-clockwise shows a
  different corner, so the swing direction decides the ending (hearts vs. diamonds).
- Interaction was open at first: microphone, buttons or gestures (all used in earlier labs).
- Constraints stated at the start: solo, so very low tolerance for mistakes ("make sure it is
  safe before modelling, buying, building or coding"); deadline end of November (two weeks);
  school 3D printers; no fixed budget; the venue is noisy, so motor noise does not matter.

## 2. Research and early decisions (Nov 14–15)

| Question | Options considered | Decision and why |
|---|---|---|
| Rotate a "spine" to aim the ending card | Extra servo turning all four cards | Dropped: tests by hand showed how much corner shows does not depend on the spine |
| Three reveals vs. two | Two reveals only need one shared rotation | Three reveals need the cards to **spread**, so every card gets its own swing arm, stacked on one axis, with longer arms |
| Fewer motors with gears | Gear train giving different speeds | One servo per card per motion (4 swing + 4 flip): simpler, each card free |
| Board orientation | Flat on a table seen from above; stepped tray ("B"); tilted easel | **Tilted board**, reusing a laptop stand; audience faces the cards at 90° |
| Layering | Side-by-side columns vs. stacked | Columns on the arms (one per layer) |
| Swing servo | DS3218 (asked why so expensive) | **Miuzei MS24-F**, 270°, 20 kg |
| Flip servo | — | **MG90S** |
| Card holder | Printed clips | Off-the-shelf clips glued to the flip-servo horns (no printing) |
| Driver | — | SparkFun Servo pHAT from Lab 4 (PCA9685) |
| Safety | — | Lab 4 habits: one servo at a time, small steps, pulse limits; a reset is needed because the show repeats |

**TODO**: anything Daniel read or watched about B'Wave / Max Maven, or reference mechanisms,
to cite in the research section.

## 3. Mechanism iterations (Nov 15–24)

Details and dimensions: [BUILD_NOTES.md](BUILD_NOTES.md), CAD: [cad/bwave_parts.scad](cad/bwave_parts.scad),
measurement photos: [measurements/](measurements/).

- Nov 15: first test prints. The narrowest version still felt wide; worry that cards could fall
  out during reveals 2–3.
- Nov 18–19: servos measured from photos and sketches (10 images in `measurements/`).
- Flip-servo seat: worry that hand-gluing by the ears is imprecise → L-shaped seat → final
  **3-face locating seat** (board side, bottom, far end), identical for all four arms, so any
  error shifts all cards equally and the stack stays aligned. It also hides the servo logo.
- Swing bracket: cable slot too low, servo would not fit; screw holes; fixed one ear with two
  screws and left the cable side open; finally glue. **v3**: floor raised +3 mm per layer.
- Arms v2: wire groove removed, a bump at the beam end cleared for the small servo.
- Layer pitch 15 → **18 mm** after the arms touched at the far end.
- Nov 22: everything printed (4 arms + bracket). Horns glued to columns (no self-tapping holes).
- Nov 29, assembly problem: the arms were printed **mirrored** compared with the render, so each
  arm now extends opposite to the cable side. Reprinting was too costly; re-calibrating instead
  worked.
- Servo plugs too crowded on the pHAT → every other header: swing 0 1 3 4, flip 6 7 9 10.

## 4. Software and show logic (Nov 29 – Dec 8)

Code: [code/](code/). Run order on the Pi: `home.py` / `calibrate.py` → `poses.py` → `show_test.py`.

- **Calibration tools** (Nov 29): `rig.py` (shared helpers, limits), `home.py`, `calibrate.py`,
  `flip_test.py`, `selftest.py`. First tested the four small servos alone, then the big ones.
- **`poses.py`**: steps through the stages (home, 1, 2a, 2b, 3a, 3b) for both branches and
  saves tweaks to `calibration.json`. Directions: hearts = counter-clockwise, diamonds = clockwise.
- Problem: going home was not repeatable (gear backlash), so card 3 could not hide behind 1–2.
  Fix: **one-way approach** (always end a swing moving the same way, 25 µs overshoot).
- Flips too slow → adjustable flip speed; the three blank flips linked.
- **Reveal 2** (gimmick out + flip in one motion): flipping only at 75 % of the swing showed a
  corner that should stay hidden. Daniel's idea: move the card that is in the way. First try
  moved two arms → rejected as **too deliberate; a big dodge would expose the secret**. Final:
  only arm 3 dodges 20°, flip starts at 40 % of the swing, and arm 3 stays dodged until reveal 3.
- **Reveal 3**: blanks spread and flip; one by one, front to back. Reveal-3 numbers chosen with a
  collision model from the CAD dimensions after guessed numbers collided ("stop giving me random
  numbers, explain the reasoning"). Leaves a gap between the blanks and the red card for clarity;
  arm 3 stays near home because it hits the stand at +12° and −8°.
- **Going home in reverse order** (arm 3 → 0) so the gimmick card hides sooner. All four
  arms at once was considered (power, risk) → kept sequential.
- **Joystick** (Dec 1): `joystick_test.py` found that the stick is mounted rotated (left = V−).
  Push threshold raised 250 → **400** of 512 after accidental triggers; one push = one event.
- **Choice logic** (four paths): red → pick hearts or diamonds; black → "imagine we remove the
  black queens from the deck", then remove one red suit → left with the other. All four paths
  end on hearts or diamonds. (`lines.path_of`.)
- **Voice** (Dec 6): Piper TTS (from Lab 3), voice lessac-medium, slowed to 1.3 for a noisy room;
  `|` = 0.25 s pause (first 0.35 s); confirm beep 440 Hz (an octave lower, "confirm" not
  "message"). Script written with Daniel over several rounds (`lines.py`):
  - "choose **any** colour you like" — to make the choice feel free;
  - say the colour back ("You have chosen red.") so each choice connects to the next;
  - "from **the deck**" keeps attention on this stack;
  - a pause before naming one exact card ("So you have chosen, | the red Queen of Hearts.");
  - repeat suit names because some visitors do not know them in English.
- **Motion in sync with speech**: `^` in a line = where the cards start moving.
- **Show flow** (`show_test.py`): welcome → Q1 → Q2 → summary (fan opens) → reveal 2 → reveal 3 →
  thanks → cards stay out **5 s** (first idea 15–20 s, too long) → home.
  UP replays the question; 15 s silence → hint; 3 silent tries → goodbye.
- **Start / reset**: start by pressing the stick (Dec 6) → DOWN = start, press-and-hold 3 s =
  reset (Dec 7, to fit the box sheet) → both DOWN and press start (Dec 8, after testing; the
  starting press never counts as a reset).
- **Stand-alone on boot** (Dec 8): `bwave.service` runs `show_test.py --auto`. No SSH, no Enter,
  no laptop or network: plug in, the cards go home, two beeps = ready. Power off: hold the stick
  pressed 10 s at home (much longer than the 3 s reset, so not by accident) → two beeps, cards
  home, servos limp, Pi shuts down. Because a hold at home now means power off, a press starts
  the round when it is **let go**. `systemctl stop` sends the cards home before going limp.

## 5. Physical setup and box sheet (Dec 6–7)

- Night before the show: Pi, speaker and joystick lay loose beside the laptop stand; the joystick
  on its cable had **no support**, so pushing it sideways moved the whole board.
  No 3D printing, hot glue, tape or cutter left: only ordinary glue and a small box.
- Solution: Pi and joystick in the box; a printed **18 × 14 cm sheet** at the bottom
  ([print/box_sheet.pdf](print/box_sheet.pdf)) with title, suit names and controls.
  The speaker sits in the top-right corner of the box.
- Sheet design decisions: no step list, no "Question 1/2" — it is a magic show, so do not tell
  how many questions there are; only the basics (suit names, controls). All controls around the
  stick so nobody has to search. Reset only as a small footnote. "PRESS DOWN" was ambiguous
  (press vs. push down), so they are written separately.
- Joystick mounting: the pins under the board stop it lying flat; advice was to press the pins
  into the cardboard or use spacers rather than gluing the pins. **TODO: what was actually done.**
- Wires of the flip servos taped along the side of each arm, slack loop at the swing axis.
- Network: Pi set to prefer the phone hotspot (`nmcli ... autoconnect-priority 100`).

## 6. User testing

**TODO for every round: date, number of people, who (classmates? strangers?), photos/video,
quotes.** The rubric wants plan → execution → documentation → iteration.

| Round | When | What was tested | Findings | Changes |
|---|---|---|---|---|
| 0 — bench (Daniel) | Nov 29 – Dec 1 | Poses, four paths, joystick | Home not repeatable; corners shown too early in reveal 2; cards hit the stand; accidental joystick pushes | One-way approach, arm-3 dodge, reveal-3 numbers, threshold 400 |
| 0b — choices + cards | Dec 1 | Two joystick choices driving the real cards | All four paths matched | — |
| 0c — sound | Dec 6 | Listening on the USB speaker | Speed OK, no clipping, no swallowed words; volume to be set on site | Pause 0.35 → 0.25 s, beep lower |
| 1 — first day with visitors | Dec 7 (class presentation? **confirm**) | Full show | (a) Told "push down to start", some **slid** the stick down, some **pressed** it. (b) Many pushed **before the question ended**, as soon as they heard "push left for red" | (a) Both start; the starting press never counts as reset. (b) Answers open at "Push left for …" (0.2 s early); an answer cuts the question short |
| 2 | **TODO** | | | |

## 7. Final result — media to collect (TODO)

- Photos: whole rig on the stand, close-ups of arms / bracket / clips, the box with Pi + joystick
  + sheet, wiring on the pHAT.
- Video: one full round with a visitor (rubric item 5), ideally both endings (hearts / diamonds).
- Short clips of each reveal; the CAD renders in `cad/renders/` already exist.

## 8. Reflection prompts (Daniel to answer)

- What would you do differently with the 3D prints (mirrored arms, slot sizes)?
- Hiding the secret vs. mechanical safety: the subtle dodge decision.
- Voice in a noisy room: is subtitles/screen still worth it?
- Cardboard cover undecided: covering the mechanism might weaken the magic.
- Team: solo; AI used for CAD, code and planning (**decide how to state this**).

## 9. Known open items

- Volume backdoor during the show (`vol N`), durability test — not done. Auto-start: written Dec 8, **not yet tested on the Pi**.
