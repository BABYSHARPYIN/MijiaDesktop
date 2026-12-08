"""Turn mijiaAPI / miot spec metadata into UI controls. No network."""

from __future__ import annotations

from .errors import DeskError

PTZ_PARTS = ("motor", "ptz", "pan-tilt", "pantilt")
STREAM_ACTIONS = ("start-hls-stream", "start-rtsp-stream", "start-p2p-stream")
XIAOAI_ACTIONS = ("execute-text-directive", "play-text")


def _rw(prop: dict) -> str:
    return prop.get("rw") or ""


def _value_list(prop: dict) -> list:
    return prop.get("value-list") or prop.get("value_list") or []


def is_ptz_action(name: str) -> bool:
    lowered = name.lower()
    return any(part in lowered for part in PTZ_PARTS)


def is_camera(device: dict, spec: dict | None) -> bool:
    blob = " ".join(
        [
            str(device.get("model") or ""),
            str(device.get("spec_type") or ""),
            str((spec or {}).get("name") or ""),
            str((spec or {}).get("spec_type") or ""),
        ]
    ).lower()
    return "camera" in blob or "摄像机" in blob or "摄像头" in blob


def is_speaker(device: dict) -> bool:
    model = str(device.get("model") or "").lower()
    name = str(device.get("name") or "")
    return "wifispeaker" in model or "小爱" in name and "speaker" in model


def device_kind(device: dict, spec: dict | None) -> str:
    if is_camera(device, spec):
        return "camera"
    if is_speaker(device):
        return "speaker"
    blob = f"{device.get('model') or ''} {(spec or {}).get('name') or ''}".lower()
    if "sensor" in blob or "传感器" in blob:
        return "sensor"
    if "light" in blob or "lamp" in blob or "灯" in blob:
        return "light"
    if "air" in blob or "purifier" in blob or "净化" in blob:
        return "air"
    return "other"


def find_power_prop(spec: dict | None) -> dict | None:
    if not spec:
        return None
    for prop in spec.get("properties") or []:
        if prop.get("name") == "on" and prop.get("type") == "bool":
            return prop
    return None


def find_ptz_action(spec: dict | None) -> dict | None:
    if not spec:
        return None
    for action in spec.get("actions") or []:
        if is_ptz_action(action.get("name") or ""):
            return action
    return None


def option_label(item: dict) -> str:
    return str(item.get("desc_zh_cn") or item.get("description") or item.get("value"))


def control_kind(prop: dict) -> str:
    if _value_list(prop):
        return "select"
    typ = prop.get("type")
    if typ == "bool":
        return "switch"
    if typ in ("int", "uint", "float"):
        return "slider" if prop.get("range") else "number"
    return "text"


def controls_from_spec(spec: dict | None, values: dict) -> list[dict]:
    if not spec:
        return []
    controls: list[dict] = []
    for prop in spec.get("properties") or []:
        rng = prop.get("range") or None
        options = [
            {"value": item.get("value"), "label": option_label(item)}
            for item in _value_list(prop)
        ]
        controls.append(
            {
                "kind": control_kind(prop),
                "name": prop["name"],
                "label": prop.get("description") or prop["name"],
                "value": values.get(prop["name"]),
                "writable": "w" in _rw(prop),
                "min": rng[0] if rng else None,
                "max": rng[1] if rng else None,
                "step": rng[2] if rng and len(rng) > 2 else None,
                "options": options,
                "siid": (prop.get("method") or {}).get("siid"),
                "piid": (prop.get("method") or {}).get("piid"),
            }
        )
    for action in spec.get("actions") or []:
        name = action.get("name") or ""
        if name in XIAOAI_ACTIONS or name in STREAM_ACTIONS or is_ptz_action(name):
            continue
        if action.get("in"):
            continue
        controls.append(
            {
                "kind": "action",
                "name": name,
                "label": action.get("description") or name,
                "value": None,
                "writable": True,
                "min": None,
                "max": None,
                "step": None,
                "options": [],
                "siid": (action.get("method") or {}).get("siid"),
                "aiid": (action.get("method") or {}).get("aiid"),
            }
        )
    return controls


def _check_range(prop: dict, value: float) -> None:
    rng = prop.get("range")
    if not rng:
        return
    if value < rng[0] or value > rng[1]:
        raise DeskError(400, "bad_value", f"取值应在 {rng[0]} 到 {rng[1]} 之间")
    if len(rng) >= 3 and rng[2] not in (0, 1, None):
        step = rng[2]
        if step and abs((value - rng[0]) / step - round((value - rng[0]) / step)) > 1e-6:
            raise DeskError(400, "bad_value", f"步长应为 {step}")


