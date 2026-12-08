import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient

from mijia_desktop.errors import DeskError
from mijia_desktop.experimental.relay import command_from_env, parse_announcement
from mijia_desktop.live_backend import LiveBackend
from mijia_desktop.main import create_app

HELPER = Path(__file__).with_name("fake_helper.py")
ROOT = Path(__file__).resolve().parents[3]


class FakeAPI:
    def __init__(self):
        self.available = False
        self.auth_data = {}
        self.props = {}
        self.actions = []

    def _get_qr_login_data(self):
        return {"qr": "https://example.invalid/qr.png", "loginUrl": "https://example.invalid/login"}

    def _complete_qr_login(self, _data):
        self.available = True
        self.auth_data = {"userId": "123456789"}
        return self.auth_data

    def get_homes_list(self):
        return [
            {
                "id": "10",
                "name": "测试家",
                "roomlist": [{"id": "1", "name": "客厅", "dids": ["lamp-1", "spk-1", "cam-1", "cam-hls"]}],
            }
        ]

    def get_devices_list(self):
        return [
            {"did": "lamp-1", "name": "灯", "model": "demo.light.ceiling", "spec_type": "urn:light", "isOnline": True, "home_id": "10"},
            {"did": "spk-1", "name": "小爱", "model": "xiaomi.wifispeaker.lx06", "spec_type": "urn:speaker", "isOnline": True, "home_id": "10"},
            {"did": "cam-1", "name": "云台摄像头", "model": "demo.camera.ptz", "spec_type": "urn:camera", "isOnline": True, "home_id": "10"},
            {"did": "cam-hls", "name": "规格流摄像头", "model": "demo.camera.fixed", "spec_type": "urn:camera-hls", "isOnline": True, "home_id": "10"},
        ]

    def get_shared_devices_list(self):
        return []

    def get_devices_prop(self, data):
        items = data if isinstance(data, list) else [data]
        out = []
        for item in items:
            key = (item["did"], item["siid"], item.get("piid"))
            value = self.props.get(key, True if item.get("piid") == 1 else 20)
            out.append({"code": 0, "value": value, "did": item["did"]})
        return out if isinstance(data, list) else out[0]

    def set_devices_prop(self, data):
        self.props[(data["did"], data["siid"], data["piid"])] = data["value"]
        return {"code": 0}

    def run_action(self, data):
        self.actions.append(data)
        if data.get("aiid") == 9:
            return {"code": 0, "url": "https://example.invalid/live.m3u8"}
        return {"code": 0}

    def get_scenes_list(self):
        return [{"scene_id": "s1", "name": "回家", "home_id": "10"}]

    def run_scene(self, scene_id, home_id):
        return True


def _specs(spec_type, _cache):
    light = {
        "name": "灯",
        "properties": [
            {"name": "on", "description": "开关", "type": "bool", "rw": "rw", "range": None, "method": {"siid": 2, "piid": 1}},
            {"name": "brightness", "description": "亮度", "type": "uint", "rw": "rw", "range": [1, 100, 1], "method": {"siid": 2, "piid": 2}},
        ],
        "actions": [{"name": "toggle", "description": "切换", "method": {"siid": 2, "aiid": 1}}],
    }
    speaker = {
        "name": "音箱",
        "properties": [
            {"name": "volume", "description": "音量", "type": "uint", "rw": "rw", "range": [0, 100, 1], "method": {"siid": 2, "piid": 1}},
        ],
        "actions": [{"name": "execute-text-directive", "description": "文字指令", "method": {"siid": 5, "aiid": 1}}],
    }
    camera = {
        "name": "摄像机",
        "properties": [
            {"name": "on", "description": "开关", "type": "bool", "rw": "rw", "range": None, "method": {"siid": 2, "piid": 1}},
        ],
        "actions": [
            {
                "name": "motor-ctrl",
                "description": "云台",
                "method": {"siid": 4, "aiid": 1},
                "in": [{"value-list": [
                    {"value": 1, "description": "left", "desc_zh_cn": "左"},
                    {"value": 2, "description": "right", "desc_zh_cn": "右"},
                    {"value": 3, "description": "up", "desc_zh_cn": "上"},
                    {"value": 4, "description": "down", "desc_zh_cn": "下"},
                ]}],
            }
        ],
    }
    hls = {
        "name": "摄像机",
        "properties": camera["properties"],
        "actions": [{"name": "start-hls-stream", "description": "HLS", "method": {"siid": 3, "aiid": 9}}],
    }
    return {"urn:light": light, "urn:speaker": speaker, "urn:camera": camera, "urn:camera-hls": hls}[spec_type]


def _backend(tmp_path, helper=None):
    api = FakeAPI()
    auth = tmp_path / "auth.json"
    backend = LiveBackend(
        auth,
        api_factory=lambda _path: api,
        spec_loader=_specs,
        helper_builder=helper or (lambda *_args: None),
        helper_timeout=5,
    )
    return api, auth, backend


