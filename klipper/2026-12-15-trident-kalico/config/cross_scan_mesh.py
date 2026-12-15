# Two perpendicular rapid scans, averaged before native mesh finalization.
# For the installed Kalico ProbePointsHelper rapid-scan interface.
# SPDX-License-Identifier: GPL-3.0-or-later
import logging
import math
from klippy.extras import bed_mesh, probe


def column_order(points, reference_at_end=False):
    """Index a vertical snake, starting at the back of the leftmost column."""
    columns = {}
    limit = len(points) - int(reference_at_end)
    for index, (x, y) in enumerate(points[:limit]):
        columns.setdefault(round(x, 6), []).append(index)
    order = []
    for column, x in enumerate(sorted(columns)):
        order.extend(sorted(columns[x], key=lambda i: points[i][1],
                            reverse=not column % 2))
    if reference_at_end:
        order.append(len(points) - 1)
    return order


class CrossScanMesh:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.gcode = self.printer.lookup_object("gcode")
        self.bedmesh = self.printer.load_object(config, "bed_mesh")
        self.active = False
        self.last_result = None
        self.printer.register_event_handler("klippy:connect", self.handle_connect)

    def handle_connect(self):
        helper = self.bedmesh.bmc.probe_helper
        required = ("_start_rapid_scan", "_generate_rapid_path", "probe_points",
                    "finalize_callback", "alternate_probe_direction", "start_reverse")
        if any(not hasattr(helper, name) for name in required):
            raise self.printer.config_error(
                "cross_scan_mesh requires the Kalico rapid-scan probe interface")
        self.original_command = self.gcode.register_command("BED_MESH_CALIBRATE", None)
        self.gcode.register_command("BED_MESH_CALIBRATE", self.cmd_calibrate,
                                    desc="Average side-to-side and back-to-front rapid scans")

    def get_status(self, eventtime):
        return {"active": self.active, "last_result": self.last_result}

    def cmd_calibrate(self, gcmd):
        method = gcmd.get("METHOD", "rapid_scan").lower()
        if method == "manual":
            return self.original_command(gcmd)
        if method not in ("automatic", "rapid_scan"):
            raise gcmd.error("cross_scan_mesh supports METHOD=rapid_scan, automatic or manual")
        if self.active:
            raise gcmd.error("A cross-scan mesh is already running")
        # Both the UI's default command and explicit rapid scans use two passes.
        params = dict(gcmd.get_command_parameters())
        params["METHOD"] = "rapid_scan"
        scan_gcmd = self.gcode.create_gcode_command(
            gcmd.get_command(), gcmd.get_commandline(), params)
        selected_probe = probe.ProbeList.get_list(self.printer).get_command_probe(scan_gcmd, None)
        if selected_probe is None or not hasattr(selected_probe.mcu_probe, "begin_collect_distance"):
            raise gcmd.error("Cross-scan mesh requires a rapid-scan capable probe")
        bmc = self.bedmesh.bmc
        helper = bmc.probe_helper
        self.active = True
        self.last_result = None
        try:
            # Native code retains the adaptive bounds, grid, faulty regions,
            # profile name, probe offsets and zero-reference position.
            bmc.generate_points(scan_gcmd)
            self._include_region(scan_gcmd, bmc)
            self._scan(scan_gcmd, bmc, helper)
        except Exception:
            try:
                selected_probe.multi_probe_end()
            except Exception:
                logging.exception("Cross-scan probe cleanup failed")
            # Never leave a partial/old mesh active after a failed second pass.
            self.bedmesh.set_mesh(None)
            raise
        finally:
            self.active = False

    def _include_region(self, gcmd, bmc):
        # Optional bed-surface rectangle to measure in addition to the objects,
        # e.g. the purge strip. These are bed coordinates, not offset scan moves.
        params = gcmd.get_command_parameters()
        if "INCLUDE_MIN" not in params and "INCLUDE_MAX" not in params:
            return
        if "INCLUDE_MIN" not in params or "INCLUDE_MAX" not in params:
            raise gcmd.error("Specify both INCLUDE_MIN and INCLUDE_MAX")
        low = bed_mesh.parse_gcmd_coord(gcmd, "INCLUDE_MIN")
        high = bed_mesh.parse_gcmd_coord(gcmd, "INCLUDE_MAX")
        if bmc.radius is not None:
            raise gcmd.error("INCLUDE_MIN/MAX currently require a rectangular bed")
        full_low = bmc.orig_config["mesh_min"]
        full_high = bmc.orig_config["mesh_max"]
        for axis in range(2):
            if (not math.isfinite(low[axis]) or not math.isfinite(high[axis])
                    or not full_low[axis] <= low[axis] < high[axis] <= full_high[axis]):
                raise gcmd.error("Included region is outside the configured probeable bed")
        minimum = [min(bmc.mesh_min[i], low[i]) for i in range(2)]
        maximum = [max(bmc.mesh_max[i], high[i]) for i in range(2)]
        if minimum == list(bmc.mesh_min) and maximum == list(bmc.mesh_max):
            return
        base_counts = (bmc.orig_config["x_count"], bmc.orig_config["y_count"])
        if "PROBE_COUNT" in params:
            base_counts = bed_mesh.parse_gcmd_pair(gcmd, "PROBE_COUNT", minval=3)
        counts = [max(3, math.ceil(base_counts[i] * (maximum[i] - minimum[i])
                                  / (full_high[i] - full_low[i]))) for i in range(2)]
        if min(counts) < 4 and max(counts) > 6:
            counts = [max(4, count) for count in counts]
        bmc.mesh_min, bmc.mesh_max = minimum, maximum
        bmc.mesh_config["x_count"], bmc.mesh_config["y_count"] = counts
        bmc.mesh_config["algo"] = gcmd.get("ALGORITHM", bmc.orig_config["algo"]).strip().lower()
        bmc._verify_algorithm(gcmd.error)
        bmc._generate_points(gcmd.error, "rapid_scan")
        bmc.probe_helper.update_probe_points(bmc._get_adjusted_points(), 3)
        gcmd.respond_info("Cross-scan mesh: included extra region; bounds %s..%s, grid %dx%d"
                          % (minimum, maximum, counts[0], counts[1]))

    def _scan(self, gcmd, bmc, helper):
        points = list(helper.probe_points)
        original_callback = helper.finalize_callback
        original_alternate = helper.alternate_probe_direction
        original_reverse = helper.start_reverse
        second_order = column_order(
            points, getattr(bmc.zero_reference_mode, "name", "") == "PROBE")
        first = None

        def finalize(offsets, positions):
            nonlocal first
            if len(positions) != len(points):
                raise gcmd.error("Cross-scan mesh did not collect every target point")
            order = range(len(points)) if first is None else second_order
            aligned = [None] * len(points)
            for index, position in zip(order, positions):
                expected = (points[index][0] - offsets[0],
                            points[index][1] - offsets[1])
                if (not all(math.isfinite(v) for v in position[:3])
                        or abs(position[0] - expected[0]) > 0.001
                        or abs(position[1] - expected[1]) > 0.001):
                    raise gcmd.error("Cross-scan mesh returned an invalid or mismatched point")
                aligned[index] = tuple(position)
            if first is None:
                first = aligned
                helper.probe_points = [points[i] for i in second_order]
                gcmd.respond_info("Cross-scan mesh: pass 2/2, back-to-front columns")
                # Defer native finalization: no first-pass mesh is applied to
                # the second scan. The rapid scanner repeats at the same Z.
                return "retry"
            averaged = [(a[0], a[1], (a[2] + b[2]) / 2.0)
                        for a, b in zip(first, aligned)]
            differences = [abs(a[2] - b[2]) for a, b in zip(first, aligned)]
            result = original_callback(offsets, averaged)
            self.last_result = {
                "passes": 2, "point_count": len(points),
                "max_pass_difference": max(differences),
                "rms_pass_difference": math.sqrt(
                    sum(v * v for v in differences) / len(differences)),
            }
            message = ("Cross-scan mesh: averaged both passes; max difference %.4f mm, "
                       "RMS %.4f mm" % (self.last_result["max_pass_difference"],
                                       self.last_result["rms_pass_difference"]))
            logging.info(message)
            gcmd.respond_info(message)
            return result

        helper.finalize_callback = finalize
        helper.alternate_probe_direction = False
        helper.start_reverse = False
        gcmd.respond_info("Cross-scan mesh: pass 1/2, original side-to-side rows")
        try:
            helper.start_probe(gcmd)
        finally:
            helper.probe_points = points
            helper.finalize_callback = original_callback
            helper.alternate_probe_direction = original_alternate
            helper.start_reverse = original_reverse
            helper.results = []


def load_config(config):
    return CrossScanMesh(config)
