"""Scores a detector against the ground truth and finds the moments where a new version got worse."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from .gen import drive_pb2 as pb

MIN_IOU = 0.5
MAX_GAP_MS = 200


@dataclass
class Score:
    true_positives: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    iou_sum: float = 0.0

    def add(self, other: "Score") -> None:
        self.true_positives += other.true_positives
        self.false_positives += other.false_positives
        self.false_negatives += other.false_negatives
        self.iou_sum += other.iou_sum

    @property
    def errors(self) -> int:
        return self.false_positives + self.false_negatives

    @property
    def precision(self) -> float | None:
        """None when nothing was detected: there is no precision to speak of."""
        return _ratio(self.true_positives, self.true_positives + self.false_positives)

    @property
    def recall(self) -> float | None:
        return _ratio(self.true_positives, self.true_positives + self.false_negatives)

    @property
    def mean_iou(self) -> float | None:
        return _ratio(self.iou_sum, self.true_positives)


@dataclass
class Evaluation:
    """Scores per object kind (a value of pb.ObjectKind) and the number of errors in every frame."""

    by_kind: dict[int, Score] = field(default_factory=lambda: defaultdict(Score))
    errors_by_time: dict[int, int] = field(default_factory=dict)

    @property
    def total(self) -> Score:
        total = Score()
        for score in self.by_kind.values():
            total.add(score)
        return total


@dataclass(frozen=True)
class Regression:
    """A stretch of the drive where the candidate makes more errors than the baseline."""

    start_ms: int
    end_ms: int  # time of the last worse frame
    extra_errors: int


def iou(a: pb.Detection, b: pb.Detection) -> float:
    """Intersection over union of two boxes: 1 for the same box, 0 when they do not touch."""
    width = min(a.left + a.width, b.left + b.width) - max(a.left, b.left)
    height = min(a.top + a.height, b.top + b.height) - max(a.top, b.top)
    if width <= 0 or height <= 0:
        return 0.0
    common = width * height
    return common / (a.width * a.height + b.width * b.height - common)


def match(
    truth: Sequence[pb.Detection], detected: Sequence[pb.Detection], min_iou: float = MIN_IOU
) -> dict[int, Score]:
    """Pairs boxes of the same kind, the most confident detection choosing first; each true box is used once."""
    scores: dict[int, Score] = defaultdict(Score)
    unmatched = list(truth)
    for detection in sorted(detected, key=lambda d: d.confidence, reverse=True):
        candidates = [(iou(t, detection), i) for i, t in enumerate(unmatched) if t.kind == detection.kind]
        overlap, index = max(candidates, default=(0.0, -1))
        score = scores[detection.kind]
        if index >= 0 and overlap >= min_iou:
            unmatched.pop(index)
            score.true_positives += 1
            score.iou_sum += overlap
        else:
            score.false_positives += 1
    for missed in unmatched:
        scores[missed.kind].false_negatives += 1
    return scores


def evaluate(truth: Iterable[pb.Frame], detected: Iterable[pb.Frame], min_iou: float = MIN_IOU) -> Evaluation:
    """Both recordings have to hold the same frames; otherwise the scores would compare different moments."""
    result = Evaluation()
    for expected, actual in zip(truth, detected, strict=True):
        if expected.time_ms != actual.time_ms:
            raise ValueError(f"frames do not line up: {expected.time_ms} ms and {actual.time_ms} ms")
        found = {camera.camera_id: camera.detections for camera in actual.cameras}
        errors = 0
        for camera in expected.cameras:
            for kind, score in match(camera.detections, found.get(camera.camera_id, ()), min_iou).items():
                result.by_kind[kind].add(score)
                errors += score.errors
        result.errors_by_time[expected.time_ms] = errors
    return result


def find_regressions(baseline: Evaluation, candidate: Evaluation, max_gap_ms: int = MAX_GAP_MS) -> list[Regression]:
    """Joins worse frames no further apart than max_gap_ms, the biggest regression first."""
    found: list[Regression] = []
    for time_ms, errors in sorted(candidate.errors_by_time.items()):
        extra = errors - baseline.errors_by_time.get(time_ms, 0)
        if extra <= 0:
            continue
        if found and time_ms - found[-1].end_ms <= max_gap_ms:
            last = found.pop()
            found.append(Regression(last.start_ms, time_ms, last.extra_errors + extra))
        else:
            found.append(Regression(time_ms, time_ms, extra))
    return sorted(found, key=lambda r: r.extra_errors, reverse=True)


def _ratio(part: float, whole: float) -> float | None:
    return part / whole if whole else None
