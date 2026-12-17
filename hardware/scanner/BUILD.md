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
| 40x80 arm (1080), 40x40 mast (1690) | McMaster, metric T-slotted framing, 8 mm slot | Order cut to length with the tapped ends listed in the BOM. Amazon 40x40 stops at 1.5 m, which is too short for the mast. |
| Base cross 4080, 2020 pieces | Amazon (European 8 mm / 6 mm slot) or McMaster | Ends tapped M5 (2020) as listed. |
| 40 mm hardened post | McMaster 6767N144 (750 long, -0.010/0) or the 6112K cut-to-length series | Cut to 704 with an abrasive wheel, chamfer both ends. The case is hard, so a hacksaw won't do. |
| SHF40 flanges (3), 6008-2RS bearings (2) | Amazon | Buy name-brand 6008-2RS if you can. |
| HGR15 rails + HGH15CA blocks | Amazon | R: buy 800, cut to 760. Z: buy 1400, cut to 1317. Cut with a thin abrasive disc, keep the factory end as the reference end and deburr. Leave the blocks on the rail (or on their plastic dummy rail) while cutting so no balls fall out. |
| Plywood hub disc and speaker seat | Home Depot or Lowe's, one 2 x 2 ft 18 mm (3/4 in) Baltic birch panel | Both circles nest on the one panel (`out/dxf/plywood_hub_disc_610x610.dxf`). Router circle jig, or jigsaw and sand to the line. |
| Steel base plate, aluminium plates | See section 2 | |
| Fasteners | Amazon metric assortments, plus McMaster for the long ones (M5 x 90, M8 x 50) | Drop-in spring-ball T-nuts for 8 mm slot (M4, M5, M6, M8) and 6 mm slot (M5). |
| Motion electronics | Amazon | BTT SKR 2 (flashed with grblHAL), TMC2209 x 2, CL57T + NEMA 23 closed loop, 74AHCT125, PSUs, E-stop. |
| Mic and interface | iSEMcon EMX-7150 (Rational Acoustics or a dealer), Behringer UMC202HD (Amazon) | See section 8. |

## 2. Flat parts

Nine flat parts. None needs a laser, waterjet or mill: every one is a rectangle from cut-to-size stock or a plywood circle, then drilling and tapping on a drill press. Each has a fab sheet (PNG, print it 1:1 as a drilling template) and a DXF, so a cutting service or a CNC mill is still an option if you'd rather. In the DXFs tapped holes are on layer DRILL_TAP at tap-drill size and clearance holes on DRILL_THRU.

| Part | Material | How to make it | Why this material holds |
|---|---|---|---|
| Hub disc 400 dia | 18 mm Baltic birch | Circle jig on the shared 2 x 2 ft panel | Carries the rim belt; the aluminium root plate above it takes the arm loads. |
| Speaker seat 290 dia | 18 mm Baltic birch | Same panel, M10 tee nuts pressed in from the top, rubber pad on top | A 445 N speaker standing at the rim stresses it to about 3 MPa (birch is good for about 40) and bends it about 0.1 mm. |
| Arm root plate 260 x 152 | 6061 bar 3/8 x 6 in (McMaster) | Saw to length, drill, 5-1/4 in (133 mm) hole saw for the bore at low speed with cutting fluid | Stays aluminium: it is what ties the arm to the hub posts. In plywood the sideways sway falls back toward 2 Hz. |
| Drive plate 432 x 250 | 6 mm (or 1/4 in) 6061, McMaster cut to size | Plain rectangle along the motor direction. Motor slots: drill both ends and file between. Boss slot: two 40 mm hole-saw cuts 12 apart. Shaft hole: 1-5/8 in hole saw | Stays aluminium: it holds tapped M10s for the post flange, the motor slots under belt tension, and a flat face 8 mm under the turning disc. |
| R carriage 240 x 200, upper hub 160 x 200, Z front and back 80 x 130 | 6 mm 6061 | McMaster cut-to-size plate or 80 x 6 bar, then drill and tap | Precision holes for rail blocks and brackets. |
| Base plate 300 x 300 | 6 mm A36 steel | McMaster cut-to-size, drill and tap | Ties the post flange, cross and standoffs. |

