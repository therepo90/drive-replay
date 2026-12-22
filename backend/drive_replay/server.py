"""WebSocket server: python -m drive_replay.server [--port 8765]"""

import argparse
import asyncio
import logging

from websockets.asyncio.server import ServerConnection, serve

from .protocol import answer, session_message

# The dev server and the Tauri window (its origin differs between Windows and the other systems).
ALLOWED_ORIGINS = ["http://localhost:4200", "http://tauri.localhost", "tauri://localhost"]
MAX_REQUEST_BYTES = 1024

log = logging.getLogger("drive_replay")


async def handle(connection: ServerConnection) -> None:
    log.info("client connected")
    await connection.send(session_message().SerializeToString())
    async for data in connection:
        reply = answer(data if isinstance(data, bytes) else data.encode())
        await connection.send(reply.SerializeToString())
    log.info("client disconnected")


async def run(host: str, port: int) -> None:
    async with serve(handle, host, port, origins=ALLOWED_ORIGINS, max_size=MAX_REQUEST_BYTES) as server:
        log.info("listening on ws://%s:%d", host, port)
        await server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="Streams the sample drive over WebSocket")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        asyncio.run(run(args.host, args.port))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
