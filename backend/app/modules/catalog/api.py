"""Catalog routes, mounted under /api/v1/catalog."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import audit
from app.core.crud import client_ip, get_or_404
from app.core.db import SessionDep
from app.core.errors import unprocessable
from app.core.openapi import error_response, unprocessable_response
from app.modules.catalog.models import (
    ContactChannel,
    EquipmentType,
    MaintenanceTask,
    ProductCategory,
    RepairItemType,
    RepairService,
    RepairServiceItemType,
    Supply,
    WarrantyCategory,
)
from app.modules.catalog.permissions import CATALOG_MANAGE, CATALOG_READ
from app.modules.catalog.reference import (
    ReferenceCreate,
    ReferenceRead,
    ReferenceUpdate,
    reference_router,
)
from app.modules.catalog.schemas import (
    MaintenanceTaskCreate,
    MaintenanceTaskRead,
    RepairServiceItemTypesSet,
    RepairServiceRead,
    SupplyCreate,
    SupplyRead,
    SupplyUpdate,
)
from app.modules.users.deps import Auth, permission_responses, require

router = APIRouter(prefix="/catalog", tags=["catalog"])
PERMISSIONS = {"read_permission": CATALOG_READ, "manage_permission": CATALOG_MANAGE}
PLAIN = {
    "read_schema": ReferenceRead,
    "create_schema": ReferenceCreate,
    "update_schema": ReferenceUpdate,
}


def _check_equipment_type(session: Session, equipment_type_id: uuid.UUID | None) -> None:
    if equipment_type_id is not None and session.get(EquipmentType, equipment_type_id) is None:
        raise unprocessable("unknown equipment_type_id")


def _check_maintenance_task(
    session: Session, task: MaintenanceTask | None, data: dict[str, Any]
) -> None:
    """A sub-task belongs to the same equipment type as its parent."""
    if task is None:
        _check_equipment_type(session, data["equipment_type_id"])
    equipment_type_id = task.equipment_type_id if task else data["equipment_type_id"]
    parent_id = data.get("parent_id")
    if parent_id is not None:
        parent = session.get(MaintenanceTask, parent_id)
        if parent is not None and parent.equipment_type_id != equipment_type_id:
            raise unprocessable("a sub-task must have the same equipment type as its parent")


def _check_supply(session: Session, supply: Supply | None, data: dict[str, Any]) -> None:
    _check_equipment_type(session, data.get("equipment_type_id"))


router.include_router(
    reference_router(
        ProductCategory,
        path="/product-categories",
        entity="product_category",
        label="product category",
        **PLAIN,
        **PERMISSIONS,
    )
)
router.include_router(
    reference_router(
        RepairItemType,
        path="/repair-item-types",
        entity="repair_item_type",
        label="repair item type",
        references=[(RepairServiceItemType.item_type_id, "repair services")],
        **PLAIN,
        **PERMISSIONS,
    )
)
router.include_router(
    reference_router(
        RepairService,
        path="/repair-services",
        entity="repair_service",
        label="repair service",
        read_schema=RepairServiceRead,
        create_schema=ReferenceCreate,
        update_schema=ReferenceUpdate,
        **PERMISSIONS,
    )
)
router.include_router(
    reference_router(
        EquipmentType,
        path="/equipment-types",
        entity="equipment_type",
        label="equipment type",
        references=[
            (MaintenanceTask.equipment_type_id, "maintenance tasks"),
            (Supply.equipment_type_id, "supplies"),
        ],
        **PLAIN,
        **PERMISSIONS,
    )
)
router.include_router(
    reference_router(
        MaintenanceTask,
        path="/maintenance-tasks",
        entity="maintenance_task",
        label="maintenance task",
        read_schema=MaintenanceTaskRead,
        create_schema=MaintenanceTaskCreate,
        update_schema=ReferenceUpdate,  # the equipment type never changes
        check=_check_maintenance_task,
        **PERMISSIONS,
    )
)
router.include_router(
    reference_router(
        Supply,
        path="/supplies",
        entity="supply",
        label="supply",
        read_schema=SupplyRead,
        create_schema=SupplyCreate,
        update_schema=SupplyUpdate,
        check=_check_supply,
        **PERMISSIONS,
    )
)
router.include_router(
    reference_router(
        ContactChannel,
        path="/contact-channels",
        entity="contact_channel",
        label="contact channel",
        **PLAIN,
        **PERMISSIONS,
    )
)


router.include_router(
    reference_router(
        WarrantyCategory,
        path="/warranty-categories",
        entity="warranty_category",
        label="warranty category",
        **PLAIN,
        **PERMISSIONS,
    )
)


@router.put(
    "/repair-services/{service_id}/item-types",
    summary="Replace a repair service's applicable item types",
    responses={
        **permission_responses(CATALOG_MANAGE),
        404: error_response("Repair service not found."),
        422: unprocessable_response("an item type ID is unknown"),
    },
)
def set_repair_service_item_types(
    service_id: uuid.UUID,
    body: RepairServiceItemTypesSet,
    auth: Annotated[Auth, Depends(require(CATALOG_MANAGE))],
    request: Request,
    session: SessionDep,
) -> RepairServiceRead:
    """Replace the applicable repair item types. Duplicate IDs are ignored and an empty list clears
    the set.
    """
    service = get_or_404(session, RepairService, service_id, "repair service", for_update=True)
    wanted = set(body.item_type_ids)
    # Protect the referenced keys until the replacement reaches the foreign keys.
    found = set(
        session.scalars(
            select(RepairItemType.id)
            .where(RepairItemType.id.in_(wanted))
            .order_by(RepairItemType.id)
            .with_for_update(read=True, key_share=True)
        )
    )
    if found != wanted:
        raise unprocessable("unknown item type id")
    # Change only what differs: replacing equal rows would insert a duplicate
    # primary key before the old row is deleted.
    current = {row.item_type_id for row in service.item_type_rows}
    service.item_type_rows = [
        row for row in service.item_type_rows if row.item_type_id in wanted
    ] + [RepairServiceItemType(item_type_id=i) for i in sorted(wanted - current)]
    session.flush()
    audit.record(
        session,
        "repair_service.item_types_set",
        actor_id=auth.user.id,
        entity_type="repair_service",
        entity_id=service.id,
        ip_address=client_ip(request),
        details={"item_type_ids": [str(i) for i in sorted(wanted)]},
    )
    return RepairServiceRead.model_validate(service)
