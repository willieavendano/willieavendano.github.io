window.POE_SESSIONS = [
  {
    "date": "2027-01-05",
    "start": "08:13",
    "end": "09:08",
    "joey": "Sketch the Pi 3 arm with three servo axes, parallel gripper, fixed brick stop and VL53L0X. Turn in a labeled sketch and a test card for 27 correct sorts out of 30 within 10 s per cycle.",
    "gustavo": "Sketch the Pi 3 two-wheel-drive rover with USB camera, colored paper and dock, short servo-lift scoop, keeper and obstacle range sensor. Turn in a labeled sketch and a pickup-to-dock flowchart."
  },
  {
    "date": "2027-01-07",
    "start": "08:13",
    "end": "09:08",
    "joey": "Mock up the stop and gripper in cardboard if parts are late. Submit a dimensioned sensor-to-stop layout and hand-measured lengths for 2x2, 2x4 and 2x6 bricks.",
    "gustavo": "Mock up the scoop and keeper in paper or cardboard. Photograph the paper and dock colors under two lighting conditions and save labeled images for offline training if parts are late."
  },
  {
    "date": "2027-01-12",
    "start": "08:13",
    "end": "09:08",
    "joey": "Replay simulated VL53L0X distances through the length classifier while waiting for hardware. Submit a CSV with predicted and expected brick sizes and boundary cases for 2x2, 2x4 and 2x6.",
    "gustavo": "Train a paper-versus-dock color model offline from labeled images. Submit the model, a held-out confusion matrix and examples of missed detections."
  },
  {
    "date": "2027-01-20",
    "start": "08:13",
    "end": "09:08",
    "joey": "Build the base and three servo joints. Submit a photo with the axes labeled and record each joint’s free travel and any interference.",
    "gustavo": "Assemble the 2WD chassis and mount the USB camera. Submit a labeled photo and a camera frame showing the floor ahead and the scoop approach area."
  },
  {
    "date": "2027-01-26",
    "start": "08:13",
    "end": "09:08",
    "joey": "Fit the parallel jaws and fixed stop. Film a dry run showing all three brick sizes seated against the stop and held by the jaws.",
    "gustavo": "Fit the short servo-lift scoop and keeper. Film five manual loading and lifting attempts and record how many balls stay in the scoop."
  },
  {
    "date": "2027-02-04",
    "start": "08:13",
    "end": "09:08",
    "joey": "Wire the Pi 3, servo power and VL53L0X on I2C. Submit a wiring diagram, sensor detection output and a log of each servo responding individually.",
    "gustavo": "Wire the Pi 3, motor driver, USB camera, scoop servo and obstacle range sensor. Submit a wiring diagram and bench results for wheel direction, video, servo motion and range readings."
  },
  {
    "date": "2027-02-09",
    "start": "08:13",
    "end": "09:08",
    "joey": "Calibrate safe joint endpoints and record ten VL53L0X readings for each size seated at the stop, plus empty readings. Submit the raw data and proposed size thresholds.",
    "gustavo": "Run the trained color model on live USB video. Submit labeled frames of paper and dock detections under two lighting conditions and a count of false detections."
  },
  {
    "date": "2027-02-18",
    "start": "08:13",
    "end": "09:08",
    "joey": "Program approach, grip, sense and release poses. Submit the pose table and a video showing a slow cycle with each brick size.",
    "gustavo": "Calibrate approach speed, scoop lift and keeper position. Submit the settings and a ten-attempt table of pickups and balls retained through a turn."
  },
  {
    "date": "2027-02-23",
    "start": "08:13",
    "end": "09:08",
    "joey": "Connect the length classifier to the three sort positions. Log ten mixed trials with actual size, predicted size and destination.",
    "gustavo": "Set the obstacle range threshold and give stop priority over drive commands. Log trigger distance and stopping distance in five approach trials."
  },
  {
    "date": "2027-03-04",
    "start": "08:13",
    "end": "09:08",
    "joey": "Run ten timed mixed-size sorts. Log classification, placement and elapsed time per cycle, then identify the most frequent error or delay.",
    "gustavo": "Integrate paper acquisition, scoop lift and colored-dock approach. Film an end-to-end run and log five attempts with pickup, retention and docking outcomes."
  },
  {
    "date": "2027-03-09",
    "start": "08:13",
    "end": "09:08",
    "joey": "Correct the main error or delay and rerun the same ten trial conditions. Submit paired results showing accuracy and elapsed time before and after the change.",
    "gustavo": "Correct the most frequent pickup or docking failure. Repeat the five runs and include an obstacle on the route to verify the range stop. Submit paired results and a stop video."
  },
  {
    "date": "2027-03-18",
    "start": "08:13",
    "end": "09:08",
    "joey": "Run a randomized 30-sort baseline with ten bricks of each size. Submit per-trial outcomes and times against 27 correct sorts and the 10 s per-cycle limit.",
    "gustavo": "Run ten end-to-end trials under two lighting conditions. Record paper acquisition, retention and delivery to the dock, plus stop results for trials with an obstacle."
  },
  {
    "date": "2027-04-01",
    "start": "08:13",
    "end": "09:08",
    "joey": "Adjust alignment, distance thresholds or motion based on the baseline. Submit the changed setting and a ten-sort check with elapsed times.",
    "gustavo": "Adjust the color model, keeper or steering based on the baseline. Submit the changed setting and a before-and-after table under the same trial conditions."
  },
  {
    "date": "2027-04-08",
    "start": "08:13",
    "end": "09:08",
    "joey": "Retest with 30 freshly randomized bricks. Submit the raw trial log, correct-sort count and the number of cycles over 10 s.",
    "gustavo": "Retest with ten routes using varied paper positions and lighting, including obstacle trials. Submit the run log and range readings at each stop."
  },
  {
    "date": "2027-04-13",
    "start": "08:13",
    "end": "09:08",
    "joey": "Recheck remaining misses after a targeted fix. Submit the fix, retest results and a video of the full Pi 3 measure-and-sort cycle.",
    "gustavo": "Recheck remaining failures after a targeted fix. Submit a video of pickup, keeper retention and docking, plus a separate obstacle-stop clip and the retest counts."
  },
  {
    "date": "2027-04-22",
    "start": "08:13",
    "end": "09:08",
    "joey": "Run the final balanced 30-sort test and submit the signed log with actual size, destination and elapsed time per trial. Report whether at least 27 sorts were correct and every cycle took 10 s or less.",
    "gustavo": "Run the final ten-route demonstration and submit the trial log, final wiring and model settings. Report pickup, delivery and obstacle-stop results with video evidence."
  },
  {
    "date": "2027-04-27",
    "start": "08:13",
    "end": "09:08",
    "joey": "Repeat the final protocol after a cold start and any last fix. Submit the 30-row retest log, correct-sort count and slowest cycle against the 27/30 and 10 s targets.",
    "gustavo": "Repeat the ten-route protocol after a cold start and any last fix. Submit the retest log with pickup, retention, colored-dock delivery and obstacle range-stop outcomes."
  }
];
