# Configuration Changes

This document covers recent software changes to the config file that
are not backwards compatible. It is a good idea to review this
document when upgrading the Klipper software.

All dates in this document are approximate.

## Changes

20261018: An error in the `PID_CALIBRATE` calculations has been
corrected. Previously, the code would recommend PID values that were
twice their desired values (relative to the standard "Astrom-Hagglund
method"). The new `PID_CALIBRATE` code corrects this error and it may
produce PID values that result in fewer heating oscillations. If the
current heater control is stable then no changes are necessary. If the
printer is experiencing persistent heating oscillations then consider
running `PID_CALIBRATE` and apply the updated PID recommendations.

20260915: Support for the `TEMPERATURE_PROBE_CALIBRATE` `METHOD=tap`
parameter has been removed. Use
`TEMPERATURE_PROBE_CALIBRATE MANUAL_METHOD=tap` instead.

20260525: The internal implementation of "probe:z_virtual_endstop" has
changed. Most users will not observe a change in behavior. Previously
it was technically possible to mix "probe:z_virtual_endstop" with
other types of Z endstops and this behavior is no longer valid.

20260501: The handling of the `[probe_eddy_current]` `tap_threshold`
config option and associated `TAP_THRESHOLD` G-Code parameter has
changed. It will be necessary to recalibrate the value. See the
[eddy probe documentation](Eddy_Probe.md) for calibration directions.

20260408: The script `lib/canboot/flash_can.py` has been updated to
the most current version from
[Katapult](https://github.com/Arksine/katapult) and as such renamed to
`lib/katapult/flashtool.py`.  If you call this script directly instead
of using the existing Makefiles, you will need to change the path to
the script to `lib/katapult/flashtool.py`.

20260318: The `[probe_eddy_current]` config options `speed`,
`lift_speed`, `samples`, `sample_retract_dist`, `samples_result`,
`samples_tolerance`, and `samples_tolerance_retries` no longer apply
to probe commands using `METHOD=scan`, `METHOD=rapid_scan`, nor
`METHOD=tap`. To use different settings, supply the equivalent
`PROBE_SPEED`, `LIFT_SPEED`, `SAMPLES`, `SAMPLE_RETRACT_DIST`,
`SAMPLES_RESULT`, `SAMPLES_TOLERANCE`, or `SAMPLES_TOLERANCE_RETRIES`
parameter with the probe command.

20260318: The `[probe_eddy_current]` config option `z_offset` has been
renamed to `descend_z`. Using the old name is deprecated and it will
be removed in the near future.

20260214: The `MANUAL_STEPPER` G-Code command `STOP_ON_ENDSTOP`
parameter has changed. See the
[MANUAL_STEPPER](G-Codes.md#manual_stepper) documentation for
details. Using the previous integer values (-2, -1, 1, 2) is
deprecated and support will be removed in the near future.

20260207: The low-level i2c behavior of sx1509 and uc1701 devices has
changed. Previously an i2c error would result in a shutdown, and now
i2c errors when communicating with these devices will only generate
warnings in the log file.

20260109: The status value `{printer.probe.last_z_result}` is
deprecated; it will be removed in the near future. Use
`{printer.probe.last_probe_position}` instead, and note that this new
value already has the probe's configured xyz offsets applied.

20260109: The g-code console text output from the `PROBE`,
`PROBE_ACCURACY`, and similar commands has changed. Now Z heights are
reported relative to the nominal bed Z position instead of relative to
the probe's configured `z_offset`. Similarly, intermediate probe x and
y console reports will also have the probe's configured `x_offset` and
`y_offset` applied.

20260109: The `[screws_tilt_adjust]` module now reports the status
variable `{printer.screws_tilt_adjust.result.screw1.z}` with the
probe's `z_offset` applied. That is, one would previously need to
subtract the probe's configured `z_offset` to find the absolute Z
deviation at the given screw location and now one must not apply the
`z_offset`.

20251122: An option `axis` has been added to `[carriage <name>]`
sections for `generic_cartesian` kinematics, allowing arbitrary names
for primary carriages. Users are encouraged to explicitly specify
`axis` option now.

20251106: The status fields `{printer.toolhead.position}`,
`{printer.gcode_move.position}`,
`{printer.gcode_move.gcode_position}`, and
`{printer.motion_report.live_position}` are changing. These
coordinates used to always contain four components, but now may
contain additional components. The ordering and number of components
may change at run-time - see the
[status reference](Status_Reference.md#accessing-coordinates) for
important details. Accessing any of these coordinates in macros using
the ".e" accessor is deprecated - use something like
`{printer.toolhead.position[printer.gcode_move.axis_map.E]}` as an
alternative.

20251106: The status fields `{printer.gcode_move.homing_origin}`,
`{printer.toolhead.axis_min}`, and `{printer.toolhead.axis_max}`
currently contain four components where the fourth component is always
zero. This behavior is deprecated. In the future these coordinates may
contain only three components. For additional information see the
[status reference](Status_Reference.md#accessing-coordinates).

