# SOP-P14: Centrifugal Pump P-14 Operations & Relief Maintenance

## sec-1: Operating Envelope & Pressure Limits
Centrifugal Pump P-14 serves the North Basin Station 4 primary transfer header.
Normal continuous discharge pressure operates between 85 PSI and 110 PSI at a
nominal flow rate of 420 GPM. Control room SCADA raises a P2-High warning alarm
at 115 PSI and triggers a mandatory P1-Critical shutdown threshold at 120 PSI.
The mechanical spring-loaded relief valve PRV-140 cracks open at 124 PSI to
protect downstream piping from rupture. Whenever relief valve PRV-140 is removed
or serviced, technicians must install two fresh flange gaskets (part GSK-14) and
torque all eight flange bolts in a star pattern to 45 ft-lbs. Never bypass or
shim PRV-140 during active pumping operations under any shift condition.

## sec-2: Emergency Overpressure Lockout-Tagout
If Pump P-14 discharge pressure exceeds 120 PSI or relief valve PRV-140 sticks
under load, execute immediate emergency depressurization and lockout-tagout:
1. Trip motor breaker MCC-14 from the local safety disconnect or SCADA panel.
2. Close suction isolation valve IV-14A fully to stop fluid feed into the casing.
3. Slowly crack casing vent bleed valve BV-14 to divert pressure to the sump tank
   until the local Bourdon gauge reads 0 PSI for at least 60 continuous seconds.
4. Apply personal padlock and danger tag to breaker MCC-14 and verify zero voltage.
5. Open a P1-Critical maintenance work order specifying PRV-140 inspection and
   2x GSK-14 gasket replacement before authorizing any restart attempt.

## sec-3: Mechanical Seal Inspection & Cavitation Mitigation
Pump P-14 uses dual cartridge mechanical seal MS-14C cooled by a filtered Plan 11
recirculation flush. Maintain seal flush flow at or above 1.5 GPM and verify
net positive suction head (NPSH) margin stays at least 6 feet above vapor pressure.
Audible gravel-like rattling or erratic suction pressure indicates cavitation;
throttle discharge valve DV-14 slightly and clean suction strainer STR-14B.
Bearing housing vibration measured on the drive end must remain below 4.5 mm/s
RMS; readings above 6.0 mm/s RMS require scheduled bearing assembly swap BRG-14.
