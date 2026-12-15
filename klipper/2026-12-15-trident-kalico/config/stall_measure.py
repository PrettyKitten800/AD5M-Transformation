# Probe opposite physical gantry stops via TMC2209 StallGuard to measure true XY travel.
# SPDX-License-Identifier: GPL-3.0-or-later
import logging
from klippy.extras.homing import Homing, HomingMove


class StallMeasure:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.gcode = self.printer.lookup_object("gcode")
        self.gcode.register_command(
            "STALL_MEASURE_TRAVEL",
            self.cmd_STALL_MEASURE_TRAVEL,
            desc="Measure XY gantry travel spans via StallGuard against opposite stops",
        )

    def _probe_axis(self, axis_idx, speed, retract, safe_other_pos=None):
        toolhead = self.printer.lookup_object("toolhead")
        kin = toolhead.get_kinematics()
        other_idx = 1 - axis_idx

        if safe_other_pos is not None:
            pos = list(toolhead.get_position())
            pos[other_idx] = safe_other_pos
            toolhead.manual_move(pos, 50.0)
            toolhead.wait_moves()

        rail = kin.rails[axis_idx]
        hi = rail.get_homing_info()
        rmin, rmax = rail.get_range()
        endstops = rail.get_endstops()
        if not hi.use_sensorless_homing or not endstops:
            raise self.printer.command_error(
                "Axis %s is not configured for sensorless homing"
                % ("XY"[axis_idx],)
            )

        home_pos = hi.position_endstop
        target = rmin if hi.positive_dir else rmax
        retract_sign = 1.0 if hi.positive_dir else -1.0

        hstate = Homing(self.printer)
        try:
            hstate._set_homing_accel(hi.accel, pre_homing=True)
            hstate._set_homing_current("xy"[axis_idx], pre_homing=True)
            hstate._reset_endstop_states(endstops)

            movepos = list(toolhead.get_position())
            movepos[axis_idx] = target
            hmove = HomingMove(self.printer, endstops)
            trigpos = hmove.homing_move(movepos, speed, probe_pos=True)

            cur = list(toolhead.get_position())
            cur[axis_idx] = max(
                rmin, min(rmax, trigpos[axis_idx] + retract_sign * retract)
            )
            toolhead.manual_move(cur, speed)
            toolhead.wait_moves()
        finally:
            try:
                hstate._set_homing_current("xy"[axis_idx], pre_homing=False)
            except Exception:
                logging.exception("Failed restoring run_current after STALL_MEASURE_TRAVEL")
            try:
                hstate._set_homing_accel(hi.accel, pre_homing=False)
            except Exception:
                logging.exception("Failed restoring accel after STALL_MEASURE_TRAVEL")

        return home_pos, trigpos[axis_idx], abs(trigpos[axis_idx] - home_pos)

    def cmd_STALL_MEASURE_TRAVEL(self, gcmd):
        eventtime = self.printer.get_reactor().monotonic()
        print_stats = self.printer.lookup_object("print_stats", None)
        if print_stats is not None:
            pstate = print_stats.get_status(eventtime).get("state")
            if pstate in ("printing", "paused"):
                raise gcmd.error("Run STALL_MEASURE_TRAVEL with the printer idle")

        axis = gcmd.get("AXIS", "XY").upper()
        if axis not in ("X", "Y", "XY"):
            raise gcmd.error("AXIS must be X, Y, or XY")
        speed = gcmd.get_float("SPEED", 20.0, minval=5.0, maxval=60.0)
        retract = gcmd.get_float("RETRACT", 5.0, minval=1.0, maxval=20.0)
        rehome = gcmd.get_int("REHOME", 1, minval=0, maxval=1)

        toolhead = self.printer.lookup_object("toolhead")
        kin = toolhead.get_kinematics()
        homed = kin.get_status(eventtime).get("homed_axes", "")
        if any(a not in homed for a in "xyz"):
            self.gcode.run_script_from_command("G28")

        pos = list(toolhead.get_position())
        if pos[2] < 10.0:
            pos[2] = 10.0
            toolhead.manual_move(pos, 15.0)
            toolhead.wait_moves()

        x_min, x_max = kin.rails[0].get_range()
        y_min, y_max = kin.rails[1].get_range()
        hi_y = kin.rails[1].get_homing_info()

        measured_x_mid = None
        if "X" in axis:
            safe_y = (y_max - 25.0) if hi_y.positive_dir else (y_min + 25.0)
            safe_y = max(y_min + 5.0, min(y_max - 5.0, safe_y))
            hx, tx, span_x = self._probe_axis(
                0, speed, retract, safe_other_pos=safe_y
            )
            measured_x_mid = 0.5 * (hx + tx)
            gcmd.respond_info(
                "StallGuard X travel: home=%.3f -> opposite_stall=%.3f mm (total span = %.3f mm)"
                % (hx, tx, span_x)
            )

        if "Y" in axis:
            if measured_x_mid is not None:
                safe_x = measured_x_mid
            else:
                safe_x = max(x_min + 20.0, min(x_max - 20.0, x_min + 80.0))
            hy, ty, span_y = self._probe_axis(
                1, speed, retract, safe_other_pos=safe_x
            )
            gcmd.respond_info(
                "StallGuard Y travel: home=%.3f -> opposite_stall=%.3f mm (total span = %.3f mm)"
                % (hy, ty, span_y)
            )

        if rehome:
            self.gcode.run_script_from_command("G28 X Y")


def load_config(config):
    return StallMeasure(config)
