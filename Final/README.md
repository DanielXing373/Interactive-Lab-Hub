# B'Wave by Pi

**Daniel Xing** (solo project)

A Raspberry Pi performs a classic card trick. A visitor makes two choices with a joystick. The machine then reveals that it knew the answer all along.

[Watch a full round of the show on Google Drive](https://drive.google.com/file/d/15TLmNooMQbXpkCF62rWqxGQV9VnrEFQ8/view)

<img src="imgs/showcase.jpg" alt="The machine at the showcase. Four cards on yellow printed arms stand on a tilted laptop stand. The cards are fanned and the corner of the Queen of Hearts shows. In front, a cardboard box holds the Raspberry Pi, the Servo pHAT, the joystick and the printed instruction sheet. A small speaker sits beside the box" width="560">

*The machine at the showcase in the Cornell Tech MakerLAB, during reveal 1.*

## Contents

1. [Project plan](#1-project-plan)
2. [The trick](#2-the-trick)
3. [Exploring the idea](#3-exploring-the-idea)
4. [Mechanism](#4-mechanism)
5. [Electronics](#5-electronics)
6. [Software](#6-software)
7. [Interaction design](#7-interaction-design)
8. [User testing](#8-user-testing)
9. [Final result](#9-final-result)
10. [How to rebuild and run it](#10-how-to-rebuild-and-run-it)
11. [Reflection](#11-reflection)
12. [Team and tools](#12-team-and-tools)

## 1. Project plan

### Big idea

I learned B'Wave in 2023. I think it is one of the simplest card tricks. It needs only four cards, yet it gives three reveals, and each one is a bigger surprise than the last.

It is simple for a magician because a human hand has many degrees of freedom. One hand can spread, turn and flip cards in a single smooth move. A machine has none of that for free. Every move needs its own motor, and the secret must stay hidden while the cards move.

The goal was to let a Raspberry Pi perform the whole trick, with all three reveals, for a visitor who walks up alone.

### Timeline

The plan in mid November was to finish the machine by the end of November. The mechanism was done on time. Sound and the visitor flow took one more week.

| Date | What happened |
|---|---|
| Nov 9 | Concept submitted |
| Nov 14 to 15 | Mechanism planned. Spine idea dropped. Tilted board chosen. Servos ordered. First test print |
| Nov 18 to 19 | Servos measured. CAD model updated to the real sizes |
| Nov 22 | Four arms and the servo bracket printed |
| Nov 24 | Bracket v3 so the arms no longer touch |
| Nov 29 | Assembly. Calibration tools. All eight servos moving |
| Nov 30 | Reveal motions tuned. Joystick added. All four choice paths worked with real cards |
| Dec 6 | Voice added. Cards move in step with the speech |
| Dec 7 | Box sheet made. Class presentation, first test with visitors |
| Dec 8 | Changes from the Dec 7 test. Showcase. Show starts on boot |
| Dec 14 | Documentation due |

### Parts

| Part | Qty | Notes |
|---|---|---|
| Raspberry Pi 5 | 1 | Runs the show |
| SparkFun Servo pHAT (PCA9685) | 1 | From Lab 4. Drives all eight servos over I2C |
| Miuzei MS24-F servo, 20 kg, 270° | 4 | Swing servos. Each one swings one card out |
| MG90S metal gear micro servo | 4 | Flip servos. Each one turns one card over |
| 30 cm servo extension leads | 4 | Flip servo leads run along the arms |
| SparkFun Qwiic Joystick | 1 | The only input |
| USB speaker | 1 | Voice and beeps |
| USB-C power supplies | 2 | The Pi and the Servo pHAT are powered separately |
| Small binder clips | 4 | Glued to the flip servo horns. They hold the cards |
| Laptop stand | 1 | Reused as a tilted board |
| Small cardboard box | 1 | Holds the Pi and the joystick |
| 3D printed parts | 5 | Four arms and one servo bracket ([STL files](cad/stl/)) |
| Cards | 4 | One gimmick card and three blank faced cards (see [the trick](#2-the-trick)) |
| Superglue | | No screws are used |

Links and print settings are in [BUILD_NOTES.md](BUILD_NOTES.md).

### Fall-back plan

Three reveals need the four cards to spread apart, so every card needs its own arm. If that had failed, the plan was to drop to two reveals. For two reveals all four cards can turn together in the same direction while they still overlap, so they never get in each other's way.

The fall-back was not needed. Collisions while the cards move, collisions while they flip, and the timing between linked motors were all solved. The final machine does all three reveals.

## 2. The trick

The visitor sees four queens. They choose a colour, then a suit. The machine says back which queen they ended up with. Then it reveals three things.

1. The cards fan out. A corner of the chosen queen shows.
2. The chosen queen turns over. It is the only card with a red back.
3. The other three cards turn over. Their faces are blank. They were never real queens.

There is only one gimmick card. Its top left corner shows the Queen of Hearts and its bottom right corner shows the Queen of Diamonds. When it swings out to the left, the visitor sees hearts. When it swings out to the right, the visitor sees diamonds. So the swing direction decides the ending.

The choices always end on hearts or diamonds. The four paths are below.

| Choice 1 | Choice 2 | Ending |
|---|---|---|
| Red | Hearts | Hearts |
| Red | Diamonds | Diamonds |
| Black ("imagine we remove the black queens") | Remove hearts | Diamonds |
| Black | Remove diamonds | Hearts |

Black never ends on a black queen. The voice treats black as "remove the black queens". The visitor still feels they made a free choice. The second choice is worded to fit the path.

## 3. Exploring the idea

### First sketch

I measured both servo types by hand before any modelling. These sketches gave the sizes for the CAD model. Photos of the servos are in [measurements/](measurements/).

<img src="imgs/sketch_ms24.jpg" alt="Hand sketch of the MS24 swing servo in three views, with body 40.4 mm, length with ears 54.6 mm, width 20.2 mm, height 46.5 mm and shaft about 9 mm from the end" width="420"> <img src="imgs/sketch_mg90s.jpg" alt="Hand sketch of the MG90S flip servo in three views, with body 22.7 mm, length with ears 32.3 mm and the boss and spline heights" width="420">

*My measurement sketches of the swing servo (left) and the flip servo (right), Nov 18.*

### Structures I tried

A hand does the trick easily, so the first ideas copied what a hand does.

- My first idea was a spine. All four cards would hang from it, and an extra servo would turn it to aim the gimmick card at the audience. I tested this by hand with real cards. How much of the corner shows does not depend on the spine angle. So the spine and its servo were dropped.
- Turning all four cards together in one move works for two reveals. Reveal 3 needs the cards to spread apart, so each card got its own swing arm. All arms share one axis. The arms had to be long enough to spread the cards clearly.
- I thought about one servo with a gear train that spreads the cards at different speeds. I dropped it. One servo per card is simpler, and each card can move on its own.
- I compared three layouts. The cards could lie flat on a table, sit in a stepped tray, or stand on a tilted board like an easel. The tilted board faces the audience best, and I could reuse a laptop stand for it.
- The four cards sit in four layers. I first planned a stepped tray for them. Columns of different heights on each arm worked better and needed fewer printed parts.

### Angle and collision simulator

Before printing, I checked the design in a browser simulator. It uses the measured servo sizes. It draws the four arms and cards from the front, plays every stage of the show, and flags any collision. It also measures how much of each corner of the gimmick card shows in reveal 1. One corner must show and the other must stay hidden.

The simulator also compared three reveal modes. These were three reveals, two reveals while the cards overlap, and two reveals after the cards spread. It also showed that the 3.5° gap between cards in reveal 1 is only about 5 servo steps, so each step matters.

<img src="imgs/sim_overview.png" alt="Simulator page. Controls on the left for reveal mode, arm length, layer pitch and angles. Front view of the four cards fanned for reveal 1, a section view, a viewing angle chart, and readouts for corner visibility, collisions and servo resolution" width="760">

*The simulator during reveal 1. The hearts corner shows 100 %, the diamonds corner 0 %, and no part collides.*

<img src="imgs/sim_reveal2.png" alt="Simulator front view. The gimmick card has swung out to the left and flipped to show its red back. The three blue backed cards stay in a fan" width="480"> <img src="imgs/sim_reveal3.png" alt="Simulator front view. The red backed card is out on the left and the three other cards are spread and flipped to show blank faces" width="480">

*Reveal 2 and reveal 3 in the simulator.*

The simulator is in [sim/simulator.html](sim/simulator.html). Open it in a browser. It shows the design as of Nov 19, with a 15 mm layer pitch. The real machine later moved to 18 mm, and the final angles were tuned on the hardware.

## 4. Mechanism

Each card has two servos.

- A **swing servo** (MS24-F) turns the arm. This fans the card out to the left or right.
- A **flip servo** (MG90S) sits at the end of the arm and turns the card over.

The four swing servos sit in one printed bracket. Each arm has a column, so the four cards sit 18 mm apart, front to back. The front card has the tallest column (45 mm). The back card has none.

<img src="cad/renders/overview_v3_stacked.png" alt="CAD render of the four arms stacked over the servo bracket, all cards lined up" width="480">

*CAD render, cards stacked (home).*

<img src="cad/renders/overview_v3_fanned.png" alt="CAD render with the four arms swung apart, each holding a card at the far end on a small flip servo" width="480">

*CAD render, cards spread for reveal 3.*

The CAD source is [cad/bwave_parts.scad](cad/bwave_parts.scad) (OpenSCAD). Dimensions, print settings and measurement photos are in [BUILD_NOTES.md](BUILD_NOTES.md) and [measurements/](measurements/).

### Iterations

- Gluing a flip servo by its ears by hand is not precise. I asked for an L shaped seat first. The final seat touches the servo on three faces. All four seats are the same, so any error moves all four cards the same way and the stack stays lined up. The seat also hides the servo logo.
- The first swing servo bracket had the cable slot too low and the servo did not fit. Screw holes were removed because glue was enough. Version 3 lifts each servo 3 mm more per layer.
- At 15 mm between layers, the arms touched at the far end. The spacing went to 18 mm.
- On Nov 29 I found the arms had printed mirrored compared with the render. Each arm now points away from its cable side. Reprinting would have cost too much time. Calibrating each servo again fixed it.

<img src="cad/renders/bracket_v3_side_gap.png" alt="Side view comparing the gap between arms before and after bracket v3" width="480">

*Gap at the far end of the arms, before and after bracket v3.*

<img src="imgs/final_home.jpg" alt="Front view of the finished machine at home. The four yellow arms rise from the yellow bracket to a stack of cards held by a binder clip on the front flip servo. The box below holds the Pi, the pHAT, the speaker and the joystick on the printed sheet" width="560">

*The finished machine at home, with all four cards stacked. The front card is held by a binder clip glued to its flip servo.*

## 5. Electronics

```mermaid
flowchart LR
    J["Qwiic Joystick"] -->|I2C| PI["Raspberry Pi 5"]
    PI -->|I2C| H["Servo pHAT (PCA9685)"]
    H --> SW["4 swing servos (MS24-F)"]
    H --> FL["4 flip servos (MG90S)"]
    PI -->|USB| SP["USB speaker"]
```

The joystick plugs into the Qwiic port on the Servo pHAT. The Pi and the Servo pHAT have separate power supplies, so the servos never draw current from the Pi. The servo plugs are too wide to sit side by side, so every third header is left empty.

| Arm | Card | Swing servo channel | Flip servo channel |
|---|---|---|---|
| 0 | Front | 0 | 6 |
| 1 | Second | 1 | 7 |
| 2 | Third (gimmick) | 3 | 9 |
| 3 | Back | 4 | 10 |

Channels 2, 5 and 8 are empty. The channel table is in [code/rig.py](code/rig.py).

The flip servo wires run along the side of each arm. A small loop of slack is left at the swing axis so the arm can turn freely.

<img src="imgs/wiring_phat.jpg" alt="Close-up of the SparkFun Servo pHAT on the Raspberry Pi 5. Eight servo leads plug into its headers with gaps between groups. The yellow bracket and arms are behind" width="480">

*Servo leads on the pHAT, with empty headers between the groups.*

## 6. Software

All code is in [code/](code/). It is Python on the Pi.

| File | What it does |
|---|---|
| [rig.py](code/rig.py) | Shared servo helpers. Channel table, pulse limits, slow moves, one servo at a time |
| [home.py](code/home.py), [selftest.py](code/selftest.py), [flip_test.py](code/flip_test.py) | First tests. Move each servo home, test each one, test the flip servos |
| [calibrate.py](code/calibrate.py) | Tune one servo by hand and save a pose |
| [poses.py](code/poses.py) | Every stage of the show for both endings. Step through, tune, save to `calibration.json` |
| [calibration.json](code/calibration.json) | Saved poses in microseconds |
| [joystick_test.py](code/joystick_test.py), [stick.py](code/stick.py) | Joystick test, and turning raw readings into single pushes |
| [choice_test.py](code/choice_test.py) | The two choices driving the real cards, no sound |
| [lines.py](code/lines.py) | Everything the voice says |
| [render_sounds.py](code/render_sounds.py), [sound.py](code/sound.py) | Make the voice files with Piper, and play them |
| [show_test.py](code/show_test.py) | The full show |
| [bwave.service](code/bwave.service) | Starts the show when the Pi boots |

### Show flow

```mermaid
flowchart TD
    W["Waiting at home"] -->|"stick down or press"| A["Welcome, choice 1"]
    A --> B["Choice 2"]
    B --> S["Choice said back, cards fan out (reveal 1)"]
    S --> R2["Gimmick card swings out and flips (reveal 2)"]
    R2 --> R3["Other cards spread and flip (reveal 3)"]
    R3 --> T["Thanks. Cards stay out 5 s"]
    T --> W
    A -.->|"no answer 3 times"| W
    B -.->|"no answer 3 times"| W
    A -.->|"hold press 3 s"| W
    B -.->|"hold press 3 s"| W
    R3 -.->|"hold press 3 s"| W
```

During a question, pushing up plays the question again. After 15 s with no answer, a shorter hint plays. After three tries with no answer, the machine says goodbye and goes home. Holding the stick pressed for 3 s at any time resets the round.

### Problems solved in software

- The home position was not exact. Gear play meant a servo stopped in a slightly different place depending on the direction it came from. Then card 3 could peek out from behind cards 1 and 2. Now every swing ends moving the same way. If it has to come down, it goes 25 µs past the target first.
- Reveal 2 could show the secret. The gimmick card has to swing out and flip in one move. When the flip started late, the wrong corner showed for a moment. My fix was to move the card that was in the way. I first moved two arms aside. That looked too deliberate, and a big move draws attention to the secret. The final version moves only arm 3 aside by 20°, and the flip starts at 40 % of the swing.
- The first angles for reveal 3 were guesses and the cards hit each other. The final angles come from a collision model built from the CAD sizes. The blank cards spread and flip one by one, front to back. There is a gap between them and the red card. Arm 3 stays near home because it hits the stand at +12° and −8°.
- The cards go home in reverse order, back card first, so the gimmick card hides sooner. Moving all four at once was considered and rejected because of power and risk.
- At first the stick counted a push at half its travel, and pushes happened by accident. The threshold is now about 80 % of the travel. A push counts once. The stick has to come back to the middle before the next push.

### Voice

The voice is Piper text to speech, as in Lab 3. It runs at a slower speed (1.3) for a noisy room. A short beep (440 Hz) confirms every accepted push.

I wrote the script over several rounds. Some choices behind it are below.

- "Choose **any** colour you like" makes the choice feel free.
- The machine says each choice back ("You have chosen red."). This links one choice to the next.
- A short pause comes before the exact card ("So you have chosen, the red Queen of Hearts.").
- Suit names are repeated, because some visitors do not know them in English.

The cards move in step with the voice. A `^` mark in a line in [lines.py](code/lines.py) is the moment the cards start to move. For example, the gimmick card starts its reveal on "That is why this card has a red back."

## 7. Interaction design

### Joystick

<img src="imgs/joystick_first_test.jpg" alt="The Qwiic joystick held in a hand, connected by a Qwiic cable to a Raspberry Pi with a small screen showing joystick readings. The Servo pHAT lies on the table beside it" width="420">

*The first joystick test, before it went into the box.*

The joystick is the only input. I had used it in Lab 4 and Lab 6. A push works the same in a loud room as in a quiet one. Left and right answer the questions. Up plays the question again. Down or a press starts a round.

### Box and sheet

The night before the presentation, the Pi, the speaker and the joystick lay loose beside the stand. The joystick had no support. Pushing it sideways moved the whole board. There was no time left to 3D print a holder. I had no hot glue, tape or cutter. I had ordinary glue and a small box.

So the Pi and the joystick went into the box. A printed sheet (18 × 14 cm) sits on the bottom of the box. It shows the title, the four suit names and the controls. The speaker sits in the top right corner. The sheet is in [print/box_sheet.pdf](print/box_sheet.pdf).

The sheet went through four main versions in one evening.

<img src="imgs/box_sheet_v1.png" alt="First sheet. Three numbered steps (press, listen, push), two boxes labelled Question 1 and Question 2, and a title block in the top right" width="420">

*Version 1. Numbered steps and both questions printed on the sheet.*

The first version told the visitor too much. It said there were two questions. That spoils a magic show. "Press down" was also unclear. It can mean pushing the stick down or pressing it in.

<img src="imgs/box_sheet_v2.png" alt="Second sheet. Title and the four suit names in the top right. The four directions are written around the joystick, with a separate line for pressing the stick" width="420">

*Version 2. Only basic facts. Suit names in English. All controls around the stick.*

Some visitors do not know the English suit names, so the sheet lists them. Every control sits next to the stick, so nobody has to search for it.

<img src="imgs/box_sheet_v3.png" alt="Third sheet. Title B'Wave by Pi in the bottom left with the suits in one row. Down now means start. Reset is a small footnote" width="420">

*Version 3. Down means start. Reset becomes a small footnote. Title moved to the bottom left.*

Reset was something only I needed. It moved to a footnote. The free space at the top right is for the speaker.

<img src="imgs/box_sheet_v4.png" alt="Final sheet. Title, name and a two by two grid of suits in the bottom left. Up, left, right and down labels around an empty space for the joystick" width="420">

*Version 4, used on Dec 7 and Dec 8. Suits in a 2 × 2 grid with red and black alternating. Inner outlines removed.*

The joystick is glued to the bottom of the box.

The photo at the top of this page and the one in [section 4](#4-mechanism) show the box with the final sheet.

## 8. User testing

### Plan

- Test the machine myself until all four paths work with real cards.
- Let visitors play with no instructions beyond the box sheet and the voice.
- Watch where they hesitate or do something the machine does not expect.
- Change the code or the sheet the same day, before the next test.

### Round 0. Bench tests by me (Nov 29 to Dec 6)

| What I tested | What I found | What changed |
|---|---|---|
| Poses for every stage | Home was not exact. Card 3 peeked out | One-way approach to home |
| Reveal 2 | A corner showed too early | Arm 3 moves aside by 20°, flip starts at 40 % |
| Reveal 3 | Cards hit each other and the stand | Angles from a collision model |
| Joystick | Pushes happened by accident | Threshold raised to about 80 % of the travel |
| Two choices with real cards | All four paths ended on the right card | Nothing |
| Voice on the USB speaker | Clear, no clipping. Pauses felt long | Pause 0.35 s to 0.25 s. Lower beep |

### Early tries with other people (before Dec 7)

People who tried the machine during the build gave suggestions on the reveal angles, the motion speed and the opening of the show. These fed into the angle, speed and script changes described in [section 6](#6-software).

### Round 1. Class presentation (Dec 7)

Classmates tried the machine during the class presentation. Two problems showed up.

1. The voice and sheet said to push the stick down to start. Many visitors pressed the stick in instead. Some slid it down. Pressing did nothing at the time, because a long press was the reset.
2. Many visitors pushed as soon as they heard "Push left for red". The machine only listened after the whole line had finished. Their push was lost, and they had to push again.

### Changes for the showcase (Dec 8)

- Pressing the stick now also starts a round. At home there is nothing to reset, so a press can safely mean start. Holding the stick pressed for 3 s still resets a round in progress. The press that started the round never counts as a reset.
- Left and right now count from just before "Push left for ...", during the short pause before that sentence. An answer stops the question at once. A visitor who already holds the stick to one side when listening starts is counted too.
- The show now starts on its own when the Pi is plugged in. Two beeps mean it is ready. There is no SSH and no Enter key. Holding the stick pressed for 10 s at home shuts the Pi down. Only I use this.

All three changes are in [code/show_test.py](code/show_test.py) and [code/stick.py](code/stick.py).

### Round 2. Showcase (Dec 8)

The three changes were in place. Visitors could start by sliding or pressing, and early answers counted. No new problems came up.

## 9. Final result

[Video of a full round on Google Drive](https://drive.google.com/file/d/15TLmNooMQbXpkCF62rWqxGQV9VnrEFQ8/view). It runs from the start through the two choices and the three reveals.

The finished machine runs on its own. A visitor walks up, pushes the stick down or presses it, answers two questions, and watches three reveals. The cards then go home and the machine waits for the next visitor.

## 10. How to rebuild and run it

### Build

1. Print the five parts in [cad/stl/](cad/stl/). Settings are in [BUILD_NOTES.md](BUILD_NOTES.md).
2. Glue the four swing servos into the bracket and the arms onto their horns.
3. Seat each flip servo at the end of its arm and glue it. Glue a clip onto each flip servo horn.
4. Plug the servos into the Servo pHAT using the channel table in [section 5](#5-electronics). Plug the joystick into the Qwiic port.
5. Fix the bracket to the tilted board.

The step by step bench guide for the first servo tests is in [code/README.md](code/README.md) (in Chinese).

### Software setup on the Pi

```bash
python3 -m venv /home/pi/venv
source /home/pi/venv/bin/activate
cd ~/Interactive-Lab-Hub/Final/code
pip install -r requirements.txt
python -m piper.download_voices en_US-lessac-medium --data-dir "../../Lab 3/voices"
python render_sounds.py        # makes the voice files in sounds/
```

[requirements.txt](code/requirements.txt) pins the four packages the show needs, with the versions from the working Pi. The full `pip freeze` from that Pi is in [requirements-freeze.txt](code/requirements-freeze.txt).

### Calibrate

```bash
python home.py                 # all servos go home
python poses.py                # tune every stage, saves calibration.json
python show_test.py            # run the show by hand
```

### Start on boot

```bash
sudo cp bwave.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now bwave
```

Stop the show with `sudo systemctl stop bwave` before running `poses.py` again. Otherwise two programs drive the servos at once. See the logs with `journalctl -u bwave -f`.

## 11. Reflection

### What have you learned or wish you knew at the start of the project?

At the start of this project, I spent a lot of time on trial and error. This included what design effect the final machine should have. One choice was to compromise with two reveals. The other was to go straight for three reveals. Under each path there were many more branches to try. Because I was a one-person team, I could only test the physical side in my head or in a web simulation. If I had known the final design at the start, and which designs would not work, I could have saved a lot of time. I could have used that time to polish the later parts, such as the interactions, the speeds and the angles, and make them more perfect.

### If you had $1000 to distribute to your team members, how would you distribute it? Why?

Because I was a one-person team, I would rather split the money across three parts of the project. These are research and design, development, and testing. I would give $500 to research and design, $300 to development, and $200 to testing. In development, I reused a lot from earlier in the course. This included the voice model, what I knew about motors and the joystick, the pHAT connection, and the basic knowledge of how to use the Raspberry Pi. So I did not run into many problems there. Research and design, as I said above, was full of trial and error with no tangible output. I tried many ways before I settled on this design. The visible output is only the result of development and testing. But research and design took the most time in this project, and its hidden result is the most important. Testing also found quite a few problems. Since I know this trick pretty well from a human's point of view, the speed, the order of the card swings and the angles of the flips already had answers. So testing focused more on the joystick interaction and on what the mechanical arms showed. So it deserves $200.

## 12. Team and tools

This was a solo project. Daniel Xing did the concept, the sketches, the printing, the building and all the testing.

AI tools were used for parts of the project.

- The angle and collision simulator was made by AI.
- The box sheet was made by AI.
- The printed CAD models were modified by AI from my drawings.
- The Python code was written together with AI. I set the goals, tested every change on the hardware and decided the numbers and behaviour.
- This write-up was drafted together with AI from my notes and our build history. I checked and edited it.
- The two reflection answers are my own words. AI only reordered them and translated them from Chinese to English.

Working notes kept during the build are in [DOC_NOTES.md](DOC_NOTES.md).
