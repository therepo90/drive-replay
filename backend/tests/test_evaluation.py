from pathlib import Path

import pytest

from drive_replay.compare import report, write_sample
from drive_replay.evaluation import Evaluation, Regression, evaluate, find_regressions, iou, match
from drive_replay.gen import drive_pb2 as pb
from drive_replay.recording import RecordingError, read_recording, write_recording

CAR, TRUCK = pb.OBJECT_KIND_CAR, pb.OBJECT_KIND_TRUCK


def box(left: float, kind: int = CAR, confidence: float = 0.9) -> pb.Detection:
    return pb.Detection(kind=kind, confidence=confidence, left=left, top=0.5, width=0.2, height=0.2)


def frame(time_ms: int, *detections: pb.Detection) -> pb.Frame:
    return pb.Frame(time_ms=time_ms, cameras=[pb.CameraDetections(camera_id="front", detections=detections)])


def errors(by_time: dict[int, int]) -> Evaluation:
    return Evaluation(errors_by_time=by_time)


def test_iou_of_equal_shifted_and_separate_boxes():
    assert iou(box(0.1), box(0.1)) == pytest.approx(1)
    assert iou(box(0.1), box(0.2)) == pytest.approx(1 / 3)
    assert iou(box(0.1), box(0.6)) == 0


def test_second_box_on_the_same_object_is_a_false_positive():
    score = match([box(0.1)], [box(0.1), box(0.11, confidence=0.5)])[CAR]
    assert (score.true_positives, score.false_positives, score.false_negatives) == (1, 1, 0)


def test_wrong_kind_is_both_a_miss_and_a_false_positive():
    scores = match([box(0.1, TRUCK)], [box(0.1, CAR)])
    assert scores[TRUCK].false_negatives == 1
    assert scores[CAR].false_positives == 1


def test_camera_missing_from_the_detections_counts_as_misses():
    result = evaluate([frame(0, box(0.1))], [pb.Frame(time_ms=0)])
    assert result.total.recall == 0
    assert result.total.precision is None


@pytest.mark.parametrize("detected", [[frame(50)], [frame(0), frame(50)]])
def test_recordings_with_different_frames_are_rejected(detected: list[pb.Frame]):
    with pytest.raises(ValueError):
        evaluate([frame(0)], detected)


def test_close_worse_frames_become_one_regression_and_the_biggest_is_first():
    baseline = errors({0: 1, 50: 0, 100: 0, 150: 0, 1_000: 0})
    candidate = errors({0: 0, 50: 1, 100: 0, 150: 2, 1_000: 1})
    assert find_regressions(baseline, candidate) == [Regression(50, 150, 3), Regression(1_000, 1_000, 1)]


def test_recording_is_read_back_unchanged(tmp_path: Path):
    frames = [frame(0, box(0.1)), frame(50)]
    assert write_recording(tmp_path / "a.drive", frames) == 2
    assert list(read_recording(tmp_path / "a.drive")) == frames


def test_cut_off_recording_is_reported(tmp_path: Path):
    path = tmp_path / "a.drive"
    write_recording(path, [frame(0, box(0.1)), frame(50, box(0.1))])
    path.write_bytes(path.read_bytes()[:-5])
    with pytest.raises(RecordingError):
        list(read_recording(path))


def test_recording_with_frames_out_of_order_is_reported(tmp_path: Path):
    write_recording(tmp_path / "a.drive", [frame(50), frame(0)])
    with pytest.raises(RecordingError):
        list(read_recording(tmp_path / "a.drive"))


def test_report_on_the_sample_drive_shows_every_kind(tmp_path: Path):
    text = report(*write_sample(tmp_path))
    assert all(name in text for name in ("car", "truck", "pedestrian", "cyclist", "all"))
    assert "Candidate is worse in" in text
