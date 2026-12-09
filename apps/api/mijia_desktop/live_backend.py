"""mijiaAPI-backed home, plus an optional loopback camera helper."""

from __future__ import annotations

import json
import socket
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from . import controls
from .errors import DeskError
from .experimental.relay import (
    UNAVAILABLE_MESSAGE,
    HelperStream,
    command_from_env,
    ffmpeg_available,
    scrub,
    start_helper,
)

STREAM_ACTIONS = controls.STREAM_ACTIONS


def default_api_factory(auth_path: str):
    try:
        from mijiaAPI import mijiaAPI
    except ImportError as exc:
        raise DeskError(500, "mijia_api_missing", "未安装 mijiaAPI。请运行 ./scripts/agent-bootstrap.sh") from exc
    return mijiaAPI(auth_path)


def default_spec_loader(spec_type: str, cache_path):
    if not spec_type:
        return None
    from mijiaAPI import get_device_info

    return get_device_info(spec_type, cache_path=cache_path)


# mijiaAPI.available is false without these, and also when check_new_msg throws.
_CREDENTIAL_KEYS = ("ua", "ssecurity", "userId", "cUserId", "serviceToken")


def _credentials_present(data) -> bool:
    if not isinstance(data, dict):
        return False
    return all(data.get(key) for key in _CREDENTIAL_KEYS)


def _mask(user_id: str | None) -> str | None:
    if not user_id:
        return None
    text = str(user_id)
    if len(text) <= 4:
        return "已登录"
    return f"{text[:2]}···{text[-2:]}"


def _extract_url(payload):
    if isinstance(payload, str) and payload.startswith(("http://", "https://", "rtsp://", "rtsps://")):
        return payload
    if isinstance(payload, dict):
        for value in payload.values():
            found = _extract_url(value)
            if found:
                return found
    if isinstance(payload, list):
        for item in payload:
            found = _extract_url(item)
            if found:
                return found
    return None


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class LiveSession:
    def __init__(self, did: str, quality: str, ptz: bool, transport: str, player: str, note: str, qualities: list[str]):
        self.id = uuid.uuid4().hex
        self.did = did
        self.quality = quality
        self.muted = False
        self.ptz = ptz
        self.transport = transport
        self.player = player
        self.note = note
        self.qualities = qualities
        self.generation = 1
        self.open = True
        self.helper: HelperStream | None = None
        self.external_url = None
        self.yaw = 0.0
        self.pitch = 0.0
        self.ptz_feedback = "local-hint"


