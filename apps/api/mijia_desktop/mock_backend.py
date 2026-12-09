"""In-process Mi Home stand-in for tests. Not a mode the app offers."""

from __future__ import annotations

import copy
import threading
import time
import uuid

import qrcode
from qrcode.image.pil import PilImage

from . import controls
from .errors import DeskError
from .frames import mjpeg_chunk, render_mock_frame
from .mock_data import HOMES, SCENES, SPECS, initial_devices

_QR_PAYLOAD = "mijia-desktop://mock-login"


def _qr_data_url() -> str:
    image = qrcode.make(_QR_PAYLOAD, image_factory=PilImage)
    from io import BytesIO
    import base64

    buffer = BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


class CameraSession:
    def __init__(self, did: str, quality: str, ptz: bool):
        self.id = uuid.uuid4().hex
        self.did = did
        self.quality = quality if quality in ("low", "high") else "low"
        self.muted = False
        self.ptz = ptz
        self.generation = 1
        self.open = True
        self.transport = "mock"
        self.player = "mjpeg"
        self.note = "演示画面，由本机生成，不是摄像头实况。"
        self.ptz_feedback = "simulated"


class MockBackend:
    mode = "mock"

    def __init__(self):
        self._lock = threading.Lock()
        self._authed = False
        self._qr_pending = False
        self._devices = {item["did"]: item for item in initial_devices()}
        self._scenes_ran: list[str] = []
        self._commands: list[dict] = []
        self._sessions: dict[str, CameraSession] = {}
        self._qr_url = None

    @property
    def authenticated(self) -> bool:
        return self._authed

    def meta(self) -> dict:
        return {
            "cameraHelper": False,
            "micamJar": False,
            "ffmpeg": False,
            "authPath": None,
        }

    def session_info(self) -> dict:
        return {"authenticated": self._authed, "account": "演示账号" if self._authed else None}

    def start_qr(self) -> dict:
        with self._lock:
            if self._authed:
                return {"status": "authenticated", "qrUrl": None, "message": "已登录"}
            self._qr_pending = True
            if self._qr_url is None:
                self._qr_url = _qr_data_url()
            return {
                "status": "pending",
                "qrUrl": self._qr_url,
                "message": "测试替身正在等待确认，不会连接小米。",
            }

    def poll_qr(self) -> dict:
        status = "authenticated" if self._authed else ("pending" if self._qr_pending else "idle")
        return {"status": status, "message": None if status != "pending" else "等待模拟扫码"}

    def confirm_qr(self) -> dict:
        with self._lock:
            if not self._qr_pending and not self._authed:
                raise DeskError(409, "qr_not_started", "请先请求二维码")
            self._authed = True
            self._qr_pending = False
        return {"status": "authenticated"}

    def logout(self) -> dict:
        with self._lock:
            self._authed = False
            self._qr_pending = False
            for session in self._sessions.values():
                session.open = False
            self._sessions.clear()
        return {"ok": True, "removedAuthFile": False, "mode": self.mode}

    def shutdown(self) -> None:
        self.logout()

    def _require(self) -> None:
        if not self._authed:
            raise DeskError(401, "unauthenticated", "请先扫码登录")

    def _spec(self, device: dict) -> dict:
        return SPECS[device["spec_key"]]

    def _annotated(self) -> list[dict]:
        items = []
        for device in self._devices.values():
            items.append(controls.annotate_device(device, self._spec(device), device["values"]))
        return items

    def list_grouped(self) -> dict:
        self._require()
        return controls.group_devices(HOMES, self._annotated())

    def _device(self, did: str) -> dict:
        self._require()
        device = self._devices.get(did)
        if not device:
            raise DeskError(404, "not_found", "没有这台设备")
        return device

    def device_detail(self, did: str) -> dict:
        device = self._device(did)
        spec = self._spec(device)
        annotated = controls.annotate_device(device, spec, device["values"])
        return {"device": annotated, "controls": controls.controls_from_spec(spec, device["values"])}

    def set_property(self, did: str, name: str, value) -> dict:
        device = self._device(did)
        prop = controls.prop_by_name(self._spec(device), name)
        if not prop:
            raise DeskError(404, "no_prop", "规格里没有这个属性")
        device["values"][name] = controls.validate_property_value(prop, value)
        if name == "on" and did in self._sessions and device["values"][name] is False:
            self._sessions[did].open = False
        return self.device_detail(did)

    def run_device_action(self, did: str, name: str, params=None) -> dict:
        device = self._device(did)
        action = controls.action_by_name(self._spec(device), name)
        if not action:
            raise DeskError(404, "no_action", "规格里没有这个动作")
        if name == "toggle" and "on" in device["values"]:
            device["values"]["on"] = not bool(device["values"]["on"])
        return {"ok": True, "name": name, "device": self.device_detail(did)["device"]}

    def list_scenes(self) -> dict:
        self._require()
        return {
            "scenes": [
                {
                    "sceneId": scene["scene_id"],
                    "name": scene["name"],
                    "homeId": scene["home_id"],
                    "home": "我的家",
                }
                for scene in SCENES
            ]
        }

    def run_scene(self, scene_id: str, home_id: str) -> dict:
        self._require()
        match = next((scene for scene in SCENES if scene["scene_id"] == scene_id), None)
        if not match or match["home_id"] != home_id:
            raise DeskError(404, "no_scene", "没有这个手动场景")
        self._scenes_ran.append(scene_id)
        if scene_id == "sc-home":
            self._devices["light.living"]["values"]["on"] = True
        elif scene_id == "sc-sleep":
            self._devices["light.living"]["values"]["on"] = False
            self._devices["light.bed"]["values"]["on"] = False
        return {"ok": True, "sceneId": scene_id}

    def list_speakers(self) -> dict:
        self._require()
        speakers = []
        for device in self._annotated():
            if device["kind"] == "speaker" and device["online"]:
                speakers.append({"did": device["did"], "name": device["name"], "online": True})
        return {"speakers": speakers}

    def xiaoai_command(self, did: str, text: str, quiet: bool) -> dict:
        device = self._device(did)
        spec = self._spec(device)
        if not controls.action_by_name(spec, "execute-text-directive"):
            raise DeskError(
                501,
                "xiaoai_unsupported",
                "这台设备的规格没有 execute-text-directive，文字指令还不能发送。",
            )
        if not str(text or "").strip():
            raise DeskError(400, "empty_text", "请输入要发送的文字")
        record = {"did": did, "text": text.strip(), "quiet": bool(quiet)}
        self._commands.append(record)
        return {"ok": True, "delivered": record, "transport": "mock"}

    def _camera_or_error(self, did: str) -> dict:
        device = self._device(did)
        spec = self._spec(device)
        annotated = controls.annotate_device(device, spec, device["values"])
        if annotated["kind"] != "camera":
            raise DeskError(400, "not_camera", "这个设备不是摄像头")
        if annotated["online"] is False:
            raise DeskError(409, "offline", "设备离线，无法取流")
        power = annotated.get("power")
        if power and power.get("value") is False:
            raise DeskError(409, "asleep", "设备休眠中，请先打开开关")
        return device

    def open_camera(self, did: str, quality: str) -> dict:
        device = self._camera_or_error(did)
        spec = self._spec(device)
        existing = self._sessions.get(did)
        if existing and existing.open:
            existing.quality = quality if quality in ("low", "high") else existing.quality
            existing.generation += 1
            return self._view(existing, device)
        session = CameraSession(did, quality or "low", controls.find_ptz_action(spec) is not None)
        self._sessions[did] = session
        return self._view(session, device)

    def get_camera(self, did: str) -> dict:
        device = self._device(did)
        session = self._sessions.get(did)
        if not session or not session.open:
            raise DeskError(404, "no_session", "没有正在播放的画面")
        return self._view(session, device)

    def update_camera(self, did: str, quality: str | None, muted: bool | None) -> dict:
        device = self._device(did)
        session = self._sessions.get(did)
        if not session or not session.open:
            raise DeskError(404, "no_session", "没有正在播放的画面")
        if quality in ("low", "high") and quality != session.quality:
            session.quality = quality
            session.generation += 1
        if muted is not None:
            session.muted = bool(muted)
        return self._view(session, device)

    def close_camera(self, did: str) -> dict:
        self._require()
        session = self._sessions.pop(did, None)
        if session:
            session.open = False
        return {"ok": True, "released": session is not None}

    def camera_ptz(self, did: str, dx: float, dy: float) -> dict:
        device = self._camera_or_error(did)
        spec = self._spec(device)
        action = controls.find_ptz_action(spec)
        if not action:
            raise DeskError(409, "ptz_unsupported", "设备规格未声明云台动作，未发送指令")
        try:
            dx_f = float(dx)
            dy_f = float(dy)
        except (TypeError, ValueError) as exc:
            raise DeskError(400, "bad_value", "拖动量需要是数字") from exc
        choice = controls.direction_for_drag(action, dx_f, dy_f)
        if choice is None and (abs(dx_f) >= 0.02 or abs(dy_f) >= 0.02):
            raise DeskError(409, "ptz_params", "规格里的云台动作没有方向枚举，未发送私有参数")
        device["yaw"] = _clamp(device.get("yaw", 0.0) + dx_f * 40, -140, 140)
        device["pitch"] = _clamp(device.get("pitch", 0.0) + dy_f * 25, -40, 40)
        session = self._sessions.get(did)
        view = self._view(session, device) if session and session.open else {"did": did}
        view["ok"] = True
        view["direction"] = None if choice is None else choice.get("desc_zh_cn")
        return view

    def open_stream(self, did: str):
        self._require()
        session = self._sessions.get(did)
        if not session or not session.open:
            raise DeskError(404, "no_session", "画面已关闭")
        return "multipart/x-mixed-replace; boundary=frame", self.iter_mjpeg(did)

    def open_audio(self, did: str):
        self._require()
        raise DeskError(404, "no_audio", "模拟画面没有音轨。静音开关只记录播放器状态。")

    def iter_mjpeg(self, did: str):
        session = self._sessions.get(did)
        if not session:
            return
        while session.open:
            device = self._devices.get(did)
            if not device:
                break
            frame = render_mock_frame(
                device["name"],
                session.quality,
                float(device.get("yaw", 0)),
                float(device.get("pitch", 0)),
                session.muted,
            )
            yield mjpeg_chunk(frame)
            time.sleep(0.25)

    def _view(self, session: CameraSession, device: dict) -> dict:
        return {
            "id": session.id,
            "did": session.did,
            "quality": session.quality,
            "qualities": ["low", "high"],
            "muted": session.muted,
            "ptz": session.ptz,
            "yaw": device.get("yaw", 0),
            "pitch": device.get("pitch", 0),
            "ptzFeedback": session.ptz_feedback,
            "player": session.player,
            "streamPath": f"/api/cameras/{session.did}/mjpeg?g={session.generation}",
            "audioPath": None,
            "externalUrl": None,
            "transport": session.transport,
            "note": session.note,
        }


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def snapshot_devices(backend: MockBackend) -> dict:
    return copy.deepcopy(backend._devices)
