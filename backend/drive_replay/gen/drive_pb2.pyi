from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class EventKind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    EVENT_KIND_UNSPECIFIED: _ClassVar[EventKind]
    EVENT_KIND_CUT_IN: _ClassVar[EventKind]
    EVENT_KIND_HARD_BRAKING: _ClassVar[EventKind]
    EVENT_KIND_PEDESTRIAN: _ClassVar[EventKind]

class ObjectKind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    OBJECT_KIND_UNSPECIFIED: _ClassVar[ObjectKind]
    OBJECT_KIND_CAR: _ClassVar[ObjectKind]
    OBJECT_KIND_TRUCK: _ClassVar[ObjectKind]
    OBJECT_KIND_PEDESTRIAN: _ClassVar[ObjectKind]
    OBJECT_KIND_CYCLIST: _ClassVar[ObjectKind]
EVENT_KIND_UNSPECIFIED: EventKind
EVENT_KIND_CUT_IN: EventKind
EVENT_KIND_HARD_BRAKING: EventKind
EVENT_KIND_PEDESTRIAN: EventKind
OBJECT_KIND_UNSPECIFIED: ObjectKind
OBJECT_KIND_CAR: ObjectKind
OBJECT_KIND_TRUCK: ObjectKind
OBJECT_KIND_PEDESTRIAN: ObjectKind
OBJECT_KIND_CYCLIST: ObjectKind

class ClientMessage(_message.Message):
    __slots__ = ("frames",)
    FRAMES_FIELD_NUMBER: _ClassVar[int]
    frames: FrameRequest
    def __init__(self, frames: _Optional[_Union[FrameRequest, _Mapping]] = ...) -> None: ...

class FrameRequest(_message.Message):
    __slots__ = ("request_id", "start_ms", "end_ms")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    START_MS_FIELD_NUMBER: _ClassVar[int]
    END_MS_FIELD_NUMBER: _ClassVar[int]
    request_id: int
    start_ms: int
    end_ms: int
    def __init__(self, request_id: _Optional[int] = ..., start_ms: _Optional[int] = ..., end_ms: _Optional[int] = ...) -> None: ...

class ServerMessage(_message.Message):
    __slots__ = ("session", "batch", "error")
    SESSION_FIELD_NUMBER: _ClassVar[int]
    BATCH_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    session: SessionInfo
    batch: FrameBatch
    error: Error
    def __init__(self, session: _Optional[_Union[SessionInfo, _Mapping]] = ..., batch: _Optional[_Union[FrameBatch, _Mapping]] = ..., error: _Optional[_Union[Error, _Mapping]] = ...) -> None: ...

class Error(_message.Message):
    __slots__ = ("request_id", "message")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    request_id: int
    message: str
    def __init__(self, request_id: _Optional[int] = ..., message: _Optional[str] = ...) -> None: ...

class SessionInfo(_message.Message):
    __slots__ = ("id", "title", "duration_ms", "frame_interval_ms", "cameras", "telemetry", "events")
    ID_FIELD_NUMBER: _ClassVar[int]
    TITLE_FIELD_NUMBER: _ClassVar[int]
    DURATION_MS_FIELD_NUMBER: _ClassVar[int]
    FRAME_INTERVAL_MS_FIELD_NUMBER: _ClassVar[int]
    CAMERAS_FIELD_NUMBER: _ClassVar[int]
    TELEMETRY_FIELD_NUMBER: _ClassVar[int]
    EVENTS_FIELD_NUMBER: _ClassVar[int]
    id: str
    title: str
    duration_ms: int
    frame_interval_ms: int
    cameras: _containers.RepeatedCompositeFieldContainer[CameraInfo]
    telemetry: Telemetry
    events: _containers.RepeatedCompositeFieldContainer[DriveEvent]
    def __init__(self, id: _Optional[str] = ..., title: _Optional[str] = ..., duration_ms: _Optional[int] = ..., frame_interval_ms: _Optional[int] = ..., cameras: _Optional[_Iterable[_Union[CameraInfo, _Mapping]]] = ..., telemetry: _Optional[_Union[Telemetry, _Mapping]] = ..., events: _Optional[_Iterable[_Union[DriveEvent, _Mapping]]] = ...) -> None: ...

class CameraInfo(_message.Message):
    __slots__ = ("id", "label", "video_url")
    ID_FIELD_NUMBER: _ClassVar[int]
    LABEL_FIELD_NUMBER: _ClassVar[int]
    VIDEO_URL_FIELD_NUMBER: _ClassVar[int]
    id: str
    label: str
    video_url: str
    def __init__(self, id: _Optional[str] = ..., label: _Optional[str] = ..., video_url: _Optional[str] = ...) -> None: ...

class Telemetry(_message.Message):
    __slots__ = ("time_ms", "speed_kph", "acceleration", "brake_percent")
    TIME_MS_FIELD_NUMBER: _ClassVar[int]
    SPEED_KPH_FIELD_NUMBER: _ClassVar[int]
    ACCELERATION_FIELD_NUMBER: _ClassVar[int]
    BRAKE_PERCENT_FIELD_NUMBER: _ClassVar[int]
    time_ms: _containers.RepeatedScalarFieldContainer[int]
    speed_kph: _containers.RepeatedScalarFieldContainer[float]
    acceleration: _containers.RepeatedScalarFieldContainer[float]
    brake_percent: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, time_ms: _Optional[_Iterable[int]] = ..., speed_kph: _Optional[_Iterable[float]] = ..., acceleration: _Optional[_Iterable[float]] = ..., brake_percent: _Optional[_Iterable[float]] = ...) -> None: ...

