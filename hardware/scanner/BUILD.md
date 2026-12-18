# SpinScan Scanner: build guide

This is the build-readiness pack for the compact scan-only rig: the arm turns round a fixed post, the speaker stays still and the mic moves in R (radius), Z (height) and PHI (rotation). Everything here is generated from, or checked against, the CadQuery model in `cad/`. Rebuild with `xvfb-run -a python build.py --checks` after any change.

| File | What it is |
|---|---|
| `out/BOM.md`, `out/bom.csv` | Every bought, made and printed part with quantity, supplier note and estimated price |
| `out/SHOPPING.md` | The BOM split by store (McMaster-Carr, Amazon, Home Depot / Lowe's, plus the motor kit, laser and mic sources) |
| `out/FASTENERS.md` | Every screw, nut, T-nut and washer, joint by joint, with a shopping summary. Screws that hold printed parts come straight from the model, where each was traced through its holes |
| `out/PRINTED.md`, `out/drawings/printed/*.png` | Every printed part: quantity, how it lies on the bed, settings, its screws, a picture as printed and in place |
| `out/FAB.md`, `out/drawings/fab/*.png`, `out/dxf/fab/*.dxf` | Flat parts: outline, every hole with its tap or clearance callout, ordinate dimensions |
| `out/WIRING.md`, `out/drawings/wiring_block_diagram.png` | Electronics, every connection, grblHAL settings, cable routing |
| `out/CHECKS.md` | Clearances, travel, hole spacing, solid overlaps of every part pair, screw paths, stiffness model (FEM) and settle times |
| `out/step/`, `out/stl/` | Assembly and per-part STEP for Fusion (machine position), STL for every printed part already turned to its print orientation |
| `out/drawings/*.png` | General arrangement sheets |

## 1. Where to buy

You named McMaster-Carr, Amazon, Home Depot and Lowe's. Prices in the BOM are estimates: McMaster and Amazon pages can't be read automatically, so check each price when you order.

| Group | Store | Notes |
|---|---|---|
| 40x40 mast (1690) | McMaster, metric T-slotted framing, 8 mm slot | Order cut to length with the tapped end listed in the BOM. Amazon 40x40 stops at 1.5 m, which is too short for the mast. |
| 40x80 arm (1080) | Amazon 4080 European profile, 8 mm slot (1200 or 1500 length, cut to 1080), or McMaster cut to length | The cheaper Amazon bar is fine here: the arm's stiffness comes from the 40x80 section, and the rail is set straight against a straightedge, not against the bar. Check the bar is not twisted before you cut it (lay it on a flat table, no rock). |
| Base cross 4080, 2020 pieces | Amazon (European 8 mm / 6 mm slot) or McMaster | Ends tapped M5 (2020) as listed. |
| 40 mm HOLLOW hardened post | McMaster 5964K54 (hollow linear shaft, 40 mm OD, 26 mm bore, 1000 long, -0.025/0) | Cut to 694 with an abrasive wheel and chamfer both ends inside and out. The case is hard, so a hacksaw won't do. Then grind the cable window (section 2). The bore is the cable way for the whole rig, so a solid shaft will not do. The price was not readable when this was written: check it before you order. |
| SHF40 flanges (3), 6008-2RS bearings (2) | Amazon | Buy name-brand 6008-2RS if you can. |
| HGR15 rails + HGH15CA blocks | Amazon | R: buy 800, cut to 760. Z: buy 1400, cut to 1317. Cut with a thin abrasive disc, keep the factory end as the reference end and deburr. Leave the blocks on the rail (or on their plastic dummy rail) while cutting so no balls fall out. |
| Plywood hub disc and both speaker seats | Home Depot or Lowe's, one 2 x 2 ft 18 mm (3/4 in) Baltic birch panel | All three circles nest on the one panel (`out/dxf/plywood_hub_disc_610x610.dxf`). Router circle jig, or jigsaw and sand to the line. |
| Steel base plate, aluminium plates | See section 2 | |
| Fasteners | Amazon metric assortments, plus McMaster for the long ones (M5 x 90, M8 x 50) | Drop-in spring-ball T-nuts for 8 mm slot (M4, M5, M6, M8) and 6 mm slot (M5). |
| Motion electronics | Amazon | BTT SKR 2 (flashed with grblHAL), TMC2209 x 2, CL57T + NEMA 23 closed loop (buy the kit without a supply), 74AHCT125, one 24 V 10 A enclosed desktop supply, DC jack, fuse, relay, E-stop, RP2040-Zero and MPU-6050 (GY-521) for the sway sensor. Check the SKR 2 is in stock and is not a first-batch "Rev A" board before you buy anything that depends on it; any grblHAL board with 3 axes and an external-driver header does the same job. |
| Mic and interface | Dayton Audio EMM-6 (already owned for this build; Parts Express or Amazon, about $70, if you need one), Behringer UMC202HD (Amazon) | See section 8. |
| Camera | Amazon | Any 1080p USB webcam with a 1/4-20 tripod thread in its foot (Logitech C920 class). Fixed focus, or autofocus you can switch off, so it does not hunt while the mic moves. Plus a 3 m USB 2.0 extension with a slim moulded plug, a small powered USB hub with a 5 V input, and a 24 V to 5 V 3 A converter to feed it. A webcam you already own saves about $60. |
| Straps, felt | Amazon, Home Depot | Two 25 mm cam-buckle straps about 3 m long (not ratchet straps: they crush veneer), adhesive felt and foam tape for rattles. |

## 2. Flat parts

Ten flat parts. None needs a laser, waterjet or mill: every one is a rectangle from cut-to-size stock or a plywood circle, then drilling and tapping on a drill press. Each has a fab sheet (PNG, print it 1:1 as a drilling template) and a DXF, so a cutting service or a CNC mill is still an option. It is the better option for the three plates that carry rail blocks (R carriage, Z front, Z back): a laser or waterjet shop holds the block hole patterns to about 0.1 mm, so the blocks drop on without filing, for roughly the price of the cut-to-size plate. Send the DXFs and ask for 6 mm 6061; tap the holes yourself. In the DXFs tapped holes are on layer DRILL_TAP at tap-drill size and clearance holes on DRILL_THRU.

| Part | Material | How to make it | Why this material holds |
|---|---|---|---|
| Hub disc 400 dia | 18 mm Baltic birch | Circle jig on the shared 2 x 2 ft panel | Carries the rim belt; the aluminium root plate above it takes the arm loads. |
| Speaker seat 290 dia | 18 mm Baltic birch | Same panel, M10 tee nuts pressed in from the top, rubber pad on top. 22 mm centre hole. Route the cable groove (12 wide, 9 deep) in the top from the centre hole out past the rim, and the two strap grooves (28 wide, 3 deep) across the underside 70 mm each side of centre | A 445 N speaker standing at the rim stresses it to about 3 MPa (birch is good for about 40) and bends it about 0.1 mm. The grooves leave 9 mm of plywood under the cable and 15 mm over the straps. |
| Small seat 150 dia | 18 mm Baltic birch | Same panel, same tee nuts, centre hole and cable groove, no strap grooves | For cabinets narrower than about 250 mm, so the mic can reach the underside. A small speaker is light enough to hold with one strap round the cabinet and seat. |
| Arm root plate 260 x 152 | 6061 bar 3/8 x 6 in (McMaster) | Saw to length, drill, 5-1/4 in (133 mm) hole saw for the bore at low speed with cutting fluid | Stays aluminium: it is what ties the arm to the hub posts. In plywood the sideways sway falls back toward 2 Hz. |
| Drive plate 432 x 250 | 6 mm (or 1/4 in) 6061, McMaster cut to size | Plain rectangle along the motor direction. Motor slots: drill both ends and file between. Boss slot: two 40 mm hole-saw cuts 12 apart. Shaft hole: 1-5/8 in hole saw | Stays aluminium: it holds tapped M10s for the post flange, the motor slots under belt tension, and a flat face 8 mm under the turning disc. |
| R carriage 240 x 200, upper hub 160 x 200, Z front and back 80 x 130 | 6 mm 6061 | McMaster cut-to-size plate or 80 x 6 bar, then drill and tap | Precision holes for rail blocks and brackets. |
| Base plate 300 x 300 | 6 mm A36 steel | McMaster cut-to-size, drill and tap, 27 mm centre hole (step drill or hole saw) | Ties the post flange, cross and standoffs. The centre hole is the cable way. |

Hole rules used everywhere: tap drills M3 2.5, M4 3.3, M5 4.2, M6 5.0, M8 6.8, M10 8.5; clearance M3 3.4, M4 4.5, M5 5.5, M6 6.6, M8 9.0, M10 11.0. Positions +/-0.2 (centre punch from the 1:1 template, then a drill press), outline +/-0.5. The model check confirms every hole pair is at least 1.5 mm apart, every hole is at least 3 mm from an edge, and no carriage screw pokes into a rail block.

Two more cuts make the cable way (see `WIRING.md`, "Cable routing"):

- **Base cross:** drill 25 mm straight down through the long 4080 at its centre, in line with the base plate's centre hole (step drill or hole saw; it passes through the profile's centre web). Deburr and press in the printed bushing from below.
- **Post window:** a slot 14 wide and 40 tall through one wall of the post, centred 553 mm above the floor (482 mm above the post's bottom end). Mark it, then plunge a 1 mm cut-off disc in a rotary tool along both long sides and across the ends; finish with a small grinding stone. The case is about 2 mm deep and file-hard, so a drill or file will not start it. Round the edges and snap the printed saddle over it: no cable may touch bare ground steel. When you clamp the post, turn the window to face PHI 0 (+X).

## 3. Printed parts (Bambu P2S, 256 mm bed)

Everything is in `out/PRINTED.md`: one section per part with the quantity, how it lies on the bed, extra settings, the screws that hold it and two pictures. The STL files are already turned to that orientation and sit flat, so drop them on the plate as they are. All fit the 256 mm bed; the centring gauge is two half-lap bars that print diagonally.

Defaults: PETG, 0.4 mm nozzle, 0.2 mm layers, 4 walls, 5 top and 5 bottom layers, 40 % gyroid, no supports. 100 % infill for the hub bearing housings, bearing spacer, PHI tension bar and block, and the Z nut block (listed per part).

How the printed parts are held, checked in the model:

- Screws into aluminium go into tapped holes (M3, M4) or T-nuts in the extrusion slots (M5). Every T-nut screw was checked to pass the slot lip and fill the T-nut without touching the slot floor.
- Screws across a printed clamp (boom socket, mic holder, home switches, PHI tension) end in a hex nut trap printed into the part.
- Thread-forming screws into plastic (anti-backlash nut flange, cable tray, pulley guard, sway sensor board) have 2.8 or 3.5 mm pilot holes and at least 1.5 x the screw diameter of thread.
- The home switches mount on slotted holes and the mounts slide in their T-slot, so both homes are set by sliding the mount, not by drilling.

Print `TEST_bearing_fit_coupon` first, with exactly the settings you will use for the housings (see section 4).

## 4. Fits

| Joint | Fit | How |
|---|---|---|
| 6008 outer ring in printed housing | Light press | Print the coupon (rings 67.9 to 68.3). Pick the ring that a bearing presses into by hand with firm thumb pressure. Set `Hub.pocket_dia` in `cad/scanner_cad/params.py` to that ring (default 68.1) and rebuild. Lower housing: press in. Upper housing: one step looser so the outer ring can slide axially (thermal and length float). |
| 6008 inner ring on the 40 mm post | Line-to-line (shaft -0.010/0, ring bore -0.012/0) | Slides on with a light tap. Lower bearing: Loctite 641 (removable retainer) and it sits on the printed spacer, which carries the arm weight. Upper bearing: Loctite 641 on the inner ring too, since its outer ring floats. |
| Post in SHF40 flanges | Clamp | Clean, oil-free; tighten the clamp screw to the flange maker's torque. Set the seat flange height with the 300 mm seat plate level. |
| Rails on T-slot | Located by a straightedge | See step 5. |
| Boom in socket | Slit clamp | One M3 across the slit. |

Torques (into T-nuts or tapped aluminium): M3 1 N.m, M4 2.5 N.m, M5 5 N.m, M6 8 N.m, M8 15 N.m. M10 into the 6 mm tapped drive plate: 12 N.m maximum, with Loctite 243 (only 6 mm of thread). M10 into the seat's tee nuts: 10 N.m.

## 5. Assembly order

1. **Prep.** Cut and tap all extrusions, cut the post and grind its cable window, drill the cable hole in the long base 4080, cut the rails, make the plates, print everything. Lay out the fasteners per `FASTENERS.md`.
2. **Base.** Bolt the 4080 cross, put the steel base plate on it (8 x M8 into T-nuts), fit the 4 levelling feet. Press the cable bushing up into the 4080's centre hole from below. Fit the base SHF40 flange (2 x M10 into the tapped base plate).
3. **Standoffs and drive plate.** M8 studs through the base plate into T-nuts, standoffs on the studs, drive plate on top with 4 x M8 flat heads. Fit the drive SHF40 under it. Slide the post through both flanges with its cable window facing PHI 0 (+X, the direction the arm points at home), plumb it with a level on two faces, then clamp. Push a pull string (or a length of stiff wire) down the bore and out through the bushing now, and leave it there.
4. **PHI motor.** NEMA 23 under the lobe on its 4 slots (outboard pair through the tension bar, M5 x 35), tension block, M5 x 40 tension screw into the nut in the bar. Leave it loose. Hall holder on the plate (2 x M3 x 6 into tapped holes), bare A3144 in its pocket with a drop of hot glue, flat face up. Pulley guard over the motor pulley: its two legs stand on the ends of the tension bar (2 x M3 x 22 thread-forming), so it moves with the motor when you tension the belt.
5. **Hub.** Spacer on the post, lower bearing (Loctite 641) on the spacer, lower housing pressed on, hub disc (with the rim belt glued on and the M4 tee nuts pressed in) and the 10 mm root plate. Arm onto the root plate and disc with 6 x M6 from below. 4 x 2020 hub posts, upper bearing and housing, upper hub plate. Spin it: it should turn with one finger and have no rock. Snap the saddle over the post's cable window (reach in between the hub posts) and tie it with 2 zip ties.
6. **R rail.** Lay the HGR15 on the arm top over the +Y slot with M4 screws into T-nuts at 60 pitch, finger tight. Clamp a straightedge (or a 1 m level) along the rail and push the rail against it, then tighten from the middle outward. Fit the 2 blocks.
7. **R carriage.** Block screws first (one is under the mast foot), then the motor, idlers and the omega belt with its two end clamps. Tension until the belt span twangs; it should not skip when you push the carriage hard by hand with the motor powered.
8. **Mast.** 4 corner brackets hold it to the carriage plate. Square it with a machinist square on two faces (no braces: the frame model shows they add only 2 to 6 % stiffness). Z rail on the outer face (same straightedge method), Z blocks, back plate with the nut block (2 x M4 into the tapped plate, then the anti-backlash nut with 4 x M3 thread-forming), tie rods and spacers, front plate, lead screw, Z motor mount, top bearing cap (M8 into the tapped mast end). Z home mount on the mast's +Y slot under the lower +Y tie spacer: lower Z by hand until the boom is 6 mm under its lowest scan height, slide the mount up until the switch clicks against the spacer, tighten.
9. **Stays.** Outrigger under the arm tip; drill 6.5 mm down through it at 115 mm each side of the arm and fit an M6 eye bolt in each. Eye bolts on the upper hub plate sit near its outer edge so the ropes clear the plate. Wire rope with thimbles and 2 clips per end, M6 turnbuckles hooked into the tip eyes. Square once: put a level on the arm and tighten the turnbuckles evenly until the arm tip is level, with the carriage at mid-travel. Lock nuts on the turnbuckles.
10. **Boom, laser, mic.** Boom socket and boom, laser cradle (module held by 2 zip ties), mic holder (epoxy the boom into its sleeve, XLR plug in the cavity, cable out of the slot underneath) and mic. R cable tray: 1 x 1 in aluminium U channel cut to 800, on 6 printed brackets, one M4 down into each bracket shelf. R home mount at the outer end of the arm's +Y side slot: push the carriage out by hand until the plate is 5 mm past the outer scan limit, slide the mount in until the switch clicks, tighten. Camera: its bracket on the Z front plate above the sensor tray (2 x M3 x 10 into the tapped holes near the plate's top edge), the webcam on the shelf with a 1/4-20 x 3/8 in screw up into its tripod thread (no longer, or it bottoms), lens toward the mic, its lead tied in the shelf groove. Sway sensor: MPU-6050 board on the pad on the mic holder's side (2 x M3 x 6 thread-forming, chip side out), its board tray on the Z front plate above the boom socket (2 x M3 x 8 into the tapped holes) with the RP2040-Zero pressed in. Route the R cables in the tray and the Z cables in the drag chain with a service loop at each end.
11. **Cables through the post.** The seven arm cables (R motor, Z motor, R home, Z home, the sensor board's 4-core lead that also carries the laser, the mic, and the camera's USB extension; the PHI motor and its hall sensor are on the fixed side and stay out of the post) go as one bundle: from the electronics box along the base arm, up through the bushing, up the bore, out of the window over the saddle, and across to the clamp on top of the arm 86 mm from the axis. Pull them up with the string, one or two at a time, plugs taped flat (the mic cable goes through with its plug left off and is soldered afterwards; the USB extension's type A plug should pass the window at a slant, and if it will not, cut the extension and rejoin its four wires and shield after threading). The USB extension ends at the R carriage, where the camera's own lead plugs into it. Leave about 340 mm of free bundle between the saddle and the arm clamp, wrap that length in loose spiral wrap (no tape or zip ties inside the hub), then close the clamp (M5 x 14 into a T-nut in the arm's top slot, 2 zip ties). That hanging length is the rotary joint: it twists as the arm turns. Turn the arm slowly by hand to +185 and to -185 degrees from home and watch it: the bundle must wrap part-way round the post without going tight and without a loop reaching a hub post. Lengthen or shorten at the clamp until it does, then mark the bundle at the clamp. The speaker cable goes up the same bore, on past the window, and out of the top.
12. **Speaker seat.** Seat SHF40, then feed the speaker cable through the seat's centre hole and fit the plywood seat (2 x M10 x 30 from below into its tee nuts) with the cable groove pointing to the speaker's back (-X). Lay the cable in the groove, rubber pad on top (slit it over the groove). Use the two centring gauge bars to put the speaker on the axis. Strap it down: each strap runs in its groove under the seat, up both sides and over the top of the cabinet, with a felt pad under the buckle. Snug, not tight. Without straps a tall narrow speaker tips at a push of only a few kg at mid height (figures in `CHECKS.md`); with them it cannot leave the seat. Cabinets narrower than about 250 mm go on the 150 mm seat instead.
13. **Ballast.** 3 plates on the cross arms (the electronics box takes the place of the 4th).
14. **Rattle hunt.** Before the first scan, play a slow 20 Hz to 500 Hz sweep through the speaker at scan level and listen and feel along the rig: cable tray, drag chain, stays, turnbuckle lock nuts, ballast plates, E-stop box. Anything that buzzes gets felt, foam tape or a zip tie. A buzz is distortion in every measurement.

## 6. Electronics and first power-up

Follow `WIRING.md`. In short: BTT SKR 2 with grblHAL (X = R, Y = PHI in degrees, Z = Z), TMC2209 for R and Z, CL57T for PHI through a 74AHCT125 to give it 5 V step/dir. One enclosed 24 V 10 A desktop supply powers everything through a DC jack, so there is no mains wiring to do. One USB cable runs from the PC to a small powered hub in the box, which carries the board, the sensor adapter and the camera. The E-stop has two NC contacts: one releases the relay that feeds 24 V to the drivers, one goes to the board's reset/E-stop input. The CL57T runs on 24 to 48 V; at 24 V the PHI motor has less top speed than at 36 V, which this rig never uses (PHI moves are a few degrees at a time).

1. Power the board from USB only. Flash grblHAL, enter the settings from `WIRING.md`, check that each limit switch and the PHI hall show in `?` status.
2. Motors on, at low current, with belts slack. Jog each axis a few mm (or degrees) and check direction. Fix direction with `$3`, not by swapping wires.
3. Home R (outward, to the switch at the arm's outer end), then Z (down), then PHI. R goes out first so the mic can never be lowered into the stand. Set soft limits (`$20 = 1`).
4. Tension the PHI belt, raise current to the working value.

## 7. Calibration

1. **Stays and level:** done at step 9. Recheck after the first week.
2. **PHI zero:** the hall magnet sets home; measure the offset to the speaker's front with the laser locate step and store it in SpinScan.
3. **Laser offset:** the beam is 32 mm below the boom. Run SpinScan's edge pass on a flat board at a known height and store the measured offset.
4. **Sway test:** the sway sensor on the mic holder does this now (no phone needed). Do a 10 degree PHI move at R 955, Z 1870 and log the sensor: read the sway frequency and how long it takes to fall under 0.25 mm. The model predicts a 3.1 Hz sideways mode and about 3.6 s at 2 % damping. 0.25 mm is the target because it is a quarter of the +/-1 mm position tolerance the scan needs, and 0.25 mm of sway at 3 Hz moves the mic far too slowly to matter inside one sweep.
5. **Settle by sensor:** SpinScan starts each sweep when the sensor has read under the threshold for 0.3 s, instead of waiting a fixed time. 0.25 mm of sway at 3.2 Hz is about 10 mg peak, and the MPU-6050's noise in the 2 to 8 Hz band is about 1 mg, so the threshold is well clear of the noise. Small moves (most of a scan is 20 to 50 mm steps) settle in about a second, so the average wait should come out near 1 s instead of 3.6 s: roughly an hour saved on a 1,500-point scan. Keep a fixed 3.6 s wait as the fallback if the sensor does not answer, and a 10 s timeout that flags the point. The sensor-side firmware is in `firmware/sway_sensor/` (not yet run on hardware); the SpinScan side is not written yet.
6. **Motor noise floor:** with the speaker silent, record the mic twice at a typical scan position: motors enabled and holding (`$1 = 255`), then motors released (set `$1 = 25` for the test so they let go after a move, then put it back). If holding adds hiss or whine above the room's noise floor, lower the R and Z hold current, keep StealthChop on (see `WIRING.md`), and as a last resort let SpinScan drop R and Z enable during each sweep. PHI stays enabled: the closed-loop driver is silent when still but will hunt if its tuning is too stiff, which this test also shows.
7. **Z speed:** the 1310 mm TR8x2 screw whips near 300 rpm (its first bending speed, pinned at both ends). The Z max rate is set to 400 mm/min (200 rpm). If you hear it sing at any height, lower the rate; do not raise it.
8. **Mic 90 degree calibration:** on the side shell the mic points at the speaker (0 degree calibration file). On the top and bottom caps the mic lies across the sound's direction, so SpinScan must apply the mic's 90 degree calibration file there. For a small-capsule mic like this the difference is small below about 5 kHz and grows to a few dB by 20 kHz (typical figures, not measured on this mic). Order the mic with both files, or measure the difference once against a tweeter on axis and at 90 degrees.
9. **Approach direction:** have SpinScan reach every PHI angle moving the same way (overshoot by 2 degrees and come back when a move goes the other way), so belt stretch and tooth backlash always sit on the same side. Order scan points so most moves are small.
10. **Camera:** the webcam on the Z carriage looks along the boom, so the mic tip and the part of the cabinet it is approaching are in view at every angle and height. Use it three ways: watch the first pass of every new speaker live (above all the close woofer pass, where the mic stops 8 mm from the cone), keep one still per scan point with the data so an odd measurement can be checked afterwards, and record the whole scan as a time-lapse. The laser's red dot shows in the picture, which makes the locate step easy to confirm. SpinScan's side of this (live view, a still per point, recording) is not written yet; until then any webcam viewer or OBS does the live view and recording. Repeat the motor noise-floor test (step 6) with the camera streaming and not streaming: USB next to the mic cable for 4 m should add nothing, and this proves it. For a view of the whole rig, stand a second webcam outside the floor circle and plug it into the PC; it needs nothing from the rig.
11. **Mark the floor:** the arm tip sweeps a circle of about 1.1 m radius. Tape that circle on the floor and keep feet, stands and cables outside it.

## 8. Mic and audio interface

Recommended: **Dayton Audio EMM-6** (XLR, 6 mm electret capsule, needs phantom power, comes with its own calibration file; about $70) with a **Behringer UMC202HD**. Loop OUT 2 back into IN 2 with a short cable so REW gets a timing reference. Field separation in HALS Studio needs phase-coherent timing between points, which a loopback gives.

The EMM-6 is what most DIY speaker measurements are made with, and at scan distances (30 mm and more from the cabinet) it has plenty of headroom. Its limit is level: about 127 dB SPL. The near-field bass pass puts the mic 8 mm from a woofer cone, where a loud sweep can pass that, so run that pass 10 to 15 dB quieter than the scan (SpinScan should check the recorded peak and warn). The mic holder is modelled for a 21 mm body; measure yours and change `Boom.mic_body_dia` in `params.py` before printing the holder if it differs. Buy the calibrated version from a seller that gives 0 and 90 degree files if you can (see section 7, step 8).

Upgrade: **iSEMcon EMX-7150** (19 mm body, 141 dB max SPL, about $340). Worth it only if the close woofer pass turns out to be level-limited or you want lower distortion at high SPL. In `params.py` set `Boom.mic_body_dia` to 19, `mic_len_exposed` to 112 and `tube_len` to 248 (the comment there says the same), rebuild and reprint the holder.

The **UMIK-1** works for stand checks and room checks, but as a USB mic it has its own clock and no loopback, so it can't give the timing the scans need.

## 9. Open questions

Arm and mast are settled on T-slot plus steel rails (the V-slot version is kept at commit d03c1a3), and all plates can be made by hand. Things that could not be confirmed from here and that you should check before ordering:

- **Hollow post price.** McMaster 5964K54 exists (40 mm OD, 26 mm bore, 1000 long, hardened), but its price could not be read. The BOM carries $180 as a guess.
- **EMM-6 body size.** The holder is modelled for a 21 mm body, from memory. Measure the mic you have (body diameter where it enters the holder, about 25 mm from the plug end) and set `Boom.mic_body_dia` before printing the holder.
- **SKR 2 stock.** Not verified. Any grblHAL board with three axes and a spare step/dir output works with the same wiring.
- **Cable twist length.** 340 mm of free bundle inside the hub is a starting figure from geometry, to be trimmed on the machine at assembly step 11.
- **Sway sensor firmware.** Written but never run on hardware.
- **Camera USB plug through the post window.** By its size it should pass at a slant; not tried. The fallback is to cut and rejoin the extension.
- **Camera software.** Live view, a still per point and recording in SpinScan are not written.
