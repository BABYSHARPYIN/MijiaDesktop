export type ThemeChoice = "light" | "dark" | "system";

export type Control = {
  kind: "switch" | "slider" | "select" | "number" | "text" | "action";
  name: string;
  label: string;
  value: boolean | number | string | null;
  writable: boolean;
  min: number | null;
  max: number | null;
  step: number | null;
  options: { value: string | number | boolean; label: string }[];
};

export type Device = {
  did: string;
  name: string;
  model: string;
  specType: string;
  online: boolean | null;
  kind: string;
  room?: string;
  home?: string;
  power: { name: string; value: boolean | null; writable: boolean } | null;
  camera: { preview: boolean; ptz: boolean } | null;
};

export type Grouped = {
  homes: { id: string; name: string; rooms: { id: string; name: string; devices: Device[] }[] }[];
};

export type Detail = { device: Device; controls: Control[] };

export type Scene = { sceneId: string; name: string; homeId: string; home?: string };

export type Speaker = { did: string; name: string; online: boolean };

export type CamSession = {
  id: string;
  did: string;
  quality: string;
  qualities: string[];
  muted: boolean;
  ptz: boolean;
  yaw: number | null;
  pitch: number | null;
  ptzFeedback: string;
  player: "mjpeg" | "video";
  streamPath: string | null;
  audioPath: string | null;
  externalUrl: string | null;
  transport: string;
  note: string;
};

export type Meta = {
  name: string;
  version: string;
  mode: string;
  disclaimer: string;
  cameraHelper: boolean;
  micamJar: boolean;
  ffmpeg: boolean;
  authPath: string | null;
};

export type Session = { authenticated: boolean; account: string | null; mode: string };

export type QrState = { status: string; qrUrl?: string | null; message?: string | null };
