# What counts as a delivery?

For the first build, collect one brightly colored, loosely crumpled piece of clean paper in a bounded lane. A known dock color stands in for the bin location. This lets you test pickup and navigation separately before trying scattered scraps or more rooms. A color match cannot identify arbitrary trash.

1. **Prove the stop first.** On a stand, open the stop loop and verify the wheel outputs cease. Test actual power removal independently. In the lane, approach an empty cardboard box from five positions. Record starting speed, detection distance and remaining clearance. Require five stops without contact. A failed stop ends the run.
2. **Prove vision.** Use separate photos for training and testing. Include paper alone, dock alone, both and neither. For each target record true detections, misses, false alarms and left/center/right mistakes. Change the lighting and repeat. Report a failure even when the other target was right.
3. **Prove pickup.** Mark the starting point and move the ball left, center and right. In ten tries record how often it gets on the scoop and stays on through a turn. If the ball is pushed ahead, flatten the entry edge or reduce approach speed. If the camera loses it, check the camera tilt and capture threshold.
4. **Prove delivery.** Run ten independent routes, five in each of two lighting conditions. Use a fresh vision score for the current lighting. Vary the starting heading and ball position. Record the actual pickup, retention through the turn and final resting place inside the tray. A human touch, collision, timeout or drop outside the tray fails that delivery. Keep failure videos.
5. **Proposed April target.** Deliver at least 8 of 10 without help within 120 seconds per route and pass all five separate stop tests. Count a protective stop as a successful stop, never a delivery. After a cold start repeat the full protocol. These targets give the open-ended pitch measurable criteria.

Use the advance from one paper ball to two as an extension only after the single-object trial works. New rooms, arbitrary objects, stairs and unattended operation are outside this build.
