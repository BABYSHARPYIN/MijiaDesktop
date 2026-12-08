import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { applyTheme, readTheme, watchSystemTheme } from "./theme";
import type { Device, Meta, ThemeChoice } from "./types";
import { CameraStage } from "./views/CameraStage";
import { DeviceDetail } from "./views/DeviceDetail";
import { Devices } from "./views/Devices";
import { Login } from "./views/Login";
import { Scenes } from "./views/Scenes";
import { Settings } from "./views/Settings";
import { Xiaoai } from "./views/Xiaoai";

type Page = "devices" | "scenes" | "xiaoai" | "settings";

const NAV: { id: Page; label: string }[] = [
  { id: "devices", label: "设备" },
  { id: "scenes", label: "场景" },
  { id: "xiaoai", label: "小爱" },
  { id: "settings", label: "设置" },
];

export function App() {
  const [ready, setReady] = useState(false);
  const [authed, setAuthed] = useState(false);
  const [meta, setMeta] = useState<Meta | null>(null);
  const [page, setPage] = useState<Page>("devices");
  const [detail, setDetail] = useState<Device | null>(null);
  const [camera, setCamera] = useState<Device | null>(null);
  const [theme, setTheme] = useState<ThemeChoice>(readTheme());
  const [connectError, setConnectError] = useState("");
  const finishLogin = useCallback(() => setAuthed(true), []);
  const switchMode = useCallback(async (mode: "mock" | "live") => {
    const next = await api.setMode(mode);
    setMeta(next);
    try {
      const session = await api.session();
      setAuthed(session.authenticated);
    } catch {
      setAuthed(false);
    }
    setDetail(null);
    setCamera(null);
  }, []);

  useEffect(() => watchSystemTheme(theme), [theme]);

  useEffect(() => {
    let stop = false;
    async function connect() {
      for (let attempt = 0; attempt < 40 && !stop; attempt += 1) {
        try {
          const [nextMeta, session] = await Promise.all([api.meta(), api.session()]);
          if (stop) return;
          setMeta(nextMeta);
          setAuthed(session.authenticated);
          setConnectError("");
          setReady(true);
          return;
        } catch {
          await new Promise((resolve) => window.setTimeout(resolve, 750));
        }
      }
      if (!stop) {
        setConnectError("没有连上本机接口 127.0.0.1:8787。");
        setReady(true);
      }
    }
    connect();
    return () => {
      stop = true;
    };
  }, []);

  function chooseTheme(next: ThemeChoice) {
    setTheme(next);
    applyTheme(next);
  }

  if (!ready) {
    return <main className="login-wrap"><p className="sub">正在连接本机服务…</p></main>;
  }
  if (connectError) {
    return (
      <main className="login-wrap">
        <section className="login">
          <h1>MijiaDesktop</h1>
          <p className="status bad">{connectError}</p>
          <p className="sub">
            安装版会在打开时启动本机接口，并在退出时关掉它。开发时请先运行 ./scripts/agent-dev.sh。日志在 ~/Library/Logs/MijiaDesktop/api.log。
          </p>
        </section>
      </main>
    );
  }
  if (!authed) {
    return <Login meta={meta} onDone={finishLogin} onSwitchMode={switchMode} />;
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <strong>MijiaDesktop</strong>
          <span>米家，在桌面上</span>
        </div>
        <nav className="nav">
          {NAV.map((item) => (
            <button key={item.id} aria-current={page === item.id ? "page" : undefined} onClick={() => setPage(item.id)}>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="spacer" />
        <p className="mode-pill">{meta?.mode === "live" ? "已连接米家账号" : "演示模式 · 不会连接小米"}</p>
      </aside>
      <main className="main">
        {page === "devices" && <Devices onOpen={setDetail} onPreview={setCamera} />}
        {page === "scenes" && <Scenes />}
        {page === "xiaoai" && <Xiaoai />}
        {page === "settings" && (
          <Settings
            meta={meta}
            theme={theme}
            onTheme={chooseTheme}
            onMode={switchMode}
            onLogout={() => {
              setAuthed(false);
              setDetail(null);
              setCamera(null);
            }}
          />
        )}
      </main>
      {detail && <DeviceDetail device={detail} onClose={() => setDetail(null)} />}
      {camera && <CameraStage device={camera} onClose={() => setCamera(null)} />}
    </div>
  );
}
