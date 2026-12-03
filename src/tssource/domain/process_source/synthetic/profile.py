"""Freeze the reviewed heated-vessel/feed/pump approximation and original scan policies."""

from dataclasses import dataclass

from tssource.domain.plant.model import ScanClass
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import PointDataType, SourcePoint

SOURCE_ID = "synthetic:reference-v1"


@dataclass(frozen=True, slots=True)
class ReferenceChannel:
    """Bind one meaningful source channel to the frozen response and noise constants."""

    point: SourcePoint
    centre: float
    gain: float
    setpoint_gain: float
    tau: float
    delay: int
    noise_sd: float

    @property
    def span(self) -> float:
        """Return the declared synthetic engineering span for analytic tolerances."""
        lower, upper = self.bounds
        return upper - lower

    @property
    def bounds(self) -> tuple[float, float]:
        """Require explicit bounds before clipping this synthetic profile's clean values."""
        if self.point.range_min is None or self.point.range_max is None:
            raise SourceError("synthetic reference channel requires engineering bounds")
        return self.point.range_min, self.point.range_max


def _channel(
    name: str,
    role: str,
    unit: str,
    upper: float,
    centre: float,
    gain: float,
    setpoint: float,
    tau: float,
    delay: int,
    noise: float,
    policy: ScanClass,
    data_type: PointDataType = PointDataType.FLOAT64,
) -> ReferenceChannel:
    """Construct a fixed profile entry, retaining explicit type, equipment and range."""
    return ReferenceChannel(
        SourcePoint(
            f"{SOURCE_ID}:{name}",
            name,
            role,
            name.split(".")[0],
            unit,
            data_type,
            policy,
            0.0,
            upper,
        ),
        centre,
        gain,
        setpoint,
        tau,
        delay,
        noise,
    )


@dataclass(frozen=True, slots=True)
class ReferenceProcessProfile:
    """Expose reference-v1 as immutable metadata rather than a tunable physical model."""

    @property
    def channels(self) -> tuple[ReferenceChannel, ...]:
        """Return all ten reviewed channels in stable canonical output order."""
        return CHANNELS


CHANNELS = (
    _channel(
        "flow.pv", "Feed measurement", "m3/h", 200, 80, 10, 10, 10, 0, 0.30, ScanClass.ONE_SECOND
    ),
    _channel(
        "flow.sp", "Controller setpoint", "m3/h", 200, 80, 0, 10, 0, 0, 0, ScanClass.ONE_SECOND
    ),
    _channel(
        "flow.out", "Controller output", "%", 100, 40, 2, 5, 5, 0, 0.10, ScanClass.FIVE_SECONDS
    ),
    _channel(
        "pump.pressure",
        "Discharge measurement",
        "kPa",
        1500,
        600,
        30,
        25,
        15,
        2,
        1,
        ScanClass.FIVE_SECONDS,
    ),
    _channel(
        "vessel.level",
        "Level measurement",
        "%",
        100,
        55,
        3,
        2,
        90,
        5,
        0.05,
        ScanClass.FIVE_SECONDS,
    ),
    _channel(
        "vessel.temperature",
        "Temperature measurement",
        "degC",
        200,
        80,
        -2,
        -1,
        120,
        20,
        0.10,
        ScanClass.THIRTY_SECONDS,
    ),
    _channel(
        "vessel.pressure",
        "Pressure measurement",
        "kPa",
        1000,
        250,
        10,
        3,
        30,
        5,
        0.50,
        ScanClass.ONE_MINUTE,
    ),
    _channel(
        "analyzer.concentration",
        "Ideal analyzer",
        "%",
        100,
        50,
        1,
        0.5,
        60,
        10,
        0.01,
        ScanClass.LAB,
    ),
    _channel(
        "pump.mode",
        "Declared operating mode",
        "1",
        2,
        1,
        0,
        0,
        0,
        0,
        0,
        ScanClass.EXCEPTION,
        PointDataType.INT32,
    ),
    _channel(
        "vessel.alarm",
        "High-level alarm",
        "1",
        1,
        0,
        0,
        0,
        0,
        0,
        0,
        ScanClass.EXCEPTION,
        PointDataType.BOOL,
    ),
)