Hole rules used everywhere: tap drills M3 2.5, M4 3.3, M5 4.2, M6 5.0, M8 6.8, M10 8.5; clearance M3 3.4, M4 4.5, M5 5.5, M6 6.6, M8 9.0, M10 11.0. Positions +/-0.2 (centre punch from the 1:1 template, then a drill press), outline +/-0.5. The model check confirms every hole pair is at least 1.5 mm apart, every hole is at least 3 mm from an edge, and no carriage screw pokes into a rail block.

## 3. Printed parts (Bambu P2S, 256 mm bed)

Everything is in `out/PRINTED.md`: one section per part with the quantity, how it lies on the bed, extra settings, the screws that hold it and two pictures. The STL files are already turned to that orientation and sit flat, so drop them on the plate as they are. All fit the 256 mm bed; the centring gauge is two half-lap bars that print diagonally.

Defaults: PETG, 0.4 mm nozzle, 0.2 mm layers, 4 walls, 5 top and 5 bottom layers, 40 % gyroid, no supports. 100 % infill for the hub bearing housings, bearing spacer, PHI tension bar and block, and the Z nut block (listed per part).

How the printed parts are held, checked in the model:

- Screws into aluminium go into tapped holes (M3, M4) or T-nuts in the extrusion slots (M5). Every T-nut screw was checked to pass the slot lip and fill the T-nut without touching the slot floor.
- Screws across a printed clamp (boom socket, mic holder, home switches, PHI tension) end in a hex nut trap printed into the part.
- Thread-forming screws into plastic (anti-backlash nut flange, cable tray) have 2.8 or 3.5 mm pilot holes and at least 1.5 x the screw diameter of thread.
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

1. **Prep.** Cut and tap all extrusions, cut the post and rails, make the plates, print everything. Lay out the fasteners per `FASTENERS.md`.
2. **Base.** Bolt the 4080 cross, put the steel base plate on it (8 x M8 into T-nuts), fit the 4 levelling feet. Fit the base SHF40 flange (2 x M10 into the tapped base plate).
3. **Standoffs and drive plate.** M8 studs through the base plate into T-nuts, standoffs on the studs, drive plate on top with 4 x M8 flat heads. Fit the drive SHF40 under it. Slide the post through both flanges, plumb it with a level on two faces, then clamp.
4. **PHI motor.** NEMA 23 under the lobe on its 4 slots (outboard pair through the tension bar, M5 x 35), tension block, M5 x 40 tension screw into the nut in the bar. Leave it loose. Hall holder on the plate (2 x M3 x 6 into tapped holes), bare A3144 in its pocket with a drop of hot glue, flat face up.
5. **Hub.** Spacer on the post, lower bearing (Loctite 641) on the spacer, lower housing pressed on, hub disc (with the rim belt glued on and the M4 tee nuts pressed in) and the 10 mm root plate. Arm onto the root plate and disc with 6 x M6 from below. 4 x 2020 hub posts, upper bearing and housing, upper hub plate. Spin it: it should turn with one finger and have no rock.
6. **R rail.** Lay the HGR15 on the arm top over the +Y slot with M4 screws into T-nuts at 60 pitch, finger tight. Clamp a straightedge (or a 1 m level) along the rail and push the rail against it, then tighten from the middle outward. Fit the 2 blocks.
7. **R carriage.** Block screws first (one is under the mast foot), then the motor, idlers and the omega belt with its two end clamps. Tension until the belt span twangs; it should not skip when you push the carriage hard by hand with the motor powered.
8. **Mast.** 4 corner brackets hold it to the carriage plate. Square it with a machinist square on two faces (no braces: the frame model shows they add only 2 to 6 % stiffness). Z rail on the outer face (same straightedge method), Z blocks, back plate with the nut block (2 x M4 into the tapped plate, then the anti-backlash nut with 4 x M3 thread-forming), tie rods and spacers, front plate, lead screw, Z motor mount, top bearing cap (M8 into the tapped mast end). Z home mount on the mast's +Y slot under the lower +Y tie spacer: lower Z by hand until the boom is 6 mm under its lowest scan height, slide the mount up until the switch clicks against the spacer, tighten.
9. **Stays.** Outrigger under the arm tip; drill 6.5 mm down through it at 115 mm each side of the arm and fit an M6 eye bolt in each. Eye bolts on the upper hub plate sit near its outer edge so the ropes clear the plate. Wire rope with thimbles and 2 clips per end, M6 turnbuckles hooked into the tip eyes. Square once: put a level on the arm and tighten the turnbuckles evenly until the arm tip is level, with the carriage at mid-travel. Lock nuts on the turnbuckles.
10. **Boom, laser, mic.** Boom socket and boom, laser cradle (module held by 2 zip ties), mic holder (epoxy the boom into its sleeve, XLR plug in the cavity, cable out of the slot underneath) and mic. R cable tray: 1 x 1 in aluminium U channel cut to 800, on 6 printed brackets, one M4 down into each bracket shelf. R home mount at the outer end of the arm's +Y side slot: push the carriage out by hand until the plate is 5 mm past the outer scan limit, slide the mount in until the switch clicks, tighten. Route the R cables in the tray and the Z cables in the drag chain with a service loop at each end.
11. **Speaker seat.** Seat SHF40, the plywood seat (2 x M10 x 30 from below into its tee nuts) and its rubber pad. Use the two centring gauge bars to put the speaker on the axis.
12. **Ballast.** 3 plates on the cross arms (the electronics box takes the place of the 4th).

