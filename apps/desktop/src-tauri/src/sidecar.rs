//! Starts the bundled `mijia-api` binary next to the macOS executable and stops it on quit.
//!
//! Tauri's bundler copies `binaries/mijia-api-<target>` to `Contents/MacOS/mijia-api`
//! (suffix removed). Debug builds do not spawn it; `./scripts/agent-dev.sh` owns the API then.

use std::fs::{self, OpenOptions};
use std::io::{Read, Write};
use std::net::{TcpStream, ToSocketAddrs};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::time::Duration;

use tauri::{AppHandle, Manager};

const API_HOST: &str = "127.0.0.1";
const API_PORT: u16 = 8787;

pub struct Sidecar(Mutex<Option<Child>>);

pub fn host_triple() -> &'static str {
    match (std::env::consts::OS, std::env::consts::ARCH) {
        ("macos", "aarch64") => "aarch64-apple-darwin",
        ("macos", "x86_64") => "x86_64-apple-darwin",
        ("linux", "x86_64") => "x86_64-unknown-linux-gnu",
        ("linux", "aarch64") => "aarch64-unknown-linux-gnu",
        ("windows", "x86_64") => "x86_64-pc-windows-msvc",
        ("windows", "aarch64") => "aarch64-pc-windows-msvc",
        _ => "unknown-unknown-unknown",
    }
}

/// Candidate paths, preferred first. The packaged app uses the plain name.
pub fn sidecar_candidates(exe: &Path) -> Vec<PathBuf> {
    let Some(dir) = exe.parent() else {
        return Vec::new();
    };
    let triple = host_triple();
    vec![
        dir.join("mijia-api"),
        dir.join(format!("mijia-api-{triple}")),
        dir.join("binaries").join(format!("mijia-api-{triple}")),
    ]
}

pub fn find_sidecar_from(exe: &Path) -> Option<PathBuf> {
    sidecar_candidates(exe)
        .into_iter()
        .find(|path| path.is_file())
}

pub fn response_is_mijia_health(bytes: &[u8]) -> bool {
    let text = String::from_utf8_lossy(bytes);
    let head = text.split("\r\n\r\n").next().unwrap_or("");
    let status_ok = head.starts_with("HTTP/1.1 200") || head.starts_with("HTTP/1.0 200");
    status_ok && text.contains("MijiaDesktop")
}

fn manage_sidecar() -> bool {
    if std::env::var("MIJIA_DESKTOP_NO_SIDECAR").ok().as_deref() == Some("1") {
        return false;
    }
    cfg!(target_os = "macos") && !cfg!(debug_assertions)
}

fn log_dir() -> PathBuf {
    if let Ok(home) = std::env::var("HOME") {
        if cfg!(target_os = "macos") {
            return PathBuf::from(home).join("Library/Logs/MijiaDesktop");
        }
        return PathBuf::from(home).join(".local/share/mijia-desktop/logs");
    }
    std::env::temp_dir().join("mijia-desktop-logs")
}

fn log_path() -> PathBuf {
    log_dir().join("api.log")
}

fn append_log(message: &str) {
    let dir = log_dir();
    if fs::create_dir_all(&dir).is_err() {
        return;
    }
    if let Ok(mut file) = OpenOptions::new().create(true).append(true).open(log_path()) {
        let _ = writeln!(file, "{message}");
    }
}

fn alert(message: &str) {
    eprintln!("MijiaDesktop: {message}");
    append_log(message);
    #[cfg(target_os = "macos")]
    {
        let escaped = message
            .replace('\\', "\\\\")
            .replace('"', "\\\"")
            .replace('\n', " ");
        let script = format!("display alert \"MijiaDesktop\" message \"{escaped}\"");
        let _ = Command::new("osascript").arg("-e").arg(script).status();
    }
}

fn api_is_healthy() -> bool {
    let addr = format!("{API_HOST}:{API_PORT}");
    let Ok(mut addrs) = addr.to_socket_addrs() else {
        return false;
    };
    let Some(sockaddr) = addrs.next() else {
        return false;
    };
    let Ok(mut stream) = TcpStream::connect_timeout(&sockaddr, Duration::from_millis(300)) else {
        return false;
    };
    stream.set_read_timeout(Some(Duration::from_millis(700))).ok();
    stream.set_write_timeout(Some(Duration::from_millis(300))).ok();
    let request = format!(
        "GET /api/health HTTP/1.1\r\nHost: {API_HOST}\r\nConnection: close\r\nAccept: application/json\r\n\r\n"
    );
    if stream.write_all(request.as_bytes()).is_err() {
        return false;
    }
    let mut buf = Vec::new();
    let _ = stream.read_to_end(&mut buf);
    response_is_mijia_health(&buf)
}

