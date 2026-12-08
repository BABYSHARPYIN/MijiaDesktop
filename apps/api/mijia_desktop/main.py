"""HTTP API for the MijiaDesktop web UI and macOS shell."""

from __future__ import annotations

import os
from pathlib import Path

from itertools import islice

from fastapi import Body, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import settings
from .__init__ import __version__
from .errors import DeskError
from .live_backend import LiveBackend
from .mock_backend import MockBackend


def create_app(mode: str | None = None, backend=None) -> FastAPI:
    if backend is None:
        selected = (mode or os.environ.get("MIJIA_DESKTOP_MODE", "mock")).strip().lower()
        if selected == "live":
            backend = LiveBackend(settings.AUTH_PATH, helper_timeout=settings.CAMERA_TIMEOUT)
        else:
            selected = "mock"
            backend = MockBackend()
    else:
        selected = getattr(backend, "mode", mode or "mock")

    app = FastAPI(title="MijiaDesktop", version=__version__)
    app.state.backend = backend
    app.state.mode = selected
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(DeskError)
    def handle_desk_error(_request: Request, exc: DeskError):
        return JSONResponse(
            {"ok": False, "code": exc.code, "message": exc.message},
            status_code=exc.status,
        )

    @app.get("/api/health")
    def health():
        return {"ok": True, "name": "MijiaDesktop", "version": __version__}

    @app.get("/api/meta")
    def meta():
        extra = backend.meta()
        return {
            "name": "MijiaDesktop",
            "version": __version__,
            "mode": selected,
            "disclaimer": settings.DISCLAIMER,
            **extra,
        }

    @app.get("/api/session")
    def session():
        info = backend.session_info()
        info["mode"] = selected
        return info

    @app.post("/api/auth/qr")
    def start_qr():
        return backend.start_qr()

    @app.get("/api/auth/qr")
    def poll_qr():
        return backend.poll_qr()

    @app.post("/api/auth/qr/confirm")
    def confirm_qr():
        return backend.confirm_qr()

    @app.post("/api/auth/logout")
    def logout():
        return backend.logout()

    @app.get("/api/devices")
    def devices():
        return backend.list_grouped()

    @app.get("/api/devices/{did}")
    def device_detail(did: str):
        return backend.device_detail(did)

    @app.post("/api/devices/{did}/properties")
    def set_property(did: str, body: dict = Body(...)):
        if "name" not in body:
            raise DeskError(400, "bad_body", "缺少 name")
        return backend.set_property(did, body["name"], body.get("value"))

    @app.post("/api/devices/{did}/actions")
    def run_action(did: str, body: dict = Body(...)):
        if "name" not in body:
            raise DeskError(400, "bad_body", "缺少 name")
        return backend.run_device_action(did, body["name"], body.get("params"))

    @app.get("/api/scenes")
    def scenes():
        return backend.list_scenes()

    @app.post("/api/scenes/{scene_id}/run")
    def run_scene(scene_id: str, body: dict = Body(...)):
        home_id = body.get("homeId") or body.get("home_id")
        return backend.run_scene(scene_id, home_id)

    @app.get("/api/xiaoai/speakers")
    def speakers():
        return backend.list_speakers()

    @app.post("/api/xiaoai/command")
    def xiaoai(body: dict = Body(...)):
        return backend.xiaoai_command(body.get("did"), body.get("text", ""), bool(body.get("quiet", True)))

    @app.post("/api/cameras/{did}/session")
    def open_camera(did: str, body: dict = Body(default={})):
        quality = body.get("quality") or "low"
        return backend.open_camera(did, quality)

    @app.get("/api/cameras/{did}/session")
    def get_camera(did: str):
        return backend.get_camera(did)

    @app.patch("/api/cameras/{did}/session")
    def patch_camera(did: str, body: dict = Body(...)):
        return backend.update_camera(did, body.get("quality"), body.get("muted") if "muted" in body else None)

    @app.delete("/api/cameras/{did}/session")
    def close_camera(did: str):
        return backend.close_camera(did)

    @app.get("/api/cameras/{did}/mjpeg")
    def mjpeg(did: str, n: int | None = None):
        media_type, iterator = backend.open_stream(did)
        if n:
            iterator = islice(iterator, max(1, n))
        return StreamingResponse(iterator, media_type=media_type)

    @app.get("/api/cameras/{did}/audio")
    def audio(did: str):
        media_type, iterator = backend.open_audio(did)
        return StreamingResponse(iterator, media_type=media_type)

    @app.post("/api/cameras/{did}/ptz")
    def ptz(did: str, body: dict = Body(...)):
        return backend.camera_ptz(did, body.get("dx", 0), body.get("dy", 0))

    @app.on_event("shutdown")
    def _shutdown():
        backend.shutdown()

    dist = Path(__file__).resolve().parents[2] / "web" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="web")
    else:
        @app.get("/")
        def root():
            return {
                "name": "MijiaDesktop",
                "version": __version__,
                "mode": selected,
                "web": "http://127.0.0.1:5173",
                "health": "/api/health",
            }

    return app


app = create_app()


def main():
    import uvicorn

    uvicorn.run(app, host=settings.HOST, port=settings.PORT, log_level="info")
