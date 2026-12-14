## March 4 · Set up a camera station

Finish your ten timed sorts first. Support the arm, switch off its actuator supply and keep it off throughout this lab. Use a **separate white mat** next to the robot, outside its reach. Clamp a stable stand to the table. Secure the GC0307 board on an insulating pad with its lens pointing straight down. Tie the cable to the stand, clear of the arm. Plug its USB lead into the Pi 3. Use steady, diffuse light and keep faces and hands out of the image.

From the extracted `joey/code` folder, use a separate Python environment. The regular arm simulator still runs without OpenCV.

```bash
python3 -m venv .vision
source .vision/bin/activate
python -m pip install -r requirements-vision.txt
python vision.py demo
```

Open `data/vision/demo.png`. Which measurement stays almost constant as a brick rotates? The cross marks the center and the line follows the long edge. A square has no unique long edge. The demo uses generated rectangles and leaves your real model untouched. Reopen the environment with `source .vision/bin/activate` in each new terminal.

## March 9 · Teach the three sizes

```bash
python vision.py train
```

1. Use brightly colored standard bricks on the blank mat. Try red, blue and green **in every size**. Avoid white, gray, black and transparent pieces. The program uses color to find the outline. Only the dimensions determine the size label.
2. Follow the shuffled prompts. Place one brick studs up, remove your hand and press Enter. Turn or reposition it before every shot. Complete five placements of each size, 15 total. Keep the camera fixed.
3. Look in the printed evidence folder. In each numbered mask the brick should appear as a single white shape on black. If the short edge is under 20 pixels, lower the stand while keeping a whole 2×6 visible. If the mask includes shadows or other objects, fix the lighting and clear the mat. Restart training after any change to camera height.
4. Inspect `data/vision/model.json`. For each label, the program learns the median short edge in pixels and the median ratio of long to short edge. Expect ratios near **1, 2 and 3**. A match must be within 0.30 of one learned ratio and within 20% of its width. The class must be unique.

If the camera will not open, close other camera programs, check the cable and try `python vision.py train --camera 1` if it is the second video device. Use the same index for scoring. If training fails, rerun it successfully before scoring. A failed training run leaves the previous model in place.

## April 1 and 8 · Test with new placements

```bash
python vision.py score
```

Use fresh positions and colors for the 30 shuffled trials, ten per size. Change the angle as well as the position. End with three checks when prompted. Clear the mat, then show two **separated** bright bricks, then show one partly outside the frame. Each should produce `reject`.

- Aim for **27/30** correct sizes and **3/3** control rejects. A rejected single brick counts as a miss. The script writes `results.csv`, a copy of the model, masks and labeled pictures to a new score folder. Keep both runs if you change a setting and repeat.
- Compare the size score with your sensor-only holdout. Which method handles rotation better? Can a 2×4 plate fool the camera? Two touching bricks can also look like one. This method cannot measure height or recognize arbitrary LEGO parts.
- If time is short, keep the scheduled arm trials first. Add the camera score and one failure image filename to your April 8 tracker notes. A camera result never counts as a physical sort.

## April 13 · Plan a pickup

Read the center coordinates in pixels from the top-left corner. Positive x goes right, positive y goes down. For a long brick, the angle runs clockwise from the image horizontal, modulo 180°. The CSV leaves the angle blank for a square.

Mark a grid on paper and measure the pixel distance between two points 50 mm apart. Use the scale to predict a third point, then check it with a ruler. For a later supervised pickup, align the camera with the fixed cradle, retrain there and compare both sensors on the same placements. Use a paper diagram to decide when to hold for a mismatch. The current arm has no independent wrist rotation. Keep the cradle and the existing taught pickup pose for the powered demonstration. The vision script has no motor commands.
