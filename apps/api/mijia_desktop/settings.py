import os
from pathlib import Path

DEFAULT_AUTH = Path.home() / ".config" / "mijia-api" / "auth.json"

# mock: local demo, no Xiaomi calls. live: mijiaAPI against the auth file above.
# Resolved at import for modules that read MODE once. Routes use resolve_mode().
MODE = os.environ.get("MIJIA_DESKTOP_MODE", "mock").strip().lower() or "mock"
AUTH_PATH = Path(os.environ.get("MIJIA_AUTH_PATH", str(DEFAULT_AUTH)))
HOST = os.environ.get("MIJIA_DESKTOP_HOST", "127.0.0.1")
PORT = int(os.environ.get("MIJIA_DESKTOP_PORT", "8787"))
CAMERA_TIMEOUT = float(os.environ.get("MIJIA_DESKTOP_CAMERA_TIMEOUT", "90"))


def config_dir() -> Path:
    override = os.environ.get("MIJIA_DESKTOP_CONFIG")
    if override:
        return Path(override)
    return Path.home() / ".config" / "mijia-desktop"


def mode_file() -> Path:
    return config_dir() / "mode"


def resolve_mode(explicit: str | None = None) -> str:
    """Choose mock or live.

    An explicit argument wins, then MIJIA_DESKTOP_MODE, then
    ~/.config/mijia-desktop/mode (or MIJIA_DESKTOP_CONFIG), then mock.
    Anything other than live is mock, matching the original env behavior.
    """
    if explicit is not None and explicit.strip():
        return "live" if explicit.strip().lower() == "live" else "mock"
    env = os.environ.get("MIJIA_DESKTOP_MODE")
    if env is not None and env.strip():
        return "live" if env.strip().lower() == "live" else "mock"
    path = mode_file()
    if path.is_file():
        text = path.read_text(encoding="utf-8").strip().lower()
        if text == "live":
            return "live"
        if text == "mock":
            return "mock"
    return "mock"


def write_mode(mode: str) -> None:
    if mode not in ("mock", "live"):
        raise ValueError(mode)
    directory = config_dir()
    directory.mkdir(parents=True, exist_ok=True)
    mode_file().write_text(mode + "\n", encoding="utf-8")


DISCLAIMER = (
    "MijiaDesktop 是非官方客户端，与小米、米家没有隶属关系。"
    "仅供个人学习与研究。使用即表示你自行承担风险，并遵守小米与米家的服务条款。"
    "请只登录你自己的账号，不要把画面用于未授权的监视。"
)
