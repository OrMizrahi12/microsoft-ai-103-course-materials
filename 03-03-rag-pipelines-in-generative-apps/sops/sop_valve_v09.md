# SOP-V09: Automated Bypass Valve V-09 Actuator Calibration & Fail-Safe Testing

## sec-1: Pneumatic Actuator Spec & Stroke Timing
Automated Bypass Valve V-09 regulates pressure relief across the West Bypass Loop
using a spring-return pneumatic diaphragm actuator controlled by smart positioner
POS-09E. Supply clean, dry instrument air regulated strictly between 60 PSI and
65 PSI; supply pressure below 55 PSI causes sluggish throttling and hunting.
Under normal 4-20 mA control signals, full valve travel from 0% closed to 100%
open completes in 4.0 seconds. Valve V-09 is configured fail-closed via internal
spring return so any loss of electrical signal or instrument air shuts the bypass.

## sec-2: Quarterly Fail-Safe Stroke Verification
Every 90 days, instrumentation technicians must verify fail-closed safety timing
for Bypass Valve V-09 during a scheduled low-flow maintenance window:
1. Place loop controller LIC-09 in manual test mode and notify shift operations.
2. Energize quick-exhaust test solenoid SOL-09 to dump actuator air pressure.
3. Measure stem travel from 100% open to full seat contact; closure must complete
   in 2.5 seconds or less with zero binding across the stroke.
4. Confirm closed limit switch LS-09C illuminates solid green on SCADA before
   re-arming solenoid SOL-09 and returning controller LIC-09 to auto cascade.

## sec-3: Packing Gland Leak & Stem Alignment
Inspect the PTFE chevron stem packing on Valve V-09 monthly during line pressure
checks at 110 PSI; acceptable external leakage is zero visible weep or vapor.
If minor weeping appears along the stem, tighten packing gland nuts PK-09 evenly
in 1/6-turn alternating increments while watching actuator friction on POS-09E.
Never over-torque packing nuts beyond 18 ft-lbs because excessive friction delays
emergency fail-closed closure. Replace the full stem and packing kit STK-09 if
leakage persists after two adjustments or if stem scoring is detected.
