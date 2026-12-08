import { useEffect, useRef, useState } from "react";
import { ApiError, absUrl, api } from "../api";
import type { CamSession, Device } from "../types";

export function CameraStage({ device, onClose }: { device: Device; onClose: () => void }) {
  const [session, setSession] = useState<CamSession | null>(null);
  const [error, setError] = useState("");
  const [hint, setHint] = useState("");
  const viewRef = useRef<HTMLDivElement>(null);
  const drag = useRef<{ x: number; y: number } | null>(null);
  const openSeq = useRef(0);
  const latestDid = useRef(device.did);
  const ptz = device.camera?.ptz ?? false;

  useEffect(() => {
    const mine = ++openSeq.current;
    latestDid.current = device.did;
    let alive = true;
    api.openCamera(device.did, "low")
      .then((next) => {
        if (alive && mine === openSeq.current) setSession(next);
      })
      .catch((err: unknown) => {
        if (alive && mine === openSeq.current) setError(err instanceof ApiError ? err.message : "无法打开画面");
      });
    return () => {
      alive = false;
      const didToClose = device.did;
      window.setTimeout(() => {
        const reopenedSameDevice = openSeq.current !== mine && latestDid.current === didToClose;
        if (!reopenedSameDevice) api.closeCamera(didToClose).catch(() => undefined);
      }, 0);
    };
  }, [device.did]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function setQuality(quality: string) {
    try {
      setSession(await api.patchCamera(device.did, { quality }));
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "切换画质失败");
    }
  }

  async function setMuted(muted: boolean) {
    try {
      setSession(await api.patchCamera(device.did, { muted }));
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "静音失败");
    }
  }

  async function nudge(dx: number, dy: number) {
    if (!ptz) return;
    try {
      const next = await api.ptz(device.did, dx, dy);
      setHint(next.direction ? `已发送：${next.direction}` : "");
      setSession((current) => current ? { ...current, yaw: next.yaw ?? current.yaw, pitch: next.pitch ?? current.pitch } : current);
    } catch (err: unknown) {
      setHint(err instanceof ApiError ? err.message : "云台失败");
    }
  }

  const yaw = session?.yaw ?? 0;
  const pitch = session?.pitch ?? 0;
  const reticle = {
    left: `${50 + (yaw / 140) * 35}%`,
    top: `${50 + (pitch / 40) * 30}%`,
  };

  return (
    <div className="cam-backdrop" onClick={onClose}>
      <section className="stage" onClick={(event) => event.stopPropagation()} aria-label={`${device.name}画面`}>
        <div
          className="stage-view"
          ref={viewRef}
          style={{ cursor: ptz ? "grab" : "default" }}
          onPointerDown={(event) => {
            if (!ptz) return;
            drag.current = { x: event.clientX, y: event.clientY };
            event.currentTarget.setPointerCapture(event.pointerId);
          }}
          onPointerMove={(event) => {
            if (!drag.current || !viewRef.current) return;
            const rect = viewRef.current.getBoundingClientRect();
            const dx = (event.clientX - drag.current.x) / rect.width;
            const dy = (event.clientY - drag.current.y) / rect.height;
            if (Math.hypot(dx, dy) < 0.04) return;
            drag.current = { x: event.clientX, y: event.clientY };
            nudge(dx, dy);
          }}
          onPointerUp={() => {
            drag.current = null;
          }}
        >
          {session?.player === "mjpeg" && session.streamPath && (
            <img src={absUrl(session.streamPath)} alt={`${device.name}实时画面`} />
          )}
          {session?.player === "video" && session.externalUrl && (
            <video src={session.externalUrl} autoPlay muted={session.muted} controls />
          )}
          {ptz && <i className="reticle" style={reticle} />}
        </div>
        {(session?.note || error) && (
          <p className="stage-caption">
            {error || session?.note}
            {session && !error && session.ptzFeedback === "local-hint" ? " 准星只表示这次拖动，不是摄像头回传的角度。" : ""}
          </p>
        )}
        {session?.audioPath && <audio src={absUrl(session.audioPath)} autoPlay muted={session.muted} />}
        <div className="toolbar">
          {(session?.qualities || []).map((quality) => (
            <button key={quality} aria-pressed={session?.quality === quality} onClick={() => setQuality(quality)}>
              {quality === "high" ? "高清" : "流畅"}
            </button>
          ))}
          <button aria-pressed={!!session?.muted} onClick={() => setMuted(!session?.muted)}>
            {session?.muted ? "已静音" : "静音"}
          </button>
          <span className="spacer" />
          <span className="meta" style={{ color: "rgba(255,255,255,0.72)" }}>{hint || (ptz ? "按住画面拖动可转云台" : "此设备规格没有云台")}</span>
          <button
            onClick={() => {
              const node = viewRef.current;
              if (!node) return;
              if (document.fullscreenElement) document.exitFullscreen();
              else node.requestFullscreen().catch(() => setHint("这个环境不能进入全屏"));
            }}
          >
            全屏
          </button>
          <button onClick={onClose}>关闭</button>
        </div>
      </section>
    </div>
  );
}