## 6. Electronics and first power-up

Follow `WIRING.md`. In short: BTT SKR 2 with grblHAL (X = R, Y = PHI in degrees, Z = Z), TMC2209 for R and Z, CL57T for PHI through a 74AHCT125 to give it 5 V step/dir. The E-stop has two NC contacts: one cuts mains to both supplies, one goes to the board's reset/E-stop input.

1. Power the board from USB only. Flash grblHAL, enter the settings from `WIRING.md`, check that each limit switch and the PHI hall show in `?` status.
2. Motors on, at low current, with belts slack. Jog each axis a few mm (or degrees) and check direction. Fix direction with `$3`, not by swapping wires.
3. Home R (outward, to the switch at the arm's outer end), then Z (down), then PHI. R goes out first so the mic can never be lowered into the stand. Set soft limits (`$20 = 1`).
4. Tension the PHI belt, raise current to the working value.

## 7. Calibration

1. **Stays and level:** done at step 9. Recheck after the first week.
2. **PHI zero:** the hall magnet sets home; measure the offset to the speaker's front with the laser locate step and store it in SpinScan.
3. **Laser offset:** the beam is 32 mm below the boom. Run SpinScan's edge pass on a flat board at a known height and store the measured offset.
4. **Sway test:** put the phone with phyphox on the mic holder, do a 10 degree PHI move at R 955, Z 1870 and time the decay to under 0.05 mm. The model predicts a 3.2 Hz sideways mode and about 7 s at 2 % damping. Set SpinScan's settle wait from this measurement.

## 8. Mic and audio interface

Recommended: **iSEMcon EMX-7150** (XLR, 19 mm body, 141 dB max SPL, needs phantom power) with a **Behringer UMC202HD**. Loop OUT 2 back into IN 2 with a short cable so REW gets a timing reference. Field separation in HALS Studio needs phase-coherent timing between points, which a loopback gives.

The **UMIK-1** works for stand checks and room checks, but as a USB mic it has its own clock and no loopback, so it can't give the timing the scans need.

## 9. Open questions

None right now. Arm and mast are settled on T-slot plus steel rails (the V-slot version is kept at commit d03c1a3), and all plates can be made by hand.
