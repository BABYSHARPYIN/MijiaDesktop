import io

from fastapi.testclient import TestClient
from PIL import Image

from mijia_desktop.controls import group_devices, validate_property_value
from mijia_desktop.errors import DeskError
from mijia_desktop.main import create_app
from mijia_desktop.mock_backend import MockBackend
from mijia_desktop.mock_data import SPECS


def _client():
    return TestClient(create_app(backend=MockBackend()))


def _login(client: TestClient) -> TestClient:
    started = client.post("/api/auth/qr")
    assert started.status_code == 200
    assert started.json()["status"] == "pending"
    assert started.json()["qrUrl"].startswith("data:image/png")
    confirmed = client.post("/api/auth/qr/confirm")
    assert confirmed.json()["status"] == "authenticated"
    assert client.get("/api/session").json()["authenticated"] is True
    return client


def _devices(client: TestClient):
    payload = client.get("/api/devices").json()
    found = []
    for home in payload["homes"]:
        for room in home["rooms"]:
            found.extend(room["devices"])
    return found


def _jpeg_from_multipart(blob: bytes) -> bytes:
    start = blob.find(b"\xff\xd8")
    end = blob.find(b"\xff\xd9", start + 2)
    assert start != -1 and end != -1
    return blob[start : end + 2]


def test_health_and_login_gate():
    with _client() as client:
        health = client.get("/api/health").json()
        assert health["name"] == "MijiaDesktop"
        assert client.get("/api/devices").status_code == 401
        meta = client.get("/api/meta").json()
        assert meta["mode"] == "mock"
        assert "非官方" in meta["disclaimer"]


def test_devices_toggle_detail_scene_xiaoai_and_logout():
    with _client() as client:
        _login(client)
        devices = _devices(client)
        by_id = {item["did"]: item for item in devices}
        assert by_id["light.living"]["room"] == "客厅"
        assert by_id["light.living"]["power"]["value"] is True
        assert by_id["sensor.entry"]["online"] is False
        assert by_id["cam.living"]["camera"]["ptz"] is True
        assert by_id["cam.entry"]["camera"]["ptz"] is False
        assert by_id["speaker.living"]["kind"] == "speaker"

        turned = client.post("/api/devices/light.living/properties", json={"name": "on", "value": False})
        assert turned.status_code == 200
        assert turned.json()["device"]["power"]["value"] is False

        detail = client.get("/api/devices/light.living").json()
        kinds = {item["kind"] for item in detail["controls"]}
        assert {"switch", "slider", "select", "action"} <= kinds
        brightness = client.post(
            "/api/devices/light.living/properties",
            json={"name": "brightness", "value": 40},
        )
        assert brightness.status_code == 200
        bad = client.post(
            "/api/devices/light.living/properties",
            json={"name": "brightness", "value": 400},
        )
        assert bad.status_code == 400

        scenes = client.get("/api/scenes").json()["scenes"]
        assert any(scene["name"] == "晚安" for scene in scenes)
        ran = client.post("/api/scenes/sc-sleep/run", json={"homeId": "h-home"})
        assert ran.json()["ok"] is True
        assert client.get("/api/devices/light.bed").json()["device"]["power"]["value"] is False

        speakers = client.get("/api/xiaoai/speakers").json()["speakers"]
        assert speakers[0]["did"] == "speaker.living"
        command = client.post(
            "/api/xiaoai/command",
            json={"did": "speaker.living", "text": "把客厅灯打开", "quiet": True},
        )
        assert command.json()["ok"] is True

        logged_out = client.post("/api/auth/logout")
        assert logged_out.json()["removedAuthFile"] is False
        assert client.get("/api/devices").status_code == 401


def test_camera_preview_quality_mute_ptz_and_release():
    with _client() as client:
        _login(client)
        offline = client.post("/api/cameras/cam.entry/session", json={"quality": "low"})
        assert offline.status_code == 409
        assert offline.json()["code"] == "offline"

        opened = client.post("/api/cameras/cam.living/session", json={"quality": "low"}).json()
        assert opened["transport"] == "mock"
        assert opened["player"] == "mjpeg"
        assert opened["ptz"] is True
        assert "演示" in opened["note"]
        with client.stream("GET", "/api/cameras/cam.living/mjpeg?n=1") as response:
            assert response.status_code == 200
            blob = b"".join(response.iter_bytes())
        image = Image.open(io.BytesIO(_jpeg_from_multipart(blob)))
        assert image.size == (480, 270)

        patched = client.patch(
            "/api/cameras/cam.living/session",
            json={"quality": "high", "muted": True},
        ).json()
        assert patched["quality"] == "high"
        assert patched["muted"] is True
        with client.stream("GET", patched["streamPath"] + "&n=1") as response:
            blob = b"".join(response.iter_bytes())
        assert Image.open(io.BytesIO(_jpeg_from_multipart(blob))).size == (960, 540)

        moved = client.post("/api/cameras/cam.living/ptz", json={"dx": 0.5, "dy": -0.4}).json()
        assert moved["yaw"] > 0
        assert moved["pitch"] < 0
        assert moved["direction"] == "右"

        refused = client.post("/api/cameras/cam.entry/ptz", json={"dx": 0.5, "dy": 0})
        assert refused.status_code == 409

        audio = client.get("/api/cameras/cam.living/audio")
        assert audio.status_code == 404
        assert audio.json()["code"] == "no_audio"

        closed = client.delete("/api/cameras/cam.living/session")
        assert closed.json()["released"] is True
        assert client.get("/api/cameras/cam.living/mjpeg").status_code == 404


def test_group_unassigned_room_and_property_rules():
    homes = [{"id": "h", "name": "家", "roomlist": [{"id": "r", "name": "书房", "dids": ["a"]}]}]
    devices = [
        {"did": "a", "name": "甲", "homeId": "h", "kind": "light", "online": True, "power": None, "camera": None, "model": "", "specType": ""},
        {"did": "b", "name": "乙", "homeId": "h", "kind": "other", "online": True, "power": None, "camera": None, "model": "", "specType": ""},
    ]
    grouped = group_devices(homes, devices)
    rooms = {room["name"]: [item["did"] for item in room["devices"]] for room in grouped["homes"][0]["rooms"]}
    assert rooms["书房"] == ["a"]
    assert rooms["未分配"] == ["b"]
    try:
        validate_property_value(SPECS["sensor"]["properties"][0], False)
    except DeskError as exc:
        assert exc.code == "readonly"
    else:
        raise AssertionError("read-only property was accepted")
