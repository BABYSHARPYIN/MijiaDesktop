import { api } from "../api";
import type { Meta, ThemeChoice } from "../types";

const THEMES: { id: ThemeChoice; label: string }[] = [
  { id: "light", label: "浅色" },
  { id: "dark", label: "深色" },
  { id: "system", label: "跟随系统" },
];

export function Settings({
  meta,
  theme,
  onTheme,
  onLogout,
  onMode,
}: {
  meta: Meta | null;
  theme: ThemeChoice;
  onTheme: (theme: ThemeChoice) => void;
  onLogout: () => void;
  onMode: (mode: "mock" | "live") => Promise<void>;
}) {
  const current = meta?.mode === "live" ? "live" : "mock";
  return (
    <section className="settings">
      <div className="page-head">
        <div>
          <h1>设置</h1>
          <p className="sub">MijiaDesktop {meta?.version} · {meta?.mode === "live" ? "真实账号" : "演示数据"}</p>
        </div>
      </div>
      <div className="card">
        <h3 style={{ margin: "0 0 10px" }}>外观</h3>
        <div className="seg choice" role="group" aria-label="外观">
          {THEMES.map((item) => (
            <button key={item.id} aria-pressed={theme === item.id} onClick={() => onTheme(item.id)}>{item.label}</button>
          ))}
        </div>
      </div>
      <div className="card">
        <h3 style={{ margin: "0 0 10px" }}>数据来源</h3>
        <div className="seg choice" role="group" aria-label="数据来源">
          <button
            aria-pressed={current === "mock"}
            onClick={() => {
              if (current === "mock") return;
              if (!window.confirm("切换到演示数据会退出当前登录。米家登录文件会保留在本机。")) return;
              onMode("mock").catch((err: unknown) => window.alert(err instanceof Error ? err.message : "无法切换模式"));
            }}
          >
            演示数据
          </button>
          <button
            aria-pressed={current === "live"}
            onClick={() => {
              if (current === "live") return;
              if (!window.confirm("切换到真实账号会退出演示登录。用米家 App 扫码后才会连接小米。")) return;
              onMode("live").catch((err: unknown) => window.alert(err instanceof Error ? err.message : "无法切换模式"));
            }}
          >
            真实账号
          </button>
        </div>
        <p className="meta">
          {current === "live"
            ? "第一次打开默认是演示数据。真实账号可以离线改回来，选择会记在本机，下次双击仍生效。环境变量 MIJIA_DESKTOP_MODE 优先于这个选择。"
            : "演示数据在本机生成，不需要网络，也不会改动 ~/.config/mijia-api/auth.json。"}
        </p>
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>账号</h3>
        <p className="meta">
          {meta?.mode === "live"
            ? `登录文件与 mijiaAPI 命令行共用：${meta.authPath}`
            : "演示模式只保存在这个进程里，不会改动 ~/.config/mijia-api/auth.json。"}
        </p>
        <button
          className="ghost"
          onClick={() => {
            const live = meta?.mode === "live";
            const ok = window.confirm(live ? "退出会删除本机的 mijiaAPI 登录文件。" : "退出演示登录？");
            if (!ok) return;
            api.logout().then(onLogout);
          }}
        >
          退出登录
        </button>
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>摄像头</h3>
        <p className="meta">
          助手：{meta?.cameraHelper ? "已配置" : "未配置"} · micam jar：{meta?.micamJar ? "已指向" : "未指向"} · ffmpeg：{meta?.ffmpeg ? "可用" : "未安装"}
        </p>
        <p className="fine">
          远程画面不是 mijiaAPI 提供的。公网中继需要你自己准备实验性助手；上游 micam 没有许可证，所以这里不附带它。没有助手时，预览会直接说明原因。云台若写在设备规格里，仍然可以通过 mijiaAPI 发送。
        </p>
      </div>
      <p className="fine">{meta?.disclaimer} 本软件以 GPL-3.0-or-later 发布。</p>
    </section>
  );
}
