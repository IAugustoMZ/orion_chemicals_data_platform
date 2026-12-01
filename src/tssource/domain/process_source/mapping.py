"""Only an explicit matching plant identity may supply inherited instrument policies."""

from dataclasses import replace

from tssource.domain.plant.model import Plant
from tssource.domain.process_source.errors import SourceError
from tssource.domain.process_source.point import SourcePoint
from tssource.domain.process_source.validation import text


def bind_to_plant(point: SourcePoint, instrument_id: str, plant: Plant) -> SourcePoint:
    """Bind a reviewed source point to an exact plant instrument without guessed conversions.

    Raises:
        SourceError: identity, equipment, units or data type cannot be reconciled exactly.
    """
    text(instrument_id, "plant instrument identity")
    instrument = next((item for item in plant.instruments if item.id == instrument_id), None)
    if instrument is None:
        raise SourceError("unknown plant instrument identity")
    if point.equipment_id != instrument.equipment_id:
        raise SourceError("source equipment does not match the explicit plant binding")
    if point.unit != instrument.canonical_unit or point.data_type.value != instrument.data_type:
        raise SourceError("source unit or data type does not match the plant binding")
    if point.plant_point_id is not None and point.plant_point_id != instrument_id:
        raise SourceError("source point already names a different plant identity")
    return replace(
        point,
        scan_class=instrument.scan_class,
        range_min=instrument.range_min,
        range_max=instrument.range_max,
        plant_point_id=instrument.id,
    )
