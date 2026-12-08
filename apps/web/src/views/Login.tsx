import { useEffect, useState } from "react";
import { ApiError, api } from "../api";
import type { Meta } from "../types";

export function Login({
  meta,
  onDone,
  onSwitchMode,
}: {
  meta: Meta | null;
  onDone: () => void;
  onSwitchMode: (mode: "mock" | "live") => Promise<void>;
}) {
  const [qr, setQr] = useState<string | null>(null);
  const [message, setMessage] = useState("正在准备二维码…");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let stop = false;
    setQr(null);
    setMessage(meta?.mode === "live" ? "正在获取米家二维码…" : "正在准备二维码…");
    setError("");
    api.startQr()
      .then((state) => {
        if (stop) return;
        if (state.status === "authenticated") onDone();
        setQr(state.qrUrl || null);
        setMessage(state.message || "请使用米家 App 扫描二维码");
      })
      .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "无法开始登录"));
    const timer = window.setInterval(() => {
      api.pollQr()
        .then((state) => {
          if (state.status === "authenticated") onDone();
          if (state.message) setMessage(state.message);
          if (state.status === "error" && state.message) setError(state.message);
        })
        .catch(() => undefined);
    }, 1500);
    return () => {
      stop = true;
      window.clearInterval(timer);
    };
  }, [onDone, meta?.mode]);

  function switchTo(mode: "mock" | "live") {
    setBusy(true);
    setError("");
    onSwitchMode(mode)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "无法切换模式"))
      .finally(() => setBusy(false));
  }

  return (
    <main className="login-wrap">
      <section className="login">
        <h1>MijiaDesktop</h1>
        <p className="sub">用电脑查看和控制你自己的米家设备</p>
        <div className="qr">{qr ? <img src={qr} alt="米家登录二维码" /> : <span className="sub">二维码准备中</span>}</div>
        <p>{message}</p>
        {error && <p className="status bad">{error}</p>}
        {meta?.mode !== "live" && (
          <p>
            <button
              className="primary"
              onClick={() => api.confirmQr().then(onDone).catch((err: unknown) => setError(err instanceof Error ? err.message : "确认失败"))}
            >
              模拟米家 App 扫码
            </button>
          </p>
        )}
        <p>
          {meta?.mode === "live" ? (
            <button className="ghost" disabled={busy} onClick={() => switchTo("mock")}>
              改用演示数据（不连接小米）
            </button>
          ) : (
            <button className="ghost" disabled={busy} onClick={() => switchTo("live")}>
              使用真实米家账号扫码
            </button>
          )}
        </p>
        <p className="fine">{meta?.disclaimer}</p>
      </section>
    </main>
  );
}
