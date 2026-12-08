import os
from pathlib import Path

DEFAULT_AUTH = Path.home() / ".config" / "mijia-api" / "auth.json"

# mock: local demo, no Xiaomi calls. live: mijiaAPI against the auth file above.
MODE = os.environ.get("MIJIA_DESKTOP_MODE", "mock").strip().lower() or "mock"
AUTH_PATH = Path(os.environ.get("MIJIA_AUTH_PATH", str(DEFAULT_AUTH)))
HOST = os.environ.get("MIJIA_DESKTOP_HOST", "127.0.0.1")
PORT = int(os.environ.get("MIJIA_DESKTOP_PORT", "8787"))
CAMERA_TIMEOUT = float(os.environ.get("MIJIA_DESKTOP_CAMERA_TIMEOUT", "90"))

DISCLAIMER = (
    "MijiaDesktop 是非官方客户端，与小米、米家没有隶属关系。"
    "仅供个人学习与研究。使用即表示你自行承担风险，并遵守小米与米家的服务条款。"
    "请只登录你自己的账号，不要把画面用于未授权的监视。"
)