def _login(client: TestClient):
    assert client.post("/api/auth/qr").json()["qrUrl"].endswith("qr.png")
    for _ in range(50):
        if client.get("/api/auth/qr").json()["status"] == "authenticated":
            return
        time.sleep(0.02)
    raise AssertionError("login did not complete")


def test_live_qr_controls_and_honest_camera_error(tmp_path):
    _api, auth, backend = _backend(tmp_path)
    auth.write_text("{}\n", encoding="utf-8")
    with TestClient(create_app(backend=backend)) as client:
        assert client.post("/api/auth/qr/confirm").status_code == 405
        _login(client)
        session = client.get("/api/session").json()
        assert session["account"] == "12···89"
        assert "serviceToken" not in session
        listed = client.get("/api/devices").json()
        names = [room["name"] for home in listed["homes"] for room in home["rooms"]]
        assert "客厅" in names
        updated = client.post("/api/devices/lamp-1/properties", json={"name": "brightness", "value": 55})
        assert updated.status_code == 200
        assert any(item["value"] == 55 for item in updated.json()["controls"] if item["name"] == "brightness")
        assert client.post("/api/scenes/s1/run", json={"homeId": "10"}).json()["ok"] is True
        spoken = client.post("/api/xiaoai/command", json={"did": "spk-1", "text": "播放新闻", "quiet": True})
        assert spoken.json()["transport"] == "mijiaAPI"
        missing = client.post("/api/cameras/cam-1/session", json={"quality": "high"})
        assert missing.status_code == 503
        assert missing.json()["code"] == "camera_relay_unavailable"
        assert "不捆绑" in missing.json()["message"]
        moved = client.post("/api/cameras/cam-1/ptz", json={"dx": 0.8, "dy": 0})
        assert moved.status_code == 200
        assert moved.json()["direction"] == "右"
        spec = client.post("/api/cameras/cam-hls/session", json={"quality": "low"})
        assert spec.status_code == 200
        body = spec.json()
        assert body["transport"] == "spec-http"
        assert body["externalUrl"] == "https://example.invalid/live.m3u8"
        assert body["player"] == "video"
        assert "局域网" in body["note"]
        assert client.post("/api/auth/logout").json()["removedAuthFile"] is True
        assert not auth.exists()


def test_live_helper_proxies_loopback_mjpeg(tmp_path):
    def builder(did, quality, port, auth):
        return [sys.executable, "-u", str(HELPER), "--did", did, "--quality", quality, "--port", str(port), "--auth", auth]

    _api, _auth, backend = _backend(tmp_path, helper=builder)
    with TestClient(create_app(backend=backend)) as client:
        _login(client)
        opened = client.post("/api/cameras/cam-1/session", json={"quality": "low"})
        assert opened.status_code == 200, opened.text
        body = opened.json()
        assert body["transport"] == "helper"
        assert body["audioPath"]
        with client.stream("GET", "/api/cameras/cam-1/mjpeg?n=1") as response:
            assert response.status_code == 200
            blob = b"".join(response.iter_bytes())
        assert b"\xff\xd8" in blob
        client.delete("/api/cameras/cam-1/session")


def test_relay_contract_and_source_boundary(monkeypatch, tmp_path):
    try:
        parse_announcement("STREAM http://203.0.113.8/cam.ts")
    except DeskError as exc:
        assert exc.code == "helper_url"
    else:
        raise AssertionError("non-loopback stream was accepted")
    kind, url = parse_announcement("  Streaming at:  http://127.0.0.1:8554/cam.ts")
    assert kind == "stream"
    assert url.startswith("http://127.0.0.1:8554/")

    monkeypatch.delenv("MIJIA_DESKTOP_MICAM_JAR", raising=False)
    monkeypatch.setenv("MIJIA_DESKTOP_CAMERA_HELPER", "/opt/helper --verbose")
    command = command_from_env("did-1", "low", 9, str(tmp_path / "auth.json"))
    assert command[:4] == ["/opt/helper", "--verbose", "--did", "did-1"]

    monkeypatch.delenv("MIJIA_DESKTOP_CAMERA_HELPER", raising=False)
    monkeypatch.setenv("MIJIA_DESKTOP_MICAM_JAR", str(tmp_path / "missing.jar"))
    try:
        command_from_env("did-1", "high", 9, str(tmp_path / "auth.json"))
    except DeskError as exc:
        assert exc.code == "micam_jar_missing"
    else:
        raise AssertionError("missing jar was accepted")

    source = (ROOT / "apps/api/mijia_desktop/experimental/relay.py").read_text(encoding="utf-8").lower()
    for banned in ("miss_get_vendor", "init_string", "pppp", "/v2/device/"):
        assert banned not in source
