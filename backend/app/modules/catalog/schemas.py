"""Request and response bodies for lists with extra fields."""

import uuid

from app.core.schemas import WriteModel
from app.modules.catalog.reference import ReferenceCreate, ReferenceRead, ReferenceUpdate


class RepairServiceRead(ReferenceRead):
    # Repair item types the service applies to.
    item_type_ids: list[uuid.UUID]


class RepairServiceItemTypesSet(WriteModel):
    item_type_ids: list[uuid.UUID]


class MaintenanceTaskRead(ReferenceRead):
    equipment_type_id: uuid.UUID


class MaintenanceTaskCreate(ReferenceCreate):
    equipment_type_id: uuid.UUID


class SupplyRead(ReferenceRead):
    equipment_type_id: uuid.UUID | None


class SupplyCreate(ReferenceCreate):
    equipment_type_id: uuid.UUID | None = None


class SupplyUpdate(ReferenceUpdate):
    equipment_type_id: uuid.UUID | None = None