class LiveBackend:
    mode = "live"

    def __init__(
        self,
        auth_path: str | Path,
        api_factory=default_api_factory,
        spec_loader=default_spec_loader,
        helper_builder=None,
        helper_timeout: float = 90,
    ):
        self.auth_path = Path(auth_path)
        self.api_factory = api_factory
        self.spec_loader = spec_loader
        self.helper_builder = helper_builder or command_from_env
        self.helper_timeout = helper_timeout
        self._api_obj = None
        self._lock = threading.RLock()
        self._sessions: dict[str, LiveSession] = {}
        self._login = {"status": "idle", "qrUrl": None, "message": None}
        self._login_thread: threading.Thread | None = None
        # mtime of auth.json after a failed available probe already rebuilt the client.
        self._probe_reload_mtime: int | None = None

    @property
    def api(self):
        with self._lock:
            if self._api_obj is None:
                self._api_obj = self.api_factory(str(self.auth_path))
            return self._api_obj

    def _read_auth_file(self) -> dict:
        try:
            raw = self.auth_path.read_text(encoding="utf-8")
        except OSError:
            return {}
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError:
            return {}
        return loaded if isinstance(loaded, dict) else {}

    def _drop_api(self, expected, *, probe_mtime: int | None = None) -> None:
        with self._lock:
            if self._api_obj is expected:
                self._api_obj = None
                if probe_mtime is not None:
                    self._probe_reload_mtime = probe_mtime

    def _adopt_saved_auth(self) -> None:
        """Use a mijiaAPI instance that has loaded the saved auth file.

        The library reads auth.json only in its constructor. QR login saves
        the file from whichever instance started the QR thread. An instance
        built before that file existed keeps empty auth_data, so available
        stays false while a new process against the same file works. available
        is also false when check_new_msg throws, even if the credential keys
        are present. Rebuild once from the file in those cases.
        """
        if not _credentials_present(self._read_auth_file()):
            return
        with self._lock:
            current = self._api_obj
        if current is None:
            return
        if not _credentials_present(getattr(current, "auth_data", None)):
            self._drop_api(current)
            return
        try:
            usable = bool(current.available)
        except Exception:
            usable = False
        if usable:
            return
        try:
            mtime = self.auth_path.stat().st_mtime_ns
        except OSError:
            return
        if self._probe_reload_mtime == mtime:
            return
        self._drop_api(current, probe_mtime=mtime)

    @property
    def authenticated(self) -> bool:
        self._adopt_saved_auth()
        try:
            api = self.api
        except Exception:
            return False
        try:
            if bool(api.available):
                return True
        except Exception:
            pass
        # A failed available probe is not "logged out" when the saved keys are
        # the ones a fresh mijiaAPI would accept. Device calls still go through
        # that client; they are not rejected here as unauthenticated.
        return _credentials_present(getattr(api, "auth_data", None))

    def meta(self) -> dict:
        helper = False
        micam = False
        try:
            helper = self.helper_builder("0", "low", 0, str(self.auth_path)) is not None
        except DeskError:
            helper = True
            micam = True
        return {
            "cameraHelper": bool(helper),
            "micamJar": micam,
            "ffmpeg": ffmpeg_available(),
            "authPath": str(self.auth_path),
        }

    def session_info(self) -> dict:
        account = None
        if self.authenticated:
            data = getattr(self.api, "auth_data", {}) or {}
            account = _mask(data.get("userId"))
        return {"authenticated": self.authenticated, "account": account}

    def start_qr(self) -> dict:
        if self.authenticated:
            return {"status": "authenticated", "qrUrl": None, "message": "已登录"}
        api = self.api
        if not hasattr(api, "_get_qr_login_data"):
            raise DeskError(
                501,
                "qr_unsupported",
                "当前 mijiaAPI 没有非阻塞二维码接口。可在终端运行 mijiaAPI login，完成后再回到这里。",
            )
        with self._lock:
            if self._login_thread and self._login_thread.is_alive():
                return {
                    "status": "pending",
                    "qrUrl": self._login.get("qrUrl"),
                    "message": self._login.get("message") or "等待米家 App 扫码",
                }
            try:
                login_data = api._get_qr_login_data()
            except Exception as exc:
                raise DeskError(502, "qr_failed", scrub(str(exc)) or "获取二维码失败") from exc
            if login_data.get("refreshed"):
                if self.authenticated:
                    self._login = {"status": "authenticated", "qrUrl": None, "message": "登录状态已刷新"}
                    return {"status": "authenticated", "qrUrl": None, "message": "登录状态已刷新"}
                self._login = {"status": "error", "qrUrl": None, "message": "登录状态未能刷新，请重新扫码"}
                return {"status": "error", "qrUrl": None, "message": "登录状态未能刷新，请重新扫码"}
            qr_url = login_data.get("qr")
            self._login = {
                "status": "pending",
                "qrUrl": qr_url,
                "message": "请用米家 App 扫描二维码",
            }

            def _finish():
                try:
                    api._complete_qr_login(login_data)
                except Exception as exc:
                    with self._lock:
                        self._login = {
                            "status": "error",
                            "qrUrl": qr_url,
                            "message": scrub(str(exc)) or "扫码登录失败",
                        }
                    return
                # _complete_qr_login logs 登录成功 before the serving client
                # necessarily has a usable session. Adopt the saved file first,
                # and only then tell the UI it can leave the QR screen.
                if self.authenticated:
                    with self._lock:
                        self._login = {"status": "authenticated", "qrUrl": qr_url, "message": None}
                    return
                with self._lock:
                    self._login = {
                        "status": "error",
                        "qrUrl": qr_url,
                        "message": "登录文件已保存，但会话没有建立，请重新扫码",
                    }

            self._login_thread = threading.Thread(target=_finish, name="mijia-qr", daemon=True)
            self._login_thread.start()
            return {"status": "pending", "qrUrl": qr_url, "message": "请用米家 App 扫描二维码"}

    def poll_qr(self) -> dict:
        if self.authenticated:
            return {"status": "authenticated", "message": None}
        with self._lock:
            status = self._login.get("status") or "idle"
            message = self._login.get("message")
        # The QR thread used to flip this flag as soon as mijiaAPI logged
        # 登录成功, even when available was still false. Device routes would
        # then 401. Don't send the UI into the shell on that flag alone.
        if status == "authenticated":
            return {"status": "error", "message": message or "登录文件还不能用，请重新扫码"}
        return {"status": status, "message": message}

    def confirm_qr(self) -> dict:
        raise DeskError(405, "mock_only", "请用米家 App 扫码。")

    def logout(self) -> dict:
        removed = False
        self.close_all()
        if self.auth_path.is_file():
            self.auth_path.unlink()
            removed = True
        self._api_obj = None
        self._probe_reload_mtime = None
        with self._lock:
            self._login = {"status": "idle", "qrUrl": None, "message": None}
        return {"ok": True, "removedAuthFile": removed, "mode": self.mode}

    def shutdown(self) -> None:
        self.close_all()

    def _require(self) -> None:
        if not self.authenticated:
            raise DeskError(401, "unauthenticated", "请先扫码登录")

    def _load_spec(self, raw: dict):
        spec_type = raw.get("spec_type")
        if not spec_type:
            return None
        try:
            return self.spec_loader(spec_type, self.auth_path.parent)
        except Exception:
            return None

    def _read_values(self, did: str, spec: dict | None, names: list[str] | None = None) -> dict:
        if not spec:
            return {}
        props = []
        for prop in spec.get("properties") or []:
            if names is not None and prop.get("name") not in names:
                continue
            if "r" not in (prop.get("rw") or ""):
                continue
            props.append(prop)
        if not props:
            return {}
        params = [{"did": did, **prop["method"]} for prop in props]
        try:
            result = self.api.get_devices_prop(params if len(params) > 1 else params[0])
        except Exception:
            return {}
        if isinstance(result, dict):
            result = [result]
        values = {}
        for prop, item in zip(props, result or []):
            if isinstance(item, dict) and item.get("code", 0) in (0, 1) and "value" in item:
                values[prop["name"]] = item["value"]
        return values

    def _raw_devices(self) -> tuple[list, list]:
        homes = list(self.api.get_homes_list() or [])
        devices = [dict(item) for item in (self.api.get_devices_list() or [])]
        shared_fn = getattr(self.api, "get_shared_devices_list", None)
        if shared_fn:
            try:
                for item in shared_fn() or []:
                    copied = dict(item)
                    copied.setdefault("home_id", "shared")
                    devices.append(copied)
            except Exception:
                pass
        deduped = {}
        for device in devices:
            deduped[str(device.get("did"))] = device
        return homes, list(deduped.values())

    def list_grouped(self) -> dict:
        self._require()
        homes, devices = self._raw_devices()
        annotated = []
        for raw in devices:
            spec = self._load_spec(raw)
            power = controls.find_power_prop(spec)
            values = self._read_values(str(raw.get("did")), spec, [power["name"]] if power else [])
            annotated.append(controls.annotate_device(raw, spec, values))
        return controls.group_devices(homes, annotated)

    def _raw(self, did: str) -> tuple[dict, dict | None]:
        self._require()
        _homes, devices = self._raw_devices()
        for raw in devices:
            if str(raw.get("did")) == did:
                return raw, self._load_spec(raw)
        raise DeskError(404, "not_found", "没有这台设备")

    def device_detail(self, did: str) -> dict:
        raw, spec = self._raw(did)
        values = self._read_values(did, spec)
        return {
            "device": controls.annotate_device(raw, spec, values),
            "controls": controls.controls_from_spec(spec, values),
        }

    def set_property(self, did: str, name: str, value) -> dict:
        _raw, spec = self._raw(did)
        prop = controls.prop_by_name(spec, name)
        if not prop:
            raise DeskError(404, "no_prop", "规格里没有这个属性")
        coerced = controls.validate_property_value(prop, value)
        method = {"did": did, **prop["method"], "value": coerced}
        try:
            result = self.api.set_devices_prop(method)
        except Exception as exc:
            raise DeskError(502, "set_failed", scrub(str(exc)) or "设置失败") from exc
        if isinstance(result, dict) and result.get("code", 0) not in (0, 1):
            raise DeskError(502, "set_failed", result.get("message") or "设置失败")
        return self.device_detail(did)

    def run_device_action(self, did: str, name: str, params=None) -> dict:
        _raw, spec = self._raw(did)
        action = controls.action_by_name(spec, name)
        if not action:
            raise DeskError(404, "no_action", "规格里没有这个动作")
        method = {"did": did, **action["method"]}
        if params is not None:
            method["value"] = params
        try:
            result = self.api.run_action(method)
        except Exception as exc:
            raise DeskError(502, "action_failed", scrub(str(exc)) or "动作失败") from exc
        if isinstance(result, dict) and result.get("code", 0) not in (0, 1):
            raise DeskError(502, "action_failed", result.get("message") or "动作失败")
        return {"ok": True, "name": name, "device": self.device_detail(did)["device"]}

    def list_scenes(self) -> dict:
        self._require()
        scenes = []
        for scene in self.api.get_scenes_list() or []:
            scenes.append(
                {
                    "sceneId": scene.get("scene_id") or scene.get("sceneId"),
                    "name": scene.get("name") or "未命名场景",
                    "homeId": str(scene.get("home_id") or scene.get("homeId") or ""),
                    "home": scene.get("home_name") or "",
                }
            )
        return {"scenes": scenes}

    def run_scene(self, scene_id: str, home_id: str) -> dict:
        self._require()
        if not scene_id or not home_id:
            raise DeskError(400, "bad_scene", "缺少场景或家庭")
        try:
            ok = self.api.run_scene(scene_id, home_id)
        except Exception as exc:
            raise DeskError(502, "scene_failed", scrub(str(exc)) or "场景执行失败") from exc
        if ok is False:
            raise DeskError(502, "scene_failed", "场景执行失败")
        return {"ok": True, "sceneId": scene_id}

    def list_speakers(self) -> dict:
        grouped = self.list_grouped()
        speakers = []
        for home in grouped["homes"]:
            for room in home["rooms"]:
                for device in room["devices"]:
                    if device["kind"] == "speaker" and device["online"]:
                        speakers.append({"did": device["did"], "name": device["name"], "online": True})
        return {"speakers": speakers}

    def xiaoai_command(self, did: str, text: str, quiet: bool) -> dict:
        _raw, spec = self._raw(did)
        action = controls.action_by_name(spec, "execute-text-directive")
        if not action:
            raise DeskError(
                501,
                "xiaoai_unsupported",
                "这台音箱的规格里没有 execute-text-directive。mijiaAPI 目前无法发送这条文字指令。",
            )
        if not str(text or "").strip():
            raise DeskError(400, "empty_text", "请输入要发送的文字")
        method = {"did": did, **action["method"], "in": [text.strip(), 1 if quiet else 0]}
        try:
            result = self.api.run_action(method)
        except Exception as exc:
            raise DeskError(502, "xiaoai_failed", scrub(str(exc)) or "小爱指令失败") from exc
        if isinstance(result, dict) and result.get("code", 0) not in (0, 1):
            raise DeskError(502, "xiaoai_failed", result.get("message") or "小爱指令失败")
        return {"ok": True, "transport": "mijiaAPI"}

    def _guard_camera(self, did: str):
        raw, spec = self._raw(did)
        values = self._read_values(did, spec)
        annotated = controls.annotate_device(raw, spec, values)
        if annotated["kind"] != "camera":
            raise DeskError(400, "not_camera", "这个设备不是摄像头")
        if annotated["online"] is False:
            raise DeskError(409, "offline", "设备离线，无法取流")
        power = annotated.get("power")
        if power and power.get("value") is False:
            raise DeskError(409, "asleep", "设备休眠中，请先打开开关")
        return raw, spec, annotated

    def open_camera(self, did: str, quality: str) -> dict:
        raw, spec, annotated = self._guard_camera(did)
        quality = quality if quality in ("low", "high") else "low"
        self._drop_session(did)
        ptz = bool(annotated["camera"] and annotated["camera"]["ptz"])
        command = None
        try:
            port = _free_port()
            command = self.helper_builder(did, quality, port, str(self.auth_path))
        except DeskError:
            raise
        if command:
            helper = start_helper(command, self.helper_timeout)
            session = LiveSession(
                did,
                quality,
                ptz,
                "helper",
                "mjpeg",
                helper.note,
                ["low", "high"],
            )
            session.helper = helper
            self._sessions[did] = session
            return self._view(session)
        spec_session = self._try_spec_stream(did, spec, quality, ptz)
        if spec_session:
            self._sessions[did] = spec_session
            return self._view(spec_session)
        raise DeskError(503, "camera_relay_unavailable", UNAVAILABLE_MESSAGE)

    def _try_spec_stream(self, did: str, spec, quality: str, ptz: bool) -> LiveSession | None:
        if not spec:
            return None
        for name in STREAM_ACTIONS:
            action = controls.action_by_name(spec, name)
            if not action:
                continue
            method = {"did": did, **action["method"]}
            try:
                result = self.api.run_action(method)
            except Exception:
                continue
            url = _extract_url(result)
            if not url:
                continue
            note = "地址来自设备规格动作。很多机型只在局域网有效，这不是公网中继。"
            if url.startswith("rtsp"):
                helper = HelperStream(
                    process=_dummy_process(),
                    stream_url=url,
                    ffmpeg=None,
                    note=note,
                )
                # Reuse ffmpeg wrapper only for rtsp. HelperStream.stop() would
                # terminate a dummy; build the ffmpeg process directly.
                from .experimental.relay import start_ffmpeg_mjpeg

                ffmpeg_proc = start_ffmpeg_mjpeg(url)
                helper.ffmpeg = ffmpeg_proc
                helper.process = ffmpeg_proc
                session = LiveSession(did, quality, ptz, "spec-rtsp", "mjpeg", note + " 已用 ffmpeg 转成 MJPEG。", [])
                session.helper = helper
                return session
            session = LiveSession(did, quality, ptz, "spec-http", "video", note, [])
            session.external_url = url
            return session
        return None

    def get_camera(self, did: str) -> dict:
        self._require()
        session = self._sessions.get(did)
        if not session or not session.open:
            raise DeskError(404, "no_session", "没有正在播放的画面")
        return self._view(session)

    def update_camera(self, did: str, quality: str | None, muted: bool | None) -> dict:
        self._require()
        session = self._sessions.get(did)
        if not session or not session.open:
            raise DeskError(404, "no_session", "没有正在播放的画面")
        if muted is not None:
            session.muted = bool(muted)
        if quality in ("low", "high") and quality != session.quality and session.transport == "helper":
            reopened = self.open_camera(did, quality)
            if muted is not None:
                self._sessions[did].muted = bool(muted)
                reopened["muted"] = bool(muted)
            return reopened
        if quality in ("low", "high"):
            session.quality = quality
        return self._view(session)

    def close_camera(self, did: str) -> dict:
        self._require()
        return {"ok": True, "released": self._drop_session(did)}

    def _drop_session(self, did: str) -> bool:
        session = self._sessions.pop(did, None)
        if not session:
            return False
        session.open = False
        if session.helper:
            session.helper.stop()
        return True

    def close_all(self) -> None:
        for did in list(self._sessions):
            self._drop_session(did)

    def camera_ptz(self, did: str, dx: float, dy: float) -> dict:
        _raw, spec, annotated = self._guard_camera(did)
        action = controls.find_ptz_action(spec)
        if not action:
            raise DeskError(409, "ptz_unsupported", "设备规格未声明云台动作，未发送指令")
        try:
            dx_f = float(dx)
            dy_f = float(dy)
        except (TypeError, ValueError) as exc:
            raise DeskError(400, "bad_value", "拖动量需要是数字") from exc
        choice = controls.direction_for_drag(action, dx_f, dy_f)
        if choice is None:
            if abs(dx_f) < 0.02 and abs(dy_f) < 0.02:
                return {"ok": True, "did": did, "direction": None}
            raise DeskError(409, "ptz_params", "规格里的云台动作没有方向枚举，未发送私有参数")
        method = {"did": did, **action["method"], "value": [choice.get("value")]}
        try:
            result = self.api.run_action(method)
        except Exception as exc:
            raise DeskError(502, "ptz_failed", scrub(str(exc)) or "云台指令失败") from exc
        if isinstance(result, dict) and result.get("code", 0) not in (0, 1):
            raise DeskError(502, "ptz_failed", result.get("message") or "云台指令失败")
        session = self._sessions.get(did)
        if session and session.open:
            session.yaw = max(-140, min(140, session.yaw + dx_f * 40))
            session.pitch = max(-40, min(40, session.pitch + dy_f * 25))
            view = self._view(session)
        else:
            view = {"did": did, "ptz": True}
        view["ok"] = True
        view["direction"] = choice.get("desc_zh_cn") or choice.get("description")
        return view

    def open_stream(self, did: str):
        self._require()
        session = self._sessions.get(did)
        if not session or not session.open:
            raise DeskError(404, "no_session", "画面已关闭")
        if session.player != "mjpeg" or not session.helper:
            raise DeskError(404, "no_mjpeg", "这条流不是 MJPEG。请使用返回的外部地址。")
        if session.helper.ffmpeg and session.helper.ffmpeg.stdout:
            return "multipart/x-mixed-replace; boundary=ffmpeg", _iter_pipe(session.helper.ffmpeg.stdout)
        return _open_http(session.helper.stream_url)

    def open_audio(self, did: str):
        self._require()
        session = self._sessions.get(did)
        if not session or not session.open or not session.helper or not session.helper.audio_url:
            raise DeskError(404, "no_audio", "当前预览没有音轨。静音开关仍会记下播放器状态。")
        ctype, iterator = _open_http(session.helper.audio_url)
        if not ctype or ctype.startswith("multipart"):
            ctype = "audio/mpeg"
        return ctype, iterator

    def _view(self, session: LiveSession) -> dict:
        stream_path = None
        if session.player == "mjpeg":
            stream_path = f"/api/cameras/{session.did}/mjpeg?g={session.generation}"
        audio_path = None
        if session.helper and session.helper.audio_url:
            audio_path = f"/api/cameras/{session.did}/audio"
        return {
            "id": session.id,
            "did": session.did,
            "quality": session.quality,
            "qualities": session.qualities,
            "muted": session.muted,
            "ptz": session.ptz,
            "yaw": session.yaw,
            "pitch": session.pitch,
            "ptzFeedback": session.ptz_feedback,
            "player": session.player,
            "streamPath": stream_path,
            "audioPath": audio_path,
            "externalUrl": session.external_url,
            "transport": session.transport,
            "note": session.note,
        }


def _iter_pipe(pipe):
    while True:
        chunk = pipe.read(16384)
        if not chunk:
            break
        yield chunk


def _open_http(url: str):
    last: Exception | None = None
    response = None
    for _ in range(20):
        try:
            response = urllib.request.urlopen(url, timeout=15)
            break
        except urllib.error.URLError as exc:
            last = exc
            time.sleep(0.05)
    if response is None:
        raise DeskError(502, "helper_stream", f"连不上助手流：{last}")
    ctype = response.headers.get("Content-Type") or "multipart/x-mixed-replace; boundary=frame"

    def iterator():
        try:
            while True:
                chunk = response.read(16384)
                if not chunk:
                    break
                yield chunk
        finally:
            response.close()

    return ctype, iterator()


class _Dummy:
    """Placeholder so HelperStream.stop() can be called. Not a real process."""

    def poll(self):
        return 0

    def terminate(self):
        return None

    def wait(self, timeout=None):
        return 0

    def kill(self):
        return None

    stdout = None


def _dummy_process():
    return _Dummy()
