import { useEffect, useState } from "react";
import { ApiError, api } from "../api";
import type { Control, Detail, Device } from "../types";

export function DeviceDetail({ device, onClose }: { device: Device; onClose: () => void }) {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [error, setError] = useState("");
  const [drafts, setDrafts] = useState<Record<string, string>>({});

  useEffect(() => {
    api.device(device.did).then(setDetail).catch((err: unknown) => setError(err instanceof ApiError ? err.message : "读不到设备"));
  }, [device.did]);

  async function commit(control: Control, value: unknown) {
    try {
      const next = await api.setProp(device.did, control.name, value);
      setDetail(next);
      setError("");
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "设置失败");
    }
  }

  return (
    <div className="detail-backdrop" onClick={onClose}>
      <aside className="sheet" onClick={(event) => event.stopPropagation()} aria-label="设备详情">
        <div className="row">
          <h2 style={{ margin: 0 }}>{device.name}</h2>
          <button className="ghost" onClick={onClose}>关闭</button>
        </div>
        <p className="meta">{device.home} · {device.room} · {device.model}</p>
        {error && <p className="status bad">{error}</p>}
        {(detail?.controls || []).map((control) => (
          <div className="control" key={`${control.kind}-${control.name}`}>
            {control.kind === "switch" && (
              <div className="row">
                <span>{control.label}</span>
                <button
                  className="switch"
                  role="switch"
                  aria-checked={!!control.value}
                  aria-label={control.label}
                  disabled={!control.writable}
                  onClick={() => commit(control, !control.value)}
                >
                  <i />
                </button>
              </div>
            )}
            {control.kind === "slider" && (
              <label>
                <span>{control.label}</span>
                <span>{String(drafts[control.name] ?? control.value ?? "")}</span>
                <input
                  type="range"
                  min={control.min ?? 0}
                  max={control.max ?? 100}
                  step={control.step || 1}
                  disabled={!control.writable}
                  value={Number(drafts[control.name] ?? control.value ?? control.min ?? 0)}
                  onChange={(event) => setDrafts({ ...drafts, [control.name]: event.target.value })}
                  onPointerUp={(event) => commit(control, Number((event.target as HTMLInputElement).value))}
                />
              </label>
            )}
            {control.kind === "select" && (
              <label>
                {control.label}
                <select
                  disabled={!control.writable}
                  value={String(control.value ?? "")}
                  onChange={(event) => {
                    const option = control.options.find((item) => String(item.value) === event.target.value);
                    commit(control, option ? option.value : event.target.value);
                  }}
                >
                  {control.options.map((option) => (
                    <option key={String(option.value)} value={String(option.value)}>{option.label}</option>
                  ))}
                </select>
              </label>
            )}
            {(control.kind === "number" || control.kind === "text") && (
              <label>
                {control.label}
                <input
                  type="text"
                  disabled={!control.writable}
                  value={drafts[control.name] ?? String(control.value ?? "")}
                  onChange={(event) => setDrafts({ ...drafts, [control.name]: event.target.value })}
                  onBlur={(event) => commit(control, control.kind === "number" ? Number(event.target.value) : event.target.value)}
                />
              </label>
            )}
            {control.kind === "action" && (
              <button className="ghost" onClick={() => api.runAction(device.did, control.name).then(() => api.device(device.did).then(setDetail)).catch((err: unknown) => setError(err instanceof Error ? err.message : "动作失败"))}>
                {control.label}
              </button>
            )}
          </div>
        ))}
      </aside>
    </div>
  );
}
