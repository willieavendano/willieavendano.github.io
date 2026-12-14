"""scoopbot: a small paper-collecting robot lab for the Raspberry Pi 3.

Read the files in this order:

  config.py       every pin, channel and tunable number, in one place
  vision.py       learn a colour from samples, find it in a frame, score it
  body.py         the safety layer: arming, kill switch, watchdog, safe moves
  cycle.py        the one autonomous cycle, written as plain steps
  sim.py          a pretend robot and arena so everything runs on a laptop
  hardware.py     the real Pi drivers (only imported on the robot)
  calibration.py  load, check and save the two calibration files
  calibrate.py    the guided hardware calibration
"""
