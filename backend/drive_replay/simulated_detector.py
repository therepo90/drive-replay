"""Stand-ins for two versions of a detector: they spoil the true boxes in a repeatable way. No model runs here."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from random import Random

from .gen import drive_pb2 as pb


@dataclass(frozen=True)
class DetectorProfile:
    seed: int
    miss_rate: float  # chance to miss a big, clearly visible object
    small_miss_rate: float  # the same for a box lower than small_height
    jitter: float  # how far an edge moves, as a part of the box size
    small_height: float = 0.08


BASELINE = DetectorProfile(seed=1, miss_rate=0.02, small_miss_rate=0.25, jitter=0.06)
CANDIDATE = DetectorProfile(seed=2, miss_rate=0.01, small_miss_rate=0.40, jitter=0.03)


def detect(truth: Iterable[pb.Frame], profile: DetectorProfile) -> Iterator[pb.Frame]:
    random = Random(profile.seed)
    for frame in truth:
        result = pb.Frame()
        result.CopyFrom(frame)
        for camera in result.cameras:
            seen = [_shift(d, profile, random) for d in camera.detections if not _is_missed(d, profile, random)]
            del camera.detections[:]
            camera.detections.extend(seen)
        yield result


def _is_missed(detection: pb.Detection, profile: DetectorProfile, random: Random) -> bool:
    small = detection.height < profile.small_height
    return random.random() < (profile.small_miss_rate if small else profile.miss_rate)


def _shift(detection: pb.Detection, profile: DetectorProfile, random: Random) -> pb.Detection:
    shifted = pb.Detection()
    shifted.CopyFrom(detection)
    shifted.left += detection.width * random.uniform(-profile.jitter, profile.jitter)
    shifted.top += detection.height * random.uniform(-profile.jitter, profile.jitter)
    return shifted
