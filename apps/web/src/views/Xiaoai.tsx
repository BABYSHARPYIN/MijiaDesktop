import { useEffect, useState } from "react";
import { ApiError, api, isUnauthenticated } from "../api";
import type { Speaker } from "../types";

export function Xiaoai({ onAuthLost }: { onAuthLost: () => void }) {
  const [speakers, setSpeakers] = useState<Speaker[]>([]);
  const [did, setDid] = useState("");
  const [text, setText] = useState("");
  const [quiet, setQuiet] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.speakers()
      .then((payload) => {
        setSpeakers(payload.speakers);
        setDid(payload.speakers[0]?.did || "");
      })
      .catch((err: unknown) => {
        if (isUnauthenticated(err)) {
          onAuthLost();
          return;
        }
        setError(err instanceof ApiError ? err.message : "音箱列表失败");
      });
  }, []);

  return (
    <section className="settings">
      <div className="page-head">
        <div>
          <h1>小爱</h1>
          <p className="sub">选择一台在线音箱，把文字交给 mijiaAPI 的 execute-text-directive。默认静默，和命令行 run 一致。</p>
        </div>
      </div>
      {speakers.length === 0 ? (
        <p className="empty">没有在线的小爱音箱。如果型号不是 wifispeaker，这里不会把它当成音箱。</p>
      ) : (
        <>
          <label>
            音箱
            <select value={did} onChange={(event) => setDid(event.target.value)}>
              {speakers.map((speaker) => (
                <option key={speaker.did} value={speaker.did}>{speaker.name}</option>
              ))}
            </select>
          </label>
          <label>
            文字指令
            <textarea value={text} onChange={(event) => setText(event.target.value)} placeholder="例如：把客厅灯打开" />
          </label>
          <label className="row">
            <span>静默执行，不播报回复</span>
            <button className="switch" role="switch" aria-checked={quiet} aria-label="静默执行" onClick={() => setQuiet(!quiet)}><i /></button>
          </label>
          <div>
            <button
              className="primary"
              onClick={() =>
                api.command(did, text, quiet)
                  .then(() => {
                    setMessage("已发送");
                    setError("");
                  })
                  .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "发送失败"))
              }
            >
              发送
            </button>
          </div>
        </>
      )}
      {message && <p className="toast">{message}</p>}
      {error && <p className="status bad">{error}</p>}
    </section>
  );
}
