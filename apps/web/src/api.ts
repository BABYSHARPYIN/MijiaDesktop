import type { CamSession, Detail, Grouped, Meta, QrState, Scene, Session, Speaker } from "./types";

const base = import.meta.env.VITE_API_BASE ?? "";

export class ApiError extends Error {
  code: string;
  constructor(message: string, code: string) {
    super(message);
    this.code = code;
  }
}

export function absUrl(path: string): string {
  if (path.startsWith("http://") || path.startsWith("https://") || path.startsWith("data:")) return path;
  return `${base}${path}`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${base}${path}`, {
    ...init,
    headers: {
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });
  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    throw new ApiError(data?.message || response.statusText, data?.code || "http");
  }
  return data as T;
}

const enc = encodeURIComponent;

export const api = {
  meta: () => request<Meta>("/api/meta"),
  session: () => request<Session>("/api/session"),
  startQr: () => request<QrState>("/api/auth/qr", { method: "POST" }),
  pollQr: () => request<QrState>("/api/auth/qr"),
  confirmQr: () => request<QrState>("/api/auth/qr/confirm", { method: "POST" }),
  logout: () => request<{ ok: boolean; removedAuthFile: boolean; mode: string }>("/api/auth/logout", { method: "POST" }),
  setMode: (mode: "mock" | "live") => request<Meta>("/api/mode", { method: "POST", body: JSON.stringify({ mode }) }),
  devices: () => request<Grouped>("/api/devices"),
  device: (did: string) => request<Detail>(`/api/devices/${enc(did)}`),
  setProp: (did: string, name: string, value: unknown) =>
    request<Detail>(`/api/devices/${enc(did)}/properties`, {
      method: "POST",
      body: JSON.stringify({ name, value }),
    }),
  runAction: (did: string, name: string) =>
    request<{ ok: boolean }>(`/api/devices/${enc(did)}/actions`, {
      method: "POST",
      body: JSON.stringify({ name }),
    }),
  scenes: () => request<{ scenes: Scene[] }>("/api/scenes"),
  runScene: (sceneId: string, homeId: string) =>
    request<{ ok: boolean }>(`/api/scenes/${enc(sceneId)}/run`, {
      method: "POST",
      body: JSON.stringify({ homeId }),
    }),
  speakers: () => request<{ speakers: Speaker[] }>("/api/xiaoai/speakers"),
  command: (did: string, text: string, quiet: boolean) =>
    request<{ ok: boolean }>("/api/xiaoai/command", {
      method: "POST",
      body: JSON.stringify({ did, text, quiet }),
    }),
  openCamera: (did: string, quality: string) =>
    request<CamSession>(`/api/cameras/${enc(did)}/session`, {
      method: "POST",
      body: JSON.stringify({ quality }),
    }),
  patchCamera: (did: string, body: { quality?: string; muted?: boolean }) =>
    request<CamSession>(`/api/cameras/${enc(did)}/session`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  closeCamera: (did: string) => request<{ ok: boolean }>(`/api/cameras/${enc(did)}/session`, { method: "DELETE" }),
  ptz: (did: string, dx: number, dy: number) =>
    request<CamSession & { direction?: string | null }>(`/api/cameras/${enc(did)}/ptz`, {
      method: "POST",
      body: JSON.stringify({ dx, dy }),
    }),
};
