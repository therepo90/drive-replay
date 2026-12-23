"""Drive recordings on disk: length-prefixed Frame messages, so a long drive is read frame by frame."""

from collections.abc import Iterable, Iterator
from pathlib import Path

from google.protobuf.message import DecodeError
from google.protobuf.proto import parse_length_prefixed, serialize_length_prefixed

from .gen import drive_pb2 as pb


class RecordingError(Exception):
    """The file is not a recording, or it is cut off."""


def write_recording(path: Path, frames: Iterable[pb.Frame]) -> int:
    """Writes the frames and returns how many there were."""
    count = 0
    with path.open("wb") as file:
        for frame in frames:
            serialize_length_prefixed(frame, file)
            count += 1
    return count


def read_recording(path: Path) -> Iterator[pb.Frame]:
    """Yields frames in file order; times have to grow, because comparing two recordings relies on it."""
    previous_ms = -1
    with path.open("rb") as file:
        while True:
            try:
                frame = parse_length_prefixed(pb.Frame, file)
            except (DecodeError, ValueError) as error:
                raise RecordingError(f"{path}: damaged after {previous_ms} ms") from error
            if frame is None:
                return
            if frame.time_ms <= previous_ms:
                raise RecordingError(f"{path}: frame {frame.time_ms} ms comes after {previous_ms} ms")
            previous_ms = frame.time_ms
            yield frame
