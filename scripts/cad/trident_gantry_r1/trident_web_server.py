"""Shared Browser 3D Workspace HTTP server for AD5M Voron Trident + BFI-VT Gantry (`R1`).

Serves the interactive Three.js 3D annotation & inspection workspace on
http://127.0.0.1:8767 (separate from R8 toolhead on 8765)
and persists user 3D pin annotations, component offsets, and snapshots into
outputs/AD5M_VoronTrident_Gantry_R1/.
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import subprocess
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

REPO = Path(__file__).resolve().parents[3]
WEB_DIR = REPO / "scripts" / "cad" / "gantry_r1" / "web_workspace"
NODE_MODULES_DIR = REPO / "scripts" / "cad" / "r8_web_workspace" / "node_modules"
BUILDER_PY = REPO / "scripts" / "cad" / "trident_gantry_r1" / "build_trident_gantry_r1.py"
FREECAD_PYTHON = Path(r"C:\Program Files\FreeCAD 1.1\bin\python.exe")

OUT_DIR = REPO / "outputs" / "AD5M_VoronTrident_Gantry_R1"
MESH_DIR = OUT_DIR / "parts"
MANIFEST_PATH = OUT_DIR / "manifest.json"
REPORT_PATH = OUT_DIR / "validation.json"
NOTES_PATH = OUT_DIR / "gantry_shared_notes.json"
SNAPSHOT_PATH = OUT_DIR / "gantry_user_snapshot.png"

HOST = "127.0.0.1"
PORT = int(os.environ.get("TRIDENT_WEB_PORT", "8767"))

_LOCK = threading.Lock()
_REBUILD_STATE: dict[str, object] = {
    "status": "idle",
    "last_error": None,
    "started_at": None,
    "finished_at": None,
}


def build_manifest_payload() -> dict:
    parts = [
        {"id": "Ref_AD5M_Frame", "label": "AD5M Steel Frame (Ref)", "stl": "/meshes/Ref_AD5M_Frame.stl", "color": "#4f5966", "opacity": 0.25, "uses_dz": False, "movable": False},
        {"id": "Ref_Rails_Blocks", "label": "3x 300mm MGN12H Rails (2x Y + Bare Front X) & Blocks", "stl": "/meshes/Ref_Rails_Blocks.stl", "color": "#cfd6df", "opacity": 0.95, "uses_dz": False, "movable": False},
        {"id": "Ref_Motors_48mm", "label": "NEMA17 48mm XY Motors", "stl": "/meshes/Ref_Motors_48mm.stl", "color": "#262930", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "Ref_Pulleys_Bearings", "label": "20T Pulleys, F695/20T Idlers & Pins", "stl": "/meshes/Ref_Pulleys_Bearings.stl", "color": "#e2e8f0", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "Ref_Belt_A", "label": "Belt A (Upper-Cross / Right Lower)", "stl": "/meshes/Ref_Belt_A.stl", "color": "#ef4444", "opacity": 0.95, "uses_dz": False, "movable": False},
        {"id": "Ref_Belt_B", "label": "Belt B (Upper / Left Drive)", "stl": "/meshes/Ref_Belt_B.stl", "color": "#eab308", "opacity": 0.95, "uses_dz": False, "movable": False},
        {"id": "Ref_Toolhead_StealthBurner", "label": "StealthBurner Toolhead (Ref, Nozzle Z=307.7mm)", "stl": "/meshes/Ref_Toolhead_StealthBurner.stl", "color": "#38bdf8", "opacity": 0.24, "uses_dz": False, "movable": True},
        {"id": "VT_Right_YRail_Spacer_Front", "label": "Right Y-Rail 16.5mm Spacer Front (+X, 4 Holes)", "stl": "/meshes/VT_Right_YRail_Spacer_Front.stl", "color": "#2563eb", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_Right_YRail_Spacer_Mid", "label": "Right Y-Rail 16.5mm Spacer Mid (+X, 4 Holes)", "stl": "/meshes/VT_Right_YRail_Spacer_Mid.stl", "color": "#0ea5e9", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_Right_YRail_Spacer_Rear", "label": "Right Y-Rail 16.5mm Spacer Rear (+X, 4 Holes)", "stl": "/meshes/VT_Right_YRail_Spacer_Rear.stl", "color": "#0284c7", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_Left_YRail_Spacer_Front", "label": "Left Y-Rail 6.5mm Spacer Front (-X, 4 Holes)", "stl": "/meshes/VT_Left_YRail_Spacer_Front.stl", "color": "#14b8a6", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_Left_YRail_Spacer_Mid", "label": "Left Y-Rail 6.5mm Spacer Mid (-X, 4 Holes)", "stl": "/meshes/VT_Left_YRail_Spacer_Mid.stl", "color": "#0d9488", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_Left_YRail_Spacer_Rear", "label": "Left Y-Rail 6.5mm Spacer Rear (-X, 4 Holes)", "stl": "/meshes/VT_Left_YRail_Spacer_Rear.stl", "color": "#0f766e", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_Front_Idler_R_Housing", "label": "Stock Trident Front Idler R Housing", "stl": "/meshes/VT_Front_Idler_R_Housing.stl", "color": "#ea580c", "opacity": 0.95, "uses_dz": False, "movable": False},
        {"id": "VT_Front_Idler_R_Front", "label": "Stock Trident Front Idler R Front Plate", "stl": "/meshes/VT_Front_Idler_R_Front.stl", "color": "#fb923c", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_Front_Idler_R_Carrier_A", "label": "Stock Trident Front Idler R Carrier A", "stl": "/meshes/VT_Front_Idler_R_Carrier_A.stl", "color": "#f59e0b", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_Front_Idler_R_Carrier_B", "label": "Stock Trident Front Idler R Carrier B", "stl": "/meshes/VT_Front_Idler_R_Carrier_B.stl", "color": "#fbbf24", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_Front_Idler_L_Housing", "label": "Stock Trident Front Idler L Housing", "stl": "/meshes/VT_Front_Idler_L_Housing.stl", "color": "#ea580c", "opacity": 0.95, "uses_dz": False, "movable": False},
        {"id": "VT_Front_Idler_L_Front", "label": "Stock Trident Front Idler L Front Plate", "stl": "/meshes/VT_Front_Idler_L_Front.stl", "color": "#fb923c", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_Front_Idler_L_Carrier_A", "label": "Stock Trident Front Idler L Carrier A", "stl": "/meshes/VT_Front_Idler_L_Carrier_A.stl", "color": "#f59e0b", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_Front_Idler_L_Carrier_B", "label": "Stock Trident Front Idler L Carrier B", "stl": "/meshes/VT_Front_Idler_L_Carrier_B.stl", "color": "#fbbf24", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_A_Stepper_Lower", "label": "Official Trident A Stepper Lower", "stl": "/meshes/VT_A_Stepper_Lower.stl", "color": "#6366f1", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_A_Stepper_Upper", "label": "Trident A Stepper Upper (+AD5M Top Mount)", "stl": "/meshes/VT_A_Stepper_Upper.stl", "color": "#8b5cf6", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_B_Stepper_Lower", "label": "Official Trident B Stepper Lower", "stl": "/meshes/VT_B_Stepper_Lower.stl", "color": "#6366f1", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_B_Stepper_Upper", "label": "Trident B Stepper Upper (+AD5M Top Mount)", "stl": "/meshes/VT_B_Stepper_Upper.stl", "color": "#8b5cf6", "opacity": 1.0, "uses_dz": False, "movable": False},
        {"id": "VT_Cover_Bearing_R", "label": "Official Trident Bearing Cover R", "stl": "/meshes/VT_Cover_Bearing_R.stl", "color": "#a855f7", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_Cover_Bearing_L", "label": "Official Trident Bearing Cover L", "stl": "/meshes/VT_Cover_Bearing_L.stl", "color": "#a855f7", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_XY_Joint_R_Upper", "label": "Remixed Trident XY Joint R Upper (300mm Bare X-Rail)", "stl": "/meshes/VT_XY_Joint_R_Upper.stl", "color": "#ec4899", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_XY_Joint_R_Lower", "label": "Remixed Trident XY Joint R Lower", "stl": "/meshes/VT_XY_Joint_R_Lower.stl", "color": "#06b6d4", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_XY_Joint_L_Upper", "label": "Remixed Trident XY Joint L Upper (300mm Bare X-Rail)", "stl": "/meshes/VT_XY_Joint_L_Upper.stl", "color": "#ec4899", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_XY_Joint_L_Lower", "label": "Remixed Trident XY Joint L Lower", "stl": "/meshes/VT_XY_Joint_L_Lower.stl", "color": "#06b6d4", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_X_Carriage_Left", "label": "Official Trident X Carriage Left", "stl": "/meshes/VT_X_Carriage_Left.stl", "color": "#22c55e", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_X_Carriage_Right", "label": "Official Trident X Carriage Right", "stl": "/meshes/VT_X_Carriage_Right.stl", "color": "#16a34a", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "VT_X_Carriage_Probe_Bracket", "label": "Official Trident X Carriage Probe Bracket", "stl": "/meshes/VT_X_Carriage_Probe_Bracket.stl", "color": "#4ade80", "opacity": 1.0, "uses_dz": False, "movable": True},
    ]
    parts = [p for p in parts if (MESH_DIR / Path(p["stl"]).name).is_file()]
    mtime = 0.0
    for p in parts:
        fp = MESH_DIR / Path(p["stl"]).name
        mtime = max(mtime, fp.stat().st_mtime)
    return {"version": mtime or time.time(), "parts": parts}


def _read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _default_notes() -> dict:
    return {
        "updated_at": None,
        "general_note": "",
        "annotations": [],
        "transforms": {},
        "camera": None,
    }


def _run_rebuild_worker() -> None:
    try:
        proc = subprocess.run(
            [str(FREECAD_PYTHON), str(BUILDER_PY)],
            capture_output=True,
            text=True,
            cwd=str(REPO),
            check=False,
        )
        with _LOCK:
            _REBUILD_STATE["finished_at"] = time.time()
            if proc.returncode == 0:
                MANIFEST_PATH.write_text(json.dumps(build_manifest_payload(), indent=2), encoding="utf-8")
                _REBUILD_STATE["status"] = "idle"
                _REBUILD_STATE["last_error"] = None
            else:
                _REBUILD_STATE["status"] = "error"
                _REBUILD_STATE["last_error"] = (proc.stderr or proc.stdout or f"Exit {proc.returncode}")[-1000:]
    except Exception as exc:
        with _LOCK:
            _REBUILD_STATE["finished_at"] = time.time()
            _REBUILD_STATE["status"] = "error"
            _REBUILD_STATE["last_error"] = str(exc)


def _safe_child(base: Path, rel: str) -> Path | None:
    clean = rel.lstrip("/").replace("\\", "/")
    candidate = (base / clean).resolve()
    try:
        candidate.relative_to(base.resolve())
    except ValueError:
        return None
    if not candidate.is_file():
        return None
    return candidate


class TridentWorkspaceHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:
        return

    def _send_bytes(self, code: int, data: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, code: int, payload: object) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self._send_bytes(code, body, "application/json; charset=utf-8")

    def _read_body_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        if path == "/" or path == "/index.html":
            idx = WEB_DIR / "index.html"
            if not idx.is_file():
                self._send_bytes(HTTPStatus.NOT_FOUND, b"Missing index.html", "text/plain")
                return
            html = idx.read_text(encoding="utf-8")
            html = html.replace(
                "AD5M MGN12 Gantry R1 — Shared 3D Workspace",
                "AD5M Voron Trident + BFI-VT Gantry (R1)",
            ).replace(
                "AD5M 3× MGN12H Linear-Rail Gantry — R1",
                "AD5M Voron Trident + BFI-VT Gantry (R1)",
            )
            self._send_bytes(HTTPStatus.OK, html.encode("utf-8"), "text/html; charset=utf-8")
            return

        if path == "/api/state":
            manifest = build_manifest_payload()
            report = _read_json(REPORT_PATH, {})
            notes = _read_json(NOTES_PATH, _default_notes())
            with _LOCK:
                rebuild = dict(_REBUILD_STATE)
            self._send_json(
                HTTPStatus.OK,
                {
                    "version": manifest.get("version", 0),
                    "manifest": manifest,
                    "params": {},
                    "report": report,
                    "notes": notes,
                    "rebuild": rebuild,
                    "snapshot_exists": SNAPSHOT_PATH.is_file(),
                },
            )
            return

        if path.startswith("/vendor/"):
            target = _safe_child(NODE_MODULES_DIR, path[len("/vendor/"):])
            if target is None:
                self._send_bytes(HTTPStatus.NOT_FOUND, b"Not found", "text/plain")
                return
            ctype, _ = mimetypes.guess_type(str(target))
            if target.suffix == ".js":
                ctype = "application/javascript; charset=utf-8"
            self._send_bytes(HTTPStatus.OK, target.read_bytes(), ctype or "application/octet-stream")
            return

        if path.startswith("/meshes/"):
            target = _safe_child(MESH_DIR, path[len("/meshes/"):])
            if target is None:
                self._send_bytes(HTTPStatus.NOT_FOUND, b"Not found", "text/plain")
                return
            self._send_bytes(HTTPStatus.OK, target.read_bytes(), "application/octet-stream")
            return

        self._send_bytes(HTTPStatus.NOT_FOUND, b"Not found", "text/plain")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/save_notes":
            try:
                data = self._read_body_json()
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                return

            notes = {
                "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "general_note": str(data.get("general_note", "")),
                "annotations": data.get("annotations", []),
                "transforms": data.get("transforms", {}),
                "clip": data.get("clip", None),
                "camera": data.get("camera", None),
            }
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            NOTES_PATH.write_text(json.dumps(notes, indent=2), encoding="utf-8")

            snap_url = data.get("snapshot_data_url")
            saved_snap = False
            if isinstance(snap_url, str) and snap_url.startswith("data:image/png;base64,"):
                try:
                    png_bytes = base64.b64decode(snap_url.split(",", 1)[1])
                    SNAPSHOT_PATH.write_bytes(png_bytes)
                    saved_snap = True
                except Exception:
                    saved_snap = False

            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "updated_at": notes["updated_at"],
                    "saved_snapshot": saved_snap,
                    "annotation_count": len(notes["annotations"]),
                },
            )
            return

        if path == "/api/rebuild":
            with _LOCK:
                if _REBUILD_STATE["status"] == "running":
                    self._send_json(HTTPStatus.CONFLICT, {"ok": False, "error": "Rebuild already running"})
                    return
                _REBUILD_STATE["status"] = "running"
                _REBUILD_STATE["last_error"] = None
                _REBUILD_STATE["started_at"] = time.time()
                _REBUILD_STATE["finished_at"] = None

            threading.Thread(target=_run_rebuild_worker, daemon=True).start()
            self._send_json(HTTPStatus.OK, {"ok": True, "status": "running"})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Unknown endpoint"})


def main() -> None:
    if not (MESH_DIR / "VT_XY_Joint_R_Lower.stl").exists():
        subprocess.run([str(FREECAD_PYTHON), str(BUILDER_PY)], cwd=str(REPO), check=True)
    MANIFEST_PATH.write_text(json.dumps(build_manifest_payload(), indent=2), encoding="utf-8")
    server = ThreadingHTTPServer((HOST, PORT), TridentWorkspaceHandler)
    print(f"[Trident Gantry Web] Serving Shared 3D Workspace at http://{HOST}:{PORT}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
