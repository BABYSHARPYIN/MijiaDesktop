# 004 Camera

Cameras are in v0.1, not a later milestone.

## What "live preview" means

- Mock: this process draws JPEG frames. Quality changes the pixel size. Mute is a flag (there is no audio track). Drag updates a simulated yaw/pitch and sends a direction only when the spec lists one. Close stops the generator.
- Helper: a program the user points at with `MIJIA_DESKTOP_CAMERA_HELPER`, or a micam jar they built themselves. The adapter reads `STREAM http://127.0.0.1:...` (or micam's `Streaming at:` line) and refuses any non-loopback URL. `.ts` needs ffmpeg on the machine. This is the remote path, because micam's own documentation is a CS2 relay rather than LAN-only. The jar is not shipped.
- Spec action: `start-hls-stream`, `start-rtsp-stream`, or `start-p2p-stream` only if `get_device_info` lists them. HTTP(S) is handed to the video element. RTSP is transcoded with ffmpeg when present. The note says this is often LAN-only.

If none of those produce a picture, the stage shows `camera_relay_unavailable` and does not pretend to be playing.

## PTZ

Drag maps to a spec action whose name contains `motor` or `ptz`, and only to a value-list entry whose description is left/right/up/down (or 左/右/上/下). If the spec has no such enum, the API returns `ptz_params` and sends nothing.

## Release

DELETE `/api/cameras/{did}/session` stops the generator and terminates the helper and ffmpeg child processes.
