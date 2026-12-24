# EDITH glasses: assembly guide

The video is [EDITH_assembly.mp4](EDITH_assembly.mp4). It is also split into [part 1, assembly](part1_assembly.mp4), and [part 2, folding, charging and use](part2_in_use.mp4). Each step below has the matching picture.

## Read before you start

- **5.0 V first.** Set the MT3608 to 5.0 V with a multimeter **before** you connect the Luckfox. A higher voltage can destroy it.
- **Battery polarity.** Red is +, black is −. Check with a multimeter before every battery joint. Reversed polarity destroys the boards and can start a fire.
- **Match the two batteries.** They are wired in parallel. Charge both fully, and check that their voltages are within 0.05 V of each other, before you join them. If not, a large current flows from one to the other.
- **Solder the battery wires last**, one wire at a time, and never let the bare ends touch.
- **Test everything before you close the arms.**
- **The cover glass is very thin and sits near your eye.** Put clear film on it, or use a thin clear plastic sheet of the same size.
- **Measure your parts first.** Print the fit gauge and push each part through it. See [PRINT_NOTES.md](../print/PRINT_NOTES.md).
- **Main switch:** all the current goes through it, close to or above the 500 mA rating of an SS-12D00. Use one rated for 1 A or more.

**Order to follow.** The video closes each arm in its own chapter so that you can see it clearly. When you build, leave both inner plates **off** until step 4 is finished, because the wires that cross the hinges must be soldered inside the arms.

You need: 30 AWG silicone wire in different colours, a fine soldering iron, a multimeter, UV glue or clear nail polish, thin foam tape, and a thin plastic tool for opening hooks.

---

## All parts

![All parts](step_0_all_parts.png)

1. Lay out the 9 printed parts and check them against the picture.
2. Remove all support material. Look closely at the V-groove around the lenses, the channel above them, and the hinge sockets.
3. Try each electronic part in its place without glue. Nothing should need force.
4. Try the hooks and hinges once while everything is empty.

No soldering in this step.

---

## Step 1: Front frame

![Front frame](step_1_front_frame.png)

1. Put each optician lens in its groove, from the front.
2. Slide each macro lens, in its ring, into its holder.
3. Slide each 18 × 18 mm cover glass up into its 45° slot. Fix it with a small drop of UV glue or clear nail polish.
4. Solder the wires to both screens.
5. Put each screen in its corner pocket, **facing the nose**.
6. Lay the wires in the channel above the lenses. Leave at least 60 mm of extra wire at both ends for the arms.
7. Press the front face on until all 6 hooks click.

| From | To | Colour |
|---|---|---|
| Both screens SCL | Right hinge (to XIAO D8) | Amber |
| Both screens SDA | Right hinge (to XIAO D10) | Pink |
| Both screens DC | Right hinge (to XIAO D2) | Grey |
| Right screen CS | Right hinge (to XIAO D1) | Brown |
| Left screen CS | Right hinge (to XIAO D5) | Olive |
| Both screens VCC, RST and BL | Right hinge (to XIAO 3V3) | Red |
| Both screens GND | Right hinge (to GND) | Black |

These wires only pass through the front, from the right hinge to the left hinge:

| Wire | Colour |
|---|---|
| BCLK | Blue |
| WS | Purple |
| Amp data (DIN) | Teal |
| Mic data (SD) | Green |
| TX | Red |
| RX | Orange |
| Battery + before the switch | Dark red |
| Battery + after the switch | Dark red |
| Mic 3.3 V, after the mute switch | Orange |
| 3V3 | Red |
| GND | Black |

**Warning:** mark the two dark red wires with tape. One comes before the main switch and one after it.

---

## Step 2: Right temple

![Right temple](step_2_right_temple.png)

1. Stick the antenna flat on the outer wall, on its rail.
2. Put in the right amp.
3. Push the XIAO's USB-C **down** into the charging hole first, then click its top end in under the small foot.
4. Clip the antenna cable onto the XIAO's U.FL socket.
5. Put in the main power switch, with its lever up through the slot.
6. Put in mic 2, with its port at the small hole in the outer wall.
7. Solder the wires in the table, except the battery.

![Speaker and battery in the inner plate](step_2b_right_battery.png)

8. Press the speaker into its frame on the inner plate, facing the ear.
9. Put the battery in the pod behind the ear, with a little foam tape. Pull its two leads through the neck, over the speaker. Do not connect them yet.
10. Click the battery cover on (4 hooks).

![Inner plate going onto the arm](step_2c_right_closing.png)

11. The inner plate goes on like this, but only at the end of step 4.

| From | To | Colour |
|---|---|---|
| Right battery + | Main switch IN | Dark red |
| Main switch OUT | XIAO BAT+ pad | Dark red |
| Main switch OUT | Right amp VIN | Dark red |
| Right battery − | GND | Black |
| GND | XIAO BAT− pad and GND, right amp GND, mic 2 GND | Black |
| XIAO D0 | Right amp BCLK, mic 2 SCK | Blue |
| XIAO D3 | Right amp LRC, mic 2 WS | Purple |
| XIAO D4 | Right amp DIN | Teal |
| XIAO D9 | Mic 2 SD | Green |
| Mic 3.3 V (from the mute switch, through the hinge) | Mic 2 VDD and L/R | Orange |
| Right amp + and − | Right speaker | Grey in the video |
| Right amp SD | 330 kΩ resistor, see below | |

