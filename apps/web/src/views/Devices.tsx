import { useEffect, useState } from "react";
import { ApiError, api, isUnauthenticated } from "../api";
import type { Device, Grouped } from "../types";

function onlineLabel(device: Device) {
  if (device.online === false) return { text: "离线", className: "status bad" };
  if (device.online === true) return { text: "在线", className: "status on" };
  return { text: "状态未知", className: "status off" };
}

export function Devices({
  onOpen,
  onPreview,
  onAuthLost,
}: {
  onOpen: (device: Device) => void;
  onPreview: (device: Device) => void;
  onAuthLost: () => void;
}) {
  const [data, setData] = useState<Grouped | null>(null);
  const [homeId, setHomeId] = useState("all");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");

  function fail(err: unknown, fallback: string) {
    if (isUnauthenticated(err)) {
      onAuthLost();
      return;
    }
    setError(err instanceof ApiError ? err.message : fallback);
  }

  function load() {
    return api.devices().then(setData).catch((err: unknown) => fail(err, "设备列表失败"));
  }

  useEffect(() => {
    load();
  }, []);

  async function toggle(device: Device) {
    if (!device.power?.writable) return;
    setBusy(device.did);
    try {
      await api.setProp(device.did, device.power.name, !device.power.value);
      await load();
    } catch (err: unknown) {
      fail(err, "开关失败");
    } finally {
      setBusy("");
    }
  }

  const homes = data?.homes || [];
  const visible = homeId === "all" ? homes : homes.filter((home) => home.id === homeId);

  return (
    <section>
      <div className="page-head">
        <div>
          <h1>设备</h1>
          <p className="sub">按家庭和房间查看。有开关的设备可以直接拨动。</p>
        </div>
        {homes.length > 1 && (
          <div className="seg" role="group" aria-label="家庭">
            <button aria-pressed={homeId === "all"} onClick={() => setHomeId("all")}>全部</button>
            {homes.map((home) => (
              <button key={home.id} aria-pressed={homeId === home.id} onClick={() => setHomeId(home.id)}>{home.name}</button>
            ))}
          </div>
        )}
      </div>
      {error && <p className="status bad">{error}</p>}
      {visible.map((home) =>
        home.rooms.map((room) => (
          <section className="room" key={room.id}>
            <h2>{home.name} · {room.name}</h2>
            <div className="grid">
              {room.devices.map((device) => {
                const online = onlineLabel(device);
                return (
                  <article className="card" key={device.did}>
                    <header>
                      <div>
                        <h3>{device.name}</h3>
                        <p className="meta">{device.model || "未标注型号"}</p>
                      </div>
                      <span className={online.className}>{online.text}</span>
                    </header>
                    <div className="row">
                      <span className="meta">{device.power ? (device.power.value ? "开着" : "关着") : "没有开关"}</span>
                      {device.power?.writable && (
                        <button
                          className="switch"
                          role="switch"
                          aria-checked={!!device.power.value}
                          aria-label={`${device.name}开关`}
                          disabled={busy === device.did}
                          onClick={() => toggle(device)}
                        >
                          <i />
                        </button>
                      )}
                    </div>
                    <div className="actions">
                      <button className="ghost" onClick={() => onOpen(device)}>详情</button>
                      {device.camera?.preview && (
                        <button className="primary" onClick={() => onPreview(device)}>查看画面</button>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          </section>
        )),
      )}
      {data && homes.length === 0 && <p className="empty">这个账号下还没有设备。</p>}
    </section>
  );
}
