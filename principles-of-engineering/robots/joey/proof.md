# What counts as a successful sort?

In January, sort a shuffled pile by hand. How often does the longer end face the wrong way? Now seat the same bricks against the stop, studs up and two studs across. The long dimension is the only feature the robot measures. A plate, a sloped brick and a regular brick of the same length can fool it. Keep those pieces out of this test.

1. **Separate the labels.** Use 40 training placements including empty, then 30 new placements, changing colors and reseating between trials. Plot the median distance by label. Overlapping groups mean the fixture needs work. Keep the last test set out of tuning.
2. **Separate gripping from sensing.** With the safe poses taught, test three lifts of each size. Record drops and whether the cradle reads empty after lifting. A brick on the floor also leaves an empty cradle. Watch where it goes.
3. **Run the final trial.** Download a fresh trial log. Present one brick at a time in the order shown. Start timing when the station is loaded and the operator starts the cycle. Stop when the brick has been released and the arm has returned home. Use a stopwatch to cross-check the printed time. Keep every rejection, retry and drop as a failed row. A trial that never completes misses the time goal.
4. **Report both outcomes.** The original goals are at least 27 correct physical placements in 30 attempts and every full cycle at most 10 seconds. Count correct bins and late cycles separately. Also report the number meeting both conditions. Keep the 10 g at 250 mm load result and a cold-start video alongside the table. After any changes, use a fresh order.
5. **Diagnose one miss.** Wrong label with a good grip suggests alignment or calibration. Right label with a wrong bin suggests a pose error. Right bin but late suggests excessive travel or repeated sensor reads. Change one variable and rerun the same conditions before the final test.

The optional startup service logs sensor readings without a laptop. Motion requires explicit supervised arming. For an eventual standalone demo, design a guarded physical start input with your teacher and test it separately. Unattended sorting is outside this prototype.
