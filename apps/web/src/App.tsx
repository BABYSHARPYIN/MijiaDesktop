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
  const finishLogin = useCallback(() => setAuthed(true), []);

  useEffect(() => watchSystemTheme(theme), [theme]);

  useEffect(() => {
    api.meta().then(setMeta).catch(() => setMeta(null));
    api.session()
      .then((session) => setAuthed(session.authenticated))
      .finally(() => setReady(true));
  }, []);

  function chooseTheme(next: ThemeChoice) {
    setTheme(next);
    applyTheme(next);
  }

  if (!ready) {
    return <main className="login-wrap"><p className="sub">正在连接本机服务…</p></main>;
  }
  if (!authed) {
    return <Login meta={meta} onDone={finishLogin} />;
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
