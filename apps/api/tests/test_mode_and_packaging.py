import os
import platform
import shutil
import stat
import subprocess
from pathlib import Path

from fastapi.testclient import TestClient

from mijia_desktop import settings
from mijia_desktop.main import create_app

ROOT = Path(__file__).resolve().parents[3]
PICKER = ROOT / "scripts" / "python_picker.sh"


def _fake_python(path: Path, ok: bool) -> None:
    path.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "-c" ]; then\n'
        f"  exit {0 if ok else 1}\n"
        "fi\n"
        "exit 0\n",
        encoding="utf-8",
    )
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _run_picker(path_dir: Path, extra: dict | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PATH"] = str(path_dir)
    env["MIJIA_SKIP_UV"] = "1"
    env.pop("MIJIA_PYTHON", None)
    if extra:
        env.update(extra)
    bash = shutil.which("bash") or "/bin/bash"
    return subprocess.run(
        [bash, str(PICKER)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_picker_prefers_python312_over_system_python3(tmp_path: Path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _fake_python(bindir / "python3", ok=False)
    _fake_python(bindir / "python3.12", ok=True)
    result = _run_picker(bindir)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == str(bindir / "python3.12")


def test_picker_uses_python3_when_it_is_new_enough(tmp_path: Path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _fake_python(bindir / "python3", ok=True)
    result = _run_picker(bindir)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == str(bindir / "python3")


def test_picker_honors_mijia_python(tmp_path: Path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    chosen = tmp_path / "custom-python"
    _fake_python(bindir / "python3", ok=True)
    _fake_python(chosen, ok=True)
    result = _run_picker(bindir, {"MIJIA_PYTHON": str(chosen)})
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == str(chosen)


def test_picker_explains_when_nothing_is_new_enough(tmp_path: Path):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    _fake_python(bindir / "python3", ok=False)
    result = _run_picker(bindir)
    assert result.returncode == 1
    assert "3.10" in result.stderr
    assert "python@3.12" in result.stderr


def test_stale_venv_detects_old_interpreter(tmp_path: Path):
    root = tmp_path / "repo"
    bindir = root / ".venv" / "bin"
    bindir.mkdir(parents=True)
    _fake_python(bindir / "python", ok=False)
    script = (
        f'source "{PICKER}"; '
        f'if venv_is_stale "{root}"; then echo stale; else echo fresh; fi'
    )
    result = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False)
    assert result.stdout.strip() == "stale"
    _fake_python(bindir / "python", ok=True)
    result = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=False)
    assert result.stdout.strip() == "fresh"


def test_build_mac_does_not_emit_a_dmg_off_darwin():
    if platform.system() == "Darwin":
        return
    result = subprocess.run(
        ["bash", str(ROOT / "scripts" / "build-mac.sh")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "no DMG was produced" in result.stdout
    assert "Linux CI cannot" in result.stdout
    assert "docs/PUBLISH.md" in result.stdout


def test_saved_mode_file_and_env_override(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("MIJIA_DESKTOP_CONFIG", str(tmp_path))
    monkeypatch.delenv("MIJIA_DESKTOP_MODE", raising=False)
    assert settings.resolve_mode() == "mock"
    settings.write_mode("live")
    assert (tmp_path / "mode").read_text(encoding="utf-8").strip() == "live"
    assert settings.resolve_mode() == "live"
    monkeypatch.setenv("MIJIA_DESKTOP_MODE", "mock")
    assert settings.resolve_mode() == "mock"
    assert settings.resolve_mode("live") == "live"


def test_mode_switch_stays_on_the_mock_side_until_asked(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("MIJIA_DESKTOP_CONFIG", str(tmp_path))
    monkeypatch.delenv("MIJIA_DESKTOP_MODE", raising=False)
    monkeypatch.setattr(settings, "AUTH_PATH", tmp_path / "auth.json")
    (tmp_path / "mode").write_text("live\n", encoding="utf-8")
    with TestClient(create_app(mode="mock")) as client:
        assert client.get("/api/meta").json()["mode"] == "mock"
        rejected = client.post("/api/mode", json={"mode": "nope"})
        assert rejected.status_code == 400
        assert rejected.json()["code"] == "bad_mode"
        assert client.get("/api/meta").json()["mode"] == "mock"

        started = client.post("/api/auth/qr")
        assert started.json()["status"] == "pending"
        assert client.post("/api/auth/qr/confirm").json()["status"] == "authenticated"

        switched = client.post("/api/mode", json={"mode": "live"})
        assert switched.status_code == 200, switched.text
        body = switched.json()
        assert body["mode"] == "live"
        assert "serviceToken" not in body
        assert client.get("/api/session").json()["authenticated"] is False
        assert client.get("/api/devices").status_code == 401
        assert client.post("/api/auth/qr/confirm").status_code == 405

        back = client.post("/api/mode", json={"mode": "mock"})
        assert back.json()["mode"] == "mock"
        assert client.get("/api/devices").status_code == 401
    assert (tmp_path / "mode").read_text(encoding="utf-8").strip() == "mock"
