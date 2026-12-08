"""Demo home used when MIJIA_DESKTOP_MODE=mock. Nothing here talks to Xiaomi."""

from __future__ import annotations


def _prop(name, description, typ, rw, method, rng=None, value_list=None):
    return {
        "name": name,
        "description": description,
        "type": typ,
        "rw": rw,
        "range": rng,
        "value-list": value_list,
        "method": method,
    }


def _action(name, description, method, params=None):
    item = {"name": name, "description": description, "method": method}
    if params:
        item["in"] = params
    return item


PTZ_PARAMS = [
    {
        "name": "dir",
        "value-list": [
            {"value": 1, "description": "left", "desc_zh_cn": "左"},
            {"value": 2, "description": "right", "desc_zh_cn": "右"},
            {"value": 3, "description": "up", "desc_zh_cn": "上"},
            {"value": 4, "description": "down", "desc_zh_cn": "下"},
        ],
    }
]

SPECS = {
    "light": {
        "name": "灯",
        "spec_type": "urn:mijia-desktop:mock:light:1",
        "properties": [
            _prop("on", "开关", "bool", "rw", {"siid": 2, "piid": 1}),
            _prop("brightness", "亮度", "uint", "rw", {"siid": 2, "piid": 2}, [1, 100, 1]),
            _prop("color-temperature", "色温", "uint", "rw", {"siid": 2, "piid": 3}, [2700, 6500, 100]),
            _prop(
                "mode",
                "模式",
                "uint",
                "rw",
                {"siid": 2, "piid": 4},
                value_list=[
                    {"value": 0, "description": "Reading", "desc_zh_cn": "阅读"},
                    {"value": 1, "description": "Warm", "desc_zh_cn": "温馨"},
                    {"value": 2, "description": "Computer", "desc_zh_cn": "电脑"},
                ],
            ),
        ],
        "actions": [_action("toggle", "切换开关", {"siid": 2, "aiid": 1})],
    },
    "air": {
        "name": "空气净化器",
        "spec_type": "urn:mijia-desktop:mock:air-purifier:1",
        "properties": [
            _prop("on", "开关", "bool", "rw", {"siid": 2, "piid": 1}),
            _prop(
                "mode",
                "模式",
                "uint",
                "rw",
                {"siid": 2, "piid": 2},
                value_list=[
                    {"value": 0, "description": "Auto", "desc_zh_cn": "自动"},
                    {"value": 1, "description": "Sleep", "desc_zh_cn": "睡眠"},
                    {"value": 2, "description": "Favorite", "desc_zh_cn": "最爱"},
                ],
            ),
            _prop("fan-level", "风速", "uint", "rw", {"siid": 2, "piid": 3}, [0, 100, 1]),
        ],
        "actions": [],
    },
    "sensor": {
        "name": "门窗传感器",
        "spec_type": "urn:mijia-desktop:mock:sensor:1",
        "properties": [
            _prop("contact", "开合", "bool", "r", {"siid": 2, "piid": 1}),
            _prop("battery", "电量", "uint", "r", {"siid": 3, "piid": 1}, [0, 100, 1]),
        ],
        "actions": [],
    },
    "speaker": {
        "name": "小爱音箱",
        "spec_type": "urn:mijia-desktop:mock:wifispeaker:1",
        "properties": [
            _prop("volume", "音量", "uint", "rw", {"siid": 2, "piid": 1}, [0, 100, 1]),
        ],
        "actions": [
            _action("execute-text-directive", "执行文字指令", {"siid": 5, "aiid": 1}),
            _action("play-text", "朗读文本", {"siid": 5, "aiid": 2}),
        ],
    },
    "camera-ptz": {
        "name": "摄像机",
        "spec_type": "urn:mijia-desktop:mock:camera:ptz:1",
        "properties": [
            _prop("on", "休眠开关", "bool", "rw", {"siid": 2, "piid": 1}),
            _prop("night-shot", "夜视", "bool", "rw", {"siid": 2, "piid": 2}),
        ],
        "actions": [
            _action("motor-ctrl", "云台转动", {"siid": 4, "aiid": 1}, PTZ_PARAMS),
        ],
    },
    "camera-fixed": {
        "name": "摄像机",
        "spec_type": "urn:mijia-desktop:mock:camera:fixed:1",
        "properties": [
            _prop("on", "休眠开关", "bool", "rw", {"siid": 2, "piid": 1}),
        ],
        "actions": [],
    },
}


HOMES = [
    {
        "id": "h-home",
        "name": "我的家",
        "uid": 1,
        "roomlist": [
            {"id": "r-living", "name": "客厅", "dids": ["light.living", "air.living", "speaker.living", "cam.living"]},
            {"id": "r-bed", "name": "卧室", "dids": ["light.bed"]},
            {"id": "r-entry", "name": "门口", "dids": ["sensor.entry", "cam.entry"]},
        ],
    }
]


def initial_devices():
    return [
        {
            "did": "light.living",
            "name": "客厅吸顶灯",
            "model": "mock.light.ceiling",
            "spec_type": SPECS["light"]["spec_type"],
            "spec_key": "light",
            "isOnline": True,
            "home_id": "h-home",
            "values": {"on": True, "brightness": 60, "color-temperature": 4000, "mode": 0},
        },
        {
            "did": "light.bed",
            "name": "卧室台灯",
            "model": "mock.light.desk",
            "spec_type": SPECS["light"]["spec_type"],
            "spec_key": "light",
            "isOnline": True,
            "home_id": "h-home",
            "values": {"on": False, "brightness": 30, "color-temperature": 2700, "mode": 1},
        },
        {
            "did": "air.living",
            "name": "空气净化器",
            "model": "mock.air.purifier",
            "spec_type": SPECS["air"]["spec_type"],
            "spec_key": "air",
            "isOnline": True,
            "home_id": "h-home",
            "values": {"on": True, "mode": 0, "fan-level": 35},
        },
        {
            "did": "sensor.entry",
            "name": "门窗传感器",
            "model": "mock.sensor.magnet",
            "spec_type": SPECS["sensor"]["spec_type"],
            "spec_key": "sensor",
            "isOnline": False,
            "home_id": "h-home",
            "values": {"contact": True, "battery": 80},
        },
        {
            "did": "speaker.living",
            "name": "客厅小爱",
            "model": "mock.wifispeaker.pro",
            "spec_type": SPECS["speaker"]["spec_type"],
            "spec_key": "speaker",
            "isOnline": True,
            "home_id": "h-home",
            "values": {"volume": 40},
        },
        {
            "did": "cam.living",
            "name": "客厅云台摄像头",
            "model": "mock.camera.ptz",
            "spec_type": SPECS["camera-ptz"]["spec_type"],
            "spec_key": "camera-ptz",
            "isOnline": True,
            "home_id": "h-home",
            "values": {"on": True, "night-shot": False},
            "yaw": 0.0,
            "pitch": 0.0,
        },
        {
            "did": "cam.entry",
            "name": "门口摄像头",
            "model": "mock.camera.fixed",
            "spec_type": SPECS["camera-fixed"]["spec_type"],
            "spec_key": "camera-fixed",
            "isOnline": False,
            "home_id": "h-home",
            "values": {"on": True},
            "yaw": 0.0,
            "pitch": 0.0,
        },
    ]


SCENES = [
    {"scene_id": "sc-home", "name": "回家", "home_id": "h-home"},
    {"scene_id": "sc-sleep", "name": "晚安", "home_id": "h-home"},
    {"scene_id": "sc-movie", "name": "观影", "home_id": "h-home"},
]