class DriveEvent(_message.Message):
    __slots__ = ("kind", "label", "start_ms", "end_ms")
    KIND_FIELD_NUMBER: _ClassVar[int]
    LABEL_FIELD_NUMBER: _ClassVar[int]
    START_MS_FIELD_NUMBER: _ClassVar[int]
    END_MS_FIELD_NUMBER: _ClassVar[int]
    kind: EventKind
    label: str
    start_ms: int
    end_ms: int
    def __init__(self, kind: _Optional[_Union[EventKind, str]] = ..., label: _Optional[str] = ..., start_ms: _Optional[int] = ..., end_ms: _Optional[int] = ...) -> None: ...

class FrameBatch(_message.Message):
    __slots__ = ("request_id", "frames")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    FRAMES_FIELD_NUMBER: _ClassVar[int]
    request_id: int
    frames: _containers.RepeatedCompositeFieldContainer[Frame]
    def __init__(self, request_id: _Optional[int] = ..., frames: _Optional[_Iterable[_Union[Frame, _Mapping]]] = ...) -> None: ...

class Frame(_message.Message):
    __slots__ = ("time_ms", "ego", "objects", "cameras")
    TIME_MS_FIELD_NUMBER: _ClassVar[int]
    EGO_FIELD_NUMBER: _ClassVar[int]
    OBJECTS_FIELD_NUMBER: _ClassVar[int]
    CAMERAS_FIELD_NUMBER: _ClassVar[int]
    time_ms: int
    ego: EgoState
    objects: _containers.RepeatedCompositeFieldContainer[TrackedObject]
    cameras: _containers.RepeatedCompositeFieldContainer[CameraDetections]
    def __init__(self, time_ms: _Optional[int] = ..., ego: _Optional[_Union[EgoState, _Mapping]] = ..., objects: _Optional[_Iterable[_Union[TrackedObject, _Mapping]]] = ..., cameras: _Optional[_Iterable[_Union[CameraDetections, _Mapping]]] = ...) -> None: ...

class EgoState(_message.Message):
    __slots__ = ("speed_kph", "acceleration", "brake_percent", "distance_m")
    SPEED_KPH_FIELD_NUMBER: _ClassVar[int]
    ACCELERATION_FIELD_NUMBER: _ClassVar[int]
    BRAKE_PERCENT_FIELD_NUMBER: _ClassVar[int]
    DISTANCE_M_FIELD_NUMBER: _ClassVar[int]
    speed_kph: float
    acceleration: float
    brake_percent: float
    distance_m: float
    def __init__(self, speed_kph: _Optional[float] = ..., acceleration: _Optional[float] = ..., brake_percent: _Optional[float] = ..., distance_m: _Optional[float] = ...) -> None: ...

class TrackedObject(_message.Message):
    __slots__ = ("id", "kind", "x", "y", "length", "width", "height")
    ID_FIELD_NUMBER: _ClassVar[int]
    KIND_FIELD_NUMBER: _ClassVar[int]
    X_FIELD_NUMBER: _ClassVar[int]
    Y_FIELD_NUMBER: _ClassVar[int]
    LENGTH_FIELD_NUMBER: _ClassVar[int]
    WIDTH_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    id: int
    kind: ObjectKind
    x: float
    y: float
    length: float
    width: float
    height: float
    def __init__(self, id: _Optional[int] = ..., kind: _Optional[_Union[ObjectKind, str]] = ..., x: _Optional[float] = ..., y: _Optional[float] = ..., length: _Optional[float] = ..., width: _Optional[float] = ..., height: _Optional[float] = ...) -> None: ...

class CameraDetections(_message.Message):
    __slots__ = ("camera_id", "detections")
    CAMERA_ID_FIELD_NUMBER: _ClassVar[int]
    DETECTIONS_FIELD_NUMBER: _ClassVar[int]
    camera_id: str
    detections: _containers.RepeatedCompositeFieldContainer[Detection]
    def __init__(self, camera_id: _Optional[str] = ..., detections: _Optional[_Iterable[_Union[Detection, _Mapping]]] = ...) -> None: ...

class Detection(_message.Message):
    __slots__ = ("object_id", "kind", "confidence", "left", "top", "width", "height")
    OBJECT_ID_FIELD_NUMBER: _ClassVar[int]
    KIND_FIELD_NUMBER: _ClassVar[int]
    CONFIDENCE_FIELD_NUMBER: _ClassVar[int]
    LEFT_FIELD_NUMBER: _ClassVar[int]
    TOP_FIELD_NUMBER: _ClassVar[int]
    WIDTH_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    object_id: int
    kind: ObjectKind
    confidence: float
    left: float
    top: float
    width: float
    height: float
    def __init__(self, object_id: _Optional[int] = ..., kind: _Optional[_Union[ObjectKind, str]] = ..., confidence: _Optional[float] = ..., left: _Optional[float] = ..., top: _Optional[float] = ..., width: _Optional[float] = ..., height: _Optional[float] = ...) -> None: ...
