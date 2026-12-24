# Analysis

The numbers come from the check run of `blender/build_edith.py`. Lengths are mm. x is the wearer's left, y goes from the front face to the ears, z is up. Nothing has been printed or measured on a real part.

## Checks that pass
| Check | Result |
|---|---|
| Electronic parts against printed parts, open and folding | 0 collisions |
| Electronic parts against each other | 0 collisions |
| Printed parts against each other, 0° to 90° in 5° steps | 0 collisions. The hinge click bump touches on purpose (0.18 mm³) |
| Camera view of 98.3°, arms open | Clear |
| Light path: screen, macro lens, cover glass, eye | Clear on both sides |
| Hinge wires, every 5° from 0° to 90° | Never pinched. Smallest gap 0.75 mm |
| Wires inside the front and arms | Clear of the plastic |
| All 9 meshes closed, one piece each, no self-intersections | 0 problems |
| Walls of at least 1.2 mm | Met, except the snap hooks (1.0 mm, as you asked) |

## Targets that are not met
| Target | Result |
|---|---|
| Fold to 95° | Stops at 90°, or the arms hit the display housings |
| Printed weight of 100 g or less | 105 g before supports |
| Equal weight left and right | Left arm 65 g, right arm 35 g |
| Looks like normal glasses | No. The camera bump is large and the front is thick |
| Charges while the camera runs | No. Turn the camera switch off. The Luckfox uses 268 to 329 mA and the charger gives about 100 mA |
| Main switch rated for the current | Too close. 452 to 577 mA before any sound, and the switch is rated for 500 mA |

## Overall size
192.7 wide, 189.3 deep, 65.0 high, open. Each arm is 12.0 thick and 24.8 high. The battery pods are 9.8 thick.

## Weight, grams
| Group | Electronics and lenses | Print | Total |
|---|---|---|---|
| Front | 24.4 | 59.0 | 83.4 |
| Left arm | 36.7 | 28.2 | 64.9 |
| Right arm | 17.3 | 18.1 | 35.4 |
| Wires |  |  | 3.0 |
| **Whole glasses** |  | **105.2** | **186.6** |

Published weights: XIAO, antenna, camera, battery and MT3608. The other bought parts are estimates.

## Balance
Centre of mass: 13.3 to the left, 59.6 behind the front, 2.3 below the lens centre line.

| Rests on | Grams |
|---|---|
| Nose | 119 |
| Left ear | 50 |
| Right ear | 15 |

This assumes the nose carries weight 20 behind the front and the ears where the arms bend (132.6). Wires are left out.

## Battery current, all on
| Load | mA from the battery | Source |
|---|---|---|
| XIAO, Wi-Fi on | 100 | Seeed wiki |
| Luckfox with camera | 268 to 329 | 175 to 215 mA at 5.1 V, measured by a user on a Pico Mini B; boost efficiency assumed 90% |
| Two screens with backlight | 76 to 140 | Waveshare panel sheet: 8 to 10 mA, plus 30 to 60 mA for the backlight |
| Two amps, silent | 5 | 2.4 mA each, Analog Devices |
| Two mics | 3 | Estimate |
| **Total, silent** | **452 to 577** | Speakers and Wi-Fi bursts add to this |

| State | Run time |
|---|---|
| Everything on, camera streaming | 1.3 to 1.7 hours |
| Luckfox on but no camera running | 2.4 to 3.0 hours |

Uses 840 mAh, 90% of it usable. These are estimates. Measure the real current with a multimeter in series with the battery.

## Charging
- The XIAO charges at about 100 mA, so 840 mAh takes about 8 to 9 hours with the main switch on and the camera switch off.
- The Luckfox is on the same line through the MT3608. It takes 268 to 329 mA from the batteries, more than the charger gives. **If the camera switch is left on, the batteries drain while plugged in.**
- The camera switch is on top of the left arm, behind the mute switch. It sits in the wire to MT3608 IN+ and carries only the Luckfox current, below its 500 mA rating.
- With it off, the glasses also run without the camera for roughly 3 to 4 hours.

## Snap hooks
Bending strain 2.5% (1.5 × thickness × overhang ÷ length²). Print the hook test before the full set.
