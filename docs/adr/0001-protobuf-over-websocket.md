# 0001: Protocol Buffers over WebSocket

Status: accepted

## Context

The page needs many small numeric records per second, has to jump to any moment, and the backend and frontend are written in different languages.

## Decision

Messages are defined once in `proto/drive.proto`. One binary WebSocket carries them; `ClientMessage` and `ServerMessage` wrap every type in a
`oneof`. The client asks for windows of time.

## Consequences

- Both sides get typed code from one file, and a changed field shows up in the TypeScript build.
- Messages cannot be read in the browser's network tab, unlike JSON.
- Generated code is committed, so running the project does not need `protoc`; it has to be regenerated after a schema change.
- gRPC-Web was not chosen: it needs a proxy and has no two-way streaming in the browser.
