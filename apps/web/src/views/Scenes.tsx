import { useEffect, useState } from "react";
import { ApiError, api, isUnauthenticated } from "../api";
import type { Scene } from "../types";

export function Scenes({ onAuthLost }: { onAuthLost: () => void }) {
  const [scenes, setScenes] = useState<Scene[]>([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.scenes()
      .then((payload) => setScenes(payload.scenes))
      .catch((err: unknown) => {
        if (isUnauthenticated(err)) {
          onAuthLost();
          return;
        }
        setError(err instanceof ApiError ? err.message : "场景列表失败");
      });
  }, []);

  return (
    <section>
      <div className="page-head">
        <div>
          <h1>场景</h1>
          <p className="sub">这里只列出米家的手动场景，和 App 里「智能 → 手动控制」一致。</p>
        </div>
      </div>
      {error && <p className="status bad">{error}</p>}
      <p className="toast">{message}</p>
      <div className="grid">
        {scenes.map((scene) => (
          <article className="card" key={scene.sceneId}>
            <header>
              <div>
                <h3>{scene.name}</h3>
                <p className="meta">{scene.home || "手动场景"}</p>
              </div>
            </header>
            <div className="actions">
              <button
                className="primary"
                onClick={() =>
                  api.runScene(scene.sceneId, scene.homeId)
                    .then(() => setMessage(`已执行「${scene.name}」`))
                    .catch((err: unknown) => setError(err instanceof ApiError ? err.message : "执行失败"))
                }
              >
                执行
              </button>
            </div>
          </article>
        ))}
      </div>
      {scenes.length === 0 && !error && <p className="empty">没有手动场景。</p>}
    </section>
  );
}