**Check the resistor first.** Your wiring plan sends it to GND, which probably will not select the right channel. 330 kΩ to **VIN** is more likely to be correct. Test it on the bench: SD should measure between 0.77 and 1.4 V. Details are in [REPORT.md](../blender/REPORT.md).

Leave the amp's GAIN pin and the XIAO's 5V pin unconnected.

**Warning:** check battery polarity.

---

## Step 3: Left temple

![Left temple](step_3b_left_temple.png)

1. Focus the camera lens by hand and test the picture **before** it goes in.
2. Flash the microSD card, put it in the Luckfox and test the board on the bench.
3. Solder five wires to mic 1, then put it in **first**, from below, with its port under the sound hole.

![Camera going into its bump](step_3_left_camera.png)

4. Slide the camera up into its bump, with the lens in the window.
5. Turn the ribbon cable back towards the arm. Bend it gently and do not crease it. Then snap on the camera cover (4 hooks).
6. Push the ribbon into the Luckfox CSI socket, then put in the Luckfox.
7. Put in the MT3608. **Set it to 5.0 V before its output is connected to the Luckfox.**
8. Put in the left amp. Then put in the mic mute switch (front slot) and the camera power switch (rear slot), with both levers up.
9. Solder the wires in the table, except the battery.

![Speaker and battery in the inner plate](step_3c_left_battery.png)

10. Press the speaker into its frame on the inner plate.
11. Put the battery in the pod behind the ear and pull its leads through the neck. Do not connect them yet.
12. Click the battery cover on (4 hooks).

| From | To | Colour |
|---|---|---|
| Left battery + | Main switch IN (through both hinges) | Dark red |
| Left battery − | GND | Black |
| Main switch OUT (through the hinges) | Camera switch IN, left amp VIN and SD | Dark red |
| Camera switch OUT | MT3608 IN+ | Dark red |
| GND | MT3608 IN−, left amp GND, mic 1 GND and L/R | Black |
| MT3608 OUT+ (5.0 V) | Luckfox VBUS | Purple |
| MT3608 OUT− | Luckfox GND | Black |
| XIAO D6 (TX) | Luckfox RX | Red |
| XIAO D7 (RX) | Luckfox TX | Orange |
| XIAO D0 | Left amp BCLK, mic 1 SCK | Blue |
| XIAO D3 | Left amp LRC, mic 1 WS | Purple |
| XIAO D4 | Left amp DIN | Teal |
| XIAO D9 | Mic 1 SD | Green |
| XIAO 3V3 | Mute switch IN | Red |
| Mute switch OUT | Mic 1 VDD, and mic 2 through the hinges | Orange |
| Left amp + and − | Left speaker | Grey in the video |

**Warnings:** 5.0 V setting, battery polarity, and test before closing. You cannot reach the trim screw or the microSD card without taking off the inner plate.

---

## Step 4: Hinges

![Hinges](step_4_hinges.png)

1. Pass the 16 right wires through the open middle of the right hinge and into the arm.
2. Hold the arm straight, spread its two hinge tabs slightly, and push until the cone pins click into the sockets.
3. Do the same on the left with its 11 wires.
4. Leave about 10 mm of slack in the arm, as a small loop. Put black heat-shrink over each bundle, loosely.
5. Solder the wires to the boards, using the tables in steps 2 and 3.
6. Fold and open each arm slowly and watch the wires. They must never be pulled tight.
7. With a multimeter, check that there is no short between battery + and GND, 5 V and GND, or 3V3 and GND.
8. Connect the batteries: − first, then +.
9. **Do the full test in step 7 now, with the arms still open.**
10. If everything works, press the inner plates on. Six hooks click on each arm.

| From | To |
|---|---|
| 16 wires from the front | XIAO, main switch and mic 2 |
| 11 wires from the front | Left arm boards |

**To open an arm again:** press a thin tool into each small window and lift the plate a little at a time.

---

## Step 5: Open and fold

![Open and fold](step_5_open_and_fold.png)

1. Fold the **left** arm first.
2. Fold the **right** arm on top of it.
3. To open, move the **right** arm first, then the left.

The arms stop at 90°. Do not push them further. No soldering in this step.

---

## Step 6: Charging

![Charging port under the right arm](step_6_charging_port.png)

1. Turn the main switch **ON**. The batteries cannot charge when it is off.
   Turn the camera switch **OFF**. It is the rear lever on the left arm. The Luckfox uses more than the charger gives, so the batteries drain if it is on.
2. Plug a USB-C cable into the hole **under** the right arm.
3. Charging takes about 8 to 9 hours. The orange light turns off when it is full.

![Charging path](step_6b_charging.png)

Power path: charger → XIAO → BAT+ pad → main switch → both batteries. The left battery is reached through the wire in the hinges.

**Warning:** do not wear the glasses while they charge, and do not leave them charging unattended. No soldering in this step.

---

## Step 7: Power on and use

![Power on and use](step_7_power_on_and_use.png)

1. Slide the main switch on, then the camera switch.
2. Check the XIAO's 3.3 V, then the Luckfox's 5.0 V.
3. Check both screens. The text must be **mirrored in the code**, because the 45° glass flips it.
4. Check both speakers, both mics, the mute switch, the camera switch and the camera.
5. Look through each cover glass. If the text is blurred, the lens-to-screen distance is wrong for your lens. Measure its focal length and change `LENS_SCREEN` in `blender/parts_dimensions.yaml`.
6. After 10 minutes, feel both arms. If one is hot, switch off and find out why.

Power path: batteries → main switch → XIAO → 3.3 V → screens and mics. Also batteries → main switch → camera switch → MT3608 → 5 V → Luckfox.