def validate_property_value(prop: dict, value):
    if "w" not in _rw(prop):
        raise DeskError(400, "readonly", f"{prop.get('name')} 不可写")
    typ = prop.get("type")
    if typ == "bool":
        if isinstance(value, bool):
            coerced = value
        elif value in (0, 1, "0", "1"):
            coerced = bool(int(value))
        elif isinstance(value, str) and value.lower() in ("true", "false"):
            coerced = value.lower() == "true"
        else:
            raise DeskError(400, "bad_value", "需要布尔值")
    elif typ in ("int", "uint"):
        try:
            coerced = int(value)
        except (TypeError, ValueError) as exc:
            raise DeskError(400, "bad_value", "需要整数") from exc
        _check_range(prop, coerced)
    elif typ == "float":
        try:
            coerced = float(value)
        except (TypeError, ValueError) as exc:
            raise DeskError(400, "bad_value", "需要数字") from exc
        _check_range(prop, coerced)
    elif typ == "string":
        if not isinstance(value, str):
            raise DeskError(400, "bad_value", "需要字符串")
        coerced = value
    else:
        raise DeskError(400, "bad_type", f"不支持的类型 {typ}")
    allowed = [item.get("value") for item in _value_list(prop)]
    if allowed and coerced not in allowed:
        raise DeskError(400, "bad_value", "不在可选值内")
    return coerced


def _dir_tokens(item: dict) -> str:
    return " ".join(
        str(item.get(key) or "")
        for key in ("description", "desc_zh_cn", "name")
    ).lower()


def direction_for_drag(action: dict, dx: float, dy: float) -> dict | None:
    """Pick a spec value-list entry for the dominant drag axis.

    Returns None when the spec action has no directional enum. Callers must
    not invent a payload in that case.
    """
    if abs(dx) < 0.02 and abs(dy) < 0.02:
        return None
    horizontal = abs(dx) >= abs(dy)
    if horizontal:
        want = ("right", "右") if dx > 0 else ("left", "左")
    else:
        want = ("down", "下") if dy > 0 else ("up", "上")
    for param in action.get("in") or []:
        for item in param.get("value-list") or param.get("value_list") or []:
            text = _dir_tokens(item)
            if any(token in text for token in want):
                return item
    return None


def prop_by_name(spec: dict | None, name: str) -> dict | None:
    if not spec:
        return None
    for prop in spec.get("properties") or []:
        if prop.get("name") == name:
            return prop
    return None


def action_by_name(spec: dict | None, name: str) -> dict | None:
    if not spec:
        return None
    for action in spec.get("actions") or []:
        if action.get("name") == name:
            return action
    return None


def online_flag(device: dict):
    if "isOnline" in device:
        return device.get("isOnline")
    if "online" in device:
        return device.get("online")
    return None


def annotate_device(raw: dict, spec: dict | None, values: dict) -> dict:
    power_prop = find_power_prop(spec)
    power = None
    if power_prop:
        power = {
            "name": power_prop["name"],
            "value": values.get(power_prop["name"]),
            "writable": "w" in _rw(power_prop),
        }
    camera = None
    if is_camera(raw, spec):
        camera = {
            "preview": True,
            "ptz": find_ptz_action(spec) is not None,
        }
    return {
        "did": str(raw.get("did")),
        "name": raw.get("name") or "未命名设备",
        "model": raw.get("model") or "",
        "specType": raw.get("spec_type") or "",
        "online": online_flag(raw) if isinstance(online_flag(raw), bool) else None,
        "kind": device_kind(raw, spec),
        "power": power,
        "camera": camera,
        "homeId": str(raw.get("home_id") or raw.get("homeId") or ""),
    }


def group_devices(homes: list, annotated: list[dict]) -> dict:
    homes = homes or []
    room_index: dict[str, tuple[dict, dict]] = {}
    home_by_id = {}
    for home in homes:
        home_by_id[str(home.get("id"))] = home
        for room in home.get("roomlist") or home.get("roomList") or []:
            for did in room.get("dids") or []:
                room_index[str(did)] = (home, room)

    buckets: dict[str, dict] = {}

    def ensure_home(home_id: str, name: str) -> dict:
        if home_id not in buckets:
            buckets[home_id] = {"id": home_id, "name": name, "rooms": {}}
        return buckets[home_id]

    def ensure_room(home_bucket: dict, room_id: str, name: str) -> dict:
        rooms = home_bucket["rooms"]
        if room_id not in rooms:
            rooms[room_id] = {"id": room_id, "name": name, "devices": []}
        return rooms[room_id]

    for device in annotated:
        did = device["did"]
        if did in room_index:
            home, room = room_index[did]
            home_bucket = ensure_home(str(home.get("id")), home.get("name") or "家庭")
            room_bucket = ensure_room(home_bucket, str(room.get("id")), room.get("name") or "房间")
        else:
            home_id = device.get("homeId") or "shared"
            home = home_by_id.get(home_id)
            home_name = (home or {}).get("name") or ("共享设备" if home_id == "shared" else "家庭")
            home_bucket = ensure_home(home_id, home_name)
            room_bucket = ensure_room(home_bucket, f"{home_id}-unassigned", "未分配")
        placed = dict(device)
        placed["room"] = room_bucket["name"]
        placed["home"] = home_bucket["name"]
        room_bucket["devices"].append(placed)

    ordered = []
    seen = set()
    for home in homes:
        hid = str(home.get("id"))
        if hid in buckets:
            ordered.append(buckets[hid])
            seen.add(hid)
    for hid, bucket in buckets.items():
        if hid not in seen:
            ordered.append(bucket)
    return {
        "homes": [
            {
                "id": bucket["id"],
                "name": bucket["name"],
                "rooms": list(bucket["rooms"].values()),
            }
            for bucket in ordered
        ]
    }
