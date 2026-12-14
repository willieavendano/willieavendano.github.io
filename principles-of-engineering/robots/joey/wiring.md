# BrickSort wiring

**Two independent supplies share a ground.** Put the physical cutoff in reach of a second person. Use a school-approved, pre-assembled, fused low-voltage distribution harness with separate servo signal leads. Leave the arm supported and the servo supply disconnected during setup.

```
Pi micro-USB ← 5.1 V / 2.5 A adapter
Pi 3V3, GND, SDA, SCL ──┬── PCA9685 logic
                         └── VL53L0X carrier
PCA signals 0 / 1 / 2 / 3 → yaw / shoulder / elbow / jaw
5 V brick → fuse → latching cutoff → servo distribution
Supply negative ── servo returns ── common logic ground
```

| From | To | Check before energizing |
|---|---|---|
| Pi pin 1 · 3.3 V | PCA VCC, VL53L0X VIN | Confirm a 3.3 V compatible carrier. Leave PCA V+ empty with the split harness. |
| Pi pin 3 · BCM 2 | SDA on both boards | Use the second PCA I²C header or a 3.3 V splitter. |
| Pi pin 5 · BCM 3 | SCL on both boards | Both bus lines must idle at about 3.3 V. |
| Pi pin 6 · ground | Both logic grounds and negative of servo supply | Return motor current directly to the distribution block. |
| PCA signals 0–3 | Orange, yellow or white lead on each labelled channel | Match the **S** marking. Check pin order with the board disconnected. |
| Protected 5 V block | Each servo red to +, black/brown to − | Check polarity and continuity at every unplugged socket. |

## First power with the teacher

1. Use a factory-enclosed [5 V, 10 A brick](https://www.adafruit.com/product/658). Keep all mains connections factory finished. Use a low-voltage harness rated for the source with protected branches. The teacher must check the **DC** switch rating, connector, wire, polarity and fuse against the weakest component. A 7.5 A main fuse is only a candidate for a suitably rated harness. Never raise a fuse rating to cure trips. Never carry servo current on Dupont jumpers, a breadboard, or through the Pi. A [split servo power board](https://www.servocity.com/servo-power-board-assembled-with-pins-and-male-servo-leads/) illustrates the separate feed. Check per-channel and total ratings.
2. With all power off, check that positive rails are isolated. Put a correctly polarized 470–1000 µF, ≥10 V capacitor across the switched actuator rail at the block. If the plugs, ratings or protection are uncertain, stay with simulation until the teacher supplies a compatible assembly.
3. Power only the Pi. Enable I²C and scan once with motion programs stopped. Expect 29 and 40 in hexadecimal. A PCA may also answer at 70. If either board is missing, shut down before moving wires. Try each alone. Keep XSHUT and GPIO1 on the range board disconnected.
4. With no horns attached, test the cutoff using a meter, then one unloaded servo. Confirm the cutoff removes actuator voltage while the Pi stays up. Reconnect only with power off. Center each shaft, mark it, shut down the actuator supply and attach the horn. Support links when power is removed. After a crash cut power first and clear PWM before rearming.
5. With a spotter at the cutoff, test a single 10 µs nudge. Record the direction and pulse. Stop for buzzing, hot wiring, resets or slipping. Check `vcgencmd get_throttled` for Pi power warnings. Correct the source of a voltage drop before adding load.

Compare your board labels against [Adafruit's PCA9685 wiring](https://learn.adafruit.com/16-channel-pwm-servo-driver/hooking-it-up), [the VL53L0X carrier reference](https://www.pololu.com/product/2490) and [Pi power requirements](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html). Do not assume that an unbranded board has the same regulator or pin order.