fn path_with_brew() -> String {
    let inherited = std::env::var("PATH").unwrap_or_default();
    let prefix = "/opt/homebrew/bin:/usr/local/bin";
    if inherited.is_empty() {
        format!("{prefix}:/usr/bin:/bin:/usr/sbin:/sbin")
    } else if inherited.split(':').any(|item| item == "/opt/homebrew/bin") {
        inherited
    } else {
        format!("{prefix}:{inherited}")
    }
}

fn spawn_sidecar() -> Result<Child, String> {
    let exe = std::env::current_exe().map_err(|err| err.to_string())?;
    let binary = find_sidecar_from(&exe).ok_or_else(|| {
        let triple = host_triple();
        format!(
            "找不到捆绑的接口程序 mijia-api（期望在 App 可执行文件旁边，构建时的文件名是 mijia-api-{triple}）。请用 ./scripts/build-mac.sh 重新打包。"
        )
    })?;
    let dir = log_dir();
    fs::create_dir_all(&dir).map_err(|err| err.to_string())?;
    let mut log_file = OpenOptions::new()
        .create(true)
        .append(true)
        .open(log_path())
        .map_err(|err| err.to_string())?;
    let _ = writeln!(log_file, "starting {}", binary.display());
    let stdout = log_file.try_clone().map_err(|err| err.to_string())?;
    let mut command = Command::new(&binary);
    command
        .current_dir(&dir)
        .env("MIJIA_DESKTOP_HOST", API_HOST)
        .env("MIJIA_DESKTOP_PORT", API_PORT.to_string())
        .env("PATH", path_with_brew())
        .stdin(Stdio::null())
        .stdout(Stdio::from(stdout))
        .stderr(Stdio::from(log_file));
    #[cfg(unix)]
    {
        use std::os::unix::process::CommandExt;
        command.process_group(0);
    }
    command
        .spawn()
        .map_err(|err| format!("无法启动 {}: {err}", binary.display()))
}

pub fn terminate(child: &mut Child) {
    let pid = child.id();
    #[cfg(unix)]
    unsafe {
        libc::kill(-(pid as i32), libc::SIGTERM);
    }
    let started = std::time::Instant::now();
    loop {
        match child.try_wait() {
            Ok(Some(_)) => return,
            Ok(None) if started.elapsed() < Duration::from_secs(2) => {
                std::thread::sleep(Duration::from_millis(50));
            }
            _ => break,
        }
    }
    #[cfg(unix)]
    unsafe {
        libc::kill(-(pid as i32), libc::SIGKILL);
    }
    let _ = child.kill();
    let _ = child.wait();
}

pub fn start(app: &AppHandle) {
    if !manage_sidecar() {
        return;
    }
    if api_is_healthy() {
        append_log("API already listening on 127.0.0.1:8787; the app will use it and will not stop it on quit");
        return;
    }
    match spawn_sidecar() {
        Ok(child) => {
            app.manage(Sidecar(Mutex::new(Some(child))));
        }
        Err(message) => alert(&message),
    }
}

pub fn stop(app: &AppHandle) {
    let Some(state) = app.try_state::<Sidecar>() else {
        return;
    };
    let Ok(mut guard) = state.0.lock() else {
        return;
    };
    if let Some(mut child) = guard.take() {
        append_log("stopping bundled API");
        terminate(&mut child);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn health_body_must_name_the_app() {
        assert!(response_is_mijia_health(
            b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n\r\n{\"ok\":true,\"name\":\"MijiaDesktop\"}"
        ));
        assert!(!response_is_mijia_health(
            b"HTTP/1.1 200 OK\r\n\r\n{\"name\":\"other\"}"
        ));
        assert!(!response_is_mijia_health(
            b"HTTP/1.1 404 Not Found\r\n\r\nMijiaDesktop"
        ));
    }

    #[test]
    fn packaged_name_is_preferred_over_the_triple() {
        let dir = std::env::temp_dir().join(format!("mijia-sidecar-test-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        let exe = dir.join("MijiaDesktop");
        fs::write(&exe, b"exe").unwrap();
        let plain = dir.join("mijia-api");
        fs::write(&plain, b"api").unwrap();
        let triple = dir.join(format!("mijia-api-{}", host_triple()));
        fs::write(&triple, b"dev").unwrap();
        assert_eq!(find_sidecar_from(&exe).unwrap(), plain);
        fs::remove_file(&plain).unwrap();
        assert_eq!(find_sidecar_from(&exe).unwrap(), triple);
        fs::remove_dir_all(&dir).unwrap();
    }
}
