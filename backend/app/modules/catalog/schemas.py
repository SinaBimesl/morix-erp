"""Request and response bodies for lists with extra fields."""

import uuid

from pydantic import Field

from app.core.schemas import WriteModel
from app.modules.catalog.reference import ReferenceCreate, ReferenceRead, ReferenceUpdate


class RepairServiceRead(ReferenceRead):
    item_type_ids: list[uuid.UUID] = Field(description="Repair item types the service applies to.")


class RepairServiceItemTypesSet(WriteModel):
    item_type_ids: list[uuid.UUID]


class MaintenanceTaskRead(ReferenceRead):
    equipment_type_id: uuid.UUID


class MaintenanceTaskCreate(ReferenceCreate):
    equipment_type_id: uuid.UUID = Field(
        description="Existing equipment type. It must match the parent's type and is immutable."
    )


class SupplyRead(ReferenceRead):
    equipment_type_id: uuid.UUID | None


class SupplyCreate(ReferenceCreate):
    equipment_type_id: uuid.UUID | None = None


class SupplyUpdate(ReferenceUpdate):
    equipment_type_id: uuid.UUID | None = Field(
        default=None, description="Link an existing equipment type, or use null to clear the link."
    )
