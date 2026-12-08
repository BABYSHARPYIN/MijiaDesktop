import { useEffect, useState } from "react";
import { ApiError, api } from "../api";
import type { Meta } from "../types";

export function Login({ meta, onDone }: { meta: Meta | null; onDone: () => void }) {
  const [qr, setQr] = useState<string | null>(null);
  const [message, setMessage] = useState("正在准备二维码…");
  const [error, setError] = useState("");

  useEffect(() => {
    let stop = false;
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
  }, [onDone]);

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
        <p className="fine">{meta?.disclaimer}</p>
      </section>
    </main>
  );
}
