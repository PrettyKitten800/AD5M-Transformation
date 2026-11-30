"""Shared Browser 3D Workspace HTTP server for AD5M Trident Toolhead R1 (`AD5M_Trident_Toolhead_R1`).

Serves the interactive Three.js 3D annotation & inspection workspace on
http://127.0.0.1:8770 with only the X-carriage, bare MGN12 X-rail/block, and AD5M bed.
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
BUILDER_PY = REPO / "scripts" / "cad" / "trident_toolhead_r1" / "build_trident_toolhead_r1.py"
FREECAD_PYTHON = Path(r"C:\Program Files\FreeCAD 1.1\bin\python.exe")

OUT_DIR = REPO / "outputs" / "AD5M_Trident_Toolhead_R1"
MESH_DIR = OUT_DIR / "parts"
MANIFEST_PATH = OUT_DIR / "manifest.json"
REPORT_PATH = OUT_DIR / "validation.json"
NOTES_PATH = OUT_DIR / "toolhead_shared_notes.json"
SNAPSHOT_PATH = OUT_DIR / "toolhead_user_snapshot.png"

HOST = "127.0.0.1"
PORT = int(os.environ.get("TRIDENT_TOOLHEAD_PORT", "8770"))

_LOCK = threading.Lock()
_REBUILD_STATE: dict[str, object] = {
    "status": "idle",
    "last_error": None,
    "started_at": None,
    "finished_at": None,
}


def build_manifest_payload() -> dict:
    parts = [
        {"id": "Ref_MGN12_X_Rail", "label": "300mm Bare MGN12 X-Rail", "stl": "/meshes/Ref_MGN12_X_Rail.stl", "color": "#cfd6df", "opacity": 0.95, "uses_dz": False, "movable": False},
        {"id": "Ref_MGN12H_X_Block", "label": "MGN12H X-Carriage Block (20x20 M3)", "stl": "/meshes/Ref_MGN12H_X_Block.stl", "color": "#94a3b8", "opacity": 0.95, "uses_dz": False, "movable": False},
        {"id": "Ref_AD5M_Bed", "label": "AD5M Build Plate (Max Z=310.25mm, 220x220)", "stl": "/meshes/Ref_AD5M_Bed.stl", "color": "#334155", "opacity": 0.45, "uses_dz": False, "movable": False},
        {"id": "Xol_Carriage_MGN12H", "label": "XOL MGN12H Carriage", "stl": "/meshes/Xol_Carriage_MGN12H.stl", "color": "#f59e0b", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "Xol_Eddie_Module", "label": "XOL Eddy Probe Module", "stl": "/meshes/Xol_Eddie_Module.stl", "color": "#14b8a6", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "Xol_Eddy_Spacer", "label": "XOL Eddy 4mm PCB Spacer", "stl": "/meshes/Xol_Eddy_Spacer.stl", "color": "#06b6d4", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "A4T_Cowling", "label": "A4T Cowling (Bambu + Orbiter, XOL)", "stl": "/meshes/A4T_Cowling.stl", "color": "#38bdf8", "opacity": 0.80, "uses_dz": False, "movable": True},
        {"id": "A4T_HE_Duct", "label": "A4T Hotend Fan Duct (Bambu)", "stl": "/meshes/A4T_HE_Duct.stl", "color": "#facc15", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "A4T_Orbiter_Adapter", "label": "A4T Orbiter Extruder Adapter (XOL)", "stl": "/meshes/A4T_Orbiter_Adapter.stl", "color": "#22c55e", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "Ref_Bambu_X1C_Hotend", "label": "Bambu X1C Hotend", "stl": "/meshes/Ref_Bambu_X1C_Hotend.stl", "color": "#ef4444", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "Ref_Orbiter_v25", "label": "Orbiter v2.5 Extruder", "stl": "/meshes/Ref_Orbiter_v25.stl", "color": "#fb923c", "opacity": 1.0, "uses_dz": False, "movable": True},
        {"id": "Ref_BTT_EBB42", "label": "BTT EBB42 Toolhead Board", "stl": "/meshes/Ref_BTT_EBB42.stl", "color": "#a855f7", "opacity": 0.95, "uses_dz": False, "movable": True},
        {"id": "Ref_BTT_Eddy_Duo", "label": "BTT Eddy Duo Probe", "stl": "/meshes/Ref_BTT_Eddy_Duo.stl", "color": "#ec4899", "opacity": 0.95, "uses_dz": False, "movable": True},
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


class ToolheadWorkspaceHandler(BaseHTTPRequestHandler):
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
                "AD5M Trident Toolhead R1 — Modeling Space",
            ).replace(
                "AD5M 3× MGN12H Linear-Rail Gantry — R1",
                "AD5M Trident Toolhead R1 — Modeling Space",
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
    if not (MESH_DIR / "Ref_AD5M_Bed.stl").exists():
        subprocess.run([str(FREECAD_PYTHON), str(BUILDER_PY)], cwd=str(REPO), check=True)
    MANIFEST_PATH.write_text(json.dumps(build_manifest_payload(), indent=2), encoding="utf-8")
    server = ThreadingHTTPServer((HOST, PORT), ToolheadWorkspaceHandler)
    print(f"[Trident Toolhead Web] Serving Shared 3D Workspace at http://{HOST}:{PORT}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
