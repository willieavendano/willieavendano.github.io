# Cleanup rover wiring

First prove that a physical stop can disconnect both the wheels and the arm while the Pi stays alive. Use a teacher-approved protected harness. Keep the rover on a stand until you have checked wheel directions and the cutoff.

```
5 V / 3 A USB-C bank → micro-B → Pi 3 → USB camera
Pi I²C → PCA9685 0x40 + VL53L0X 0x29
Pi GPIO → DRV8833 inputs → left and right motors
4 matched NiMH AA cells → fuse → latching stop ┬→ DRV8833 VM
                                              └→ servo power
Separate dry stop contact → BCM 24 and GND only
```

| Pi physical pin | BCM or rail | Connect to |
|---|---|---|
| 1 | 3.3 V | PCA9685 VCC and 3.3 V-compatible VL53L0X VIN |
| 3 / 5 | BCM 2 / 3 | SDA / SCL on both boards via the second PCA header or splitter |
| 6 | GND | PCA and sensor grounds, driver GND and pack negative at common block |
| 11 / 13 | BCM 17 / 27 | AIN1 / AIN2, left TT motor on AOUT1 / AOUT2 |
| 15 / 16 | BCM 22 / 23 | BIN1 / BIN2, right TT motor on BOUT1 / BOUT2 |
| 18 / 14 | BCM 24 / GND | Isolated normally closed stop contact. Closed to GND means RUN. Never attach battery voltage here. |
| USB A | Camera | Secure lead away from wheels. Verify device 0 before mounting. |

## Make and check each connection

1. Power the Pi from the 5 V / 3 A output alone with a short rated USB-C to micro-B cable. Check the bank stays awake. Check `vcgencmd get_throttled` under camera load. The [Pi 3 calls for a 2.5 A supply](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html).
2. With everything unplugged, verify the [DRV8833](https://www.ti.com/product/DRV8833) marking, VM, GND and both output pairs. If the board exposes nSLEEP without a pull-up, pull it high to 3.3 V per its schematic. Check each input defaults LOW, adding 10 kΩ to GND if needed. Use a prepared motor with a 100 nF ceramic across its terminals for noise suppression. Have the teacher handle any missing headers or terminations.
3. Four matched rechargeable NiMH cells provide nominal 4.8 V. Charge outside the holder in the matching charger. Check full-charge and loaded voltage against **both** motors and servo limits. Check the holder, plugs and leads for documented current capability. The holder switch alone is insufficient. Use a protected, enclosed latching DC cutoff and a separate isolated sensing contact. Size the fuse to protect the weakest part. Consider 3 A only if every upstream component is rated accordingly. Measure motor current with a current-limited bench supply under teacher supervision. If a start or jam could exceed the actual driver's capability, change the drive hardware before running. Never hold a wheel stalled.
4. Feed VM and both servo power pairs from the switched distribution block with a polarized 470–1000 µF, ≥10 V capacitor, plus to the switched positive. The red wires take power, brown/black return to the block. Use signal-only leads from PCA channel 0 for lift and 1 for keeper. Leave PCA V+ unconnected with this harness. Join all grounds while keeping the Pi and motor positives isolated. Never use a breadboard or thin logic jumpers for motor current.
5. With the actuator battery disconnected, enable I²C. Install `i2c-tools` and run `i2cdetect -y 1` with control programs stopped. Check for 29 and 40. Verify 3.3 V bus pull-ups and the real carrier pinout against the [sensor reference](https://www.pololu.com/product/2490) and [PCA wiring](https://learn.adafruit.com/16-channel-pwm-servo-driver/hooking-it-up).
6. Test the cutoff with a meter and no loads. Repeat on a stand with a spotter and one motor connected at a time. Check both the independent power cut and the software stop. After any stop, switch the pack off, clear the area, inspect the mechanism and restart the control program before rearming. Do not restore power while old commands could still be active.

## Set up the lane

Use a closed, flat floor area with matte walls and foam stops. No ledges, people, animals or trailing leads. Start with one brightly colored 25–35 mm paper ball weighing at most 5 g and a different saturated dock color. Keep the camera on the floor area. Put a 300 × 200 mm card backboard behind a 300 × 180 mm flush-entry tray. Mark the lip position on the floor. At the calibrated stop, the lip must overhang the tray, with room for the wheels to coast.

Measure from the **sensor face** to the leading edge in every pose. Set the obstacle distance above that maximum plus worst measured coast distance and at least 20 mm spare. The software starts at 120 mm. Increase it as needed and retrain the dock at least 20 mm farther away. Verify against dark and pale boxes in five tests. A missing reading, including 8190, must stop a real run. Bring walls closer if needed to obtain reliable returns. A single forward sensor misses low and side obstacles. Watch every turn and keep the entire rear path clear.
