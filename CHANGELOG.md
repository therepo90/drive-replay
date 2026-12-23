# Changelog

## 2026-12-23 – Compare two detector versions

### Added
- Comparison of two detector versions on the same drive: precision, recall and IoU per object kind, and the moments where the new version is worse.
- Drive recordings in files, and two simulated detectors to try the comparison on.

## 2026-12-23 – First prototype

### Added
- Replay of a simulated drive: three synchronized camera videos with detections, 3D view, telemetry charts and event markers.
- Python server that streams frames as Protocol Buffers over WebSocket.
- Tauri desktop shell and GitLab CI pipeline.
