"""Public read interface for cross-context references."""

import uuid
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import unprocessable
from app.core.locks import transaction_lock
from app.modules.catalog.models import (
    ContactChannel,
    EquipmentType,
    MaintenanceTask,
    ProductCategory,
    ReferenceMixin,
    RepairItemType,
    RepairService,
    Supply,
    WarrantyCategory,
)


class CatalogKind(StrEnum):
    CONTACT_CHANNEL = "contact channel"
    EQUIPMENT_TYPE = "equipment type"
    PRODUCT = "product category"
    REPAIR_ITEM_TYPE = "repair item type"
    REPAIR_SERVICE = "repair service"
    SUPPLY = "supply"
    WARRANTY_CATEGORY = "warranty category"


_MODELS: dict[CatalogKind, type[ReferenceMixin]] = {
    CatalogKind.CONTACT_CHANNEL: ContactChannel,
    CatalogKind.EQUIPMENT_TYPE: EquipmentType,
    CatalogKind.PRODUCT: ProductCategory,
    CatalogKind.REPAIR_ITEM_TYPE: RepairItemType,
    CatalogKind.REPAIR_SERVICE: RepairService,
    CatalogKind.SUPPLY: Supply,
    CatalogKind.WARRANTY_CATEGORY: WarrantyCategory,
}


def _active(session: Session, kind: CatalogKind, row_id: uuid.UUID) -> ReferenceMixin:
    # Preserve the selected classification through this transaction. Shared
    # row locks allow other business requests to use the same reference.
    row = session.get(_MODELS[kind], row_id, with_for_update={"read": True})
    if row is None or not row.is_active:
        raise unprocessable(f"{kind} must exist and be active")
    return row


def require_active(session: Session, kind: CatalogKind, row_id: uuid.UUID) -> None:
    _active(session, kind, row_id)


def require_repair_services(
    session: Session, item_type_id: uuid.UUID, service_ids: set[uuid.UUID]
) -> None:
    if not service_ids:
        return
    services = list(
        session.scalars(
            select(RepairService)
            .where(RepairService.id.in_(service_ids), RepairService.is_active)
            .order_by(RepairService.id)
            .with_for_update(read=True)
        )
    )
    if len(services) != len(service_ids):
        raise unprocessable("selected repair services must exist and be active")
    if any(item_type_id not in service.item_type_ids for service in services):
        raise unprocessable("selected repair services must apply to the item's type")


def require_maintenance_task(
    session: Session, equipment_type_id: uuid.UUID, task_id: uuid.UUID
) -> None:
    task = session.get(MaintenanceTask, task_id, with_for_update={"read": True})
    if task is None or not task.is_active or task.equipment_type_id != equipment_type_id:
        raise unprocessable("task must be active and match the equipment type")


def active_product_classification(session: Session, product_id: uuid.UUID) -> tuple[str, bool]:
    """Return the active product code and whether it belongs to parts and accessories."""
    transaction_lock(session, "tree:product_categories", shared=True)
    product = _active(session, CatalogKind.PRODUCT, product_id)
    current = product
    seen: set[uuid.UUID] = set()
    while current is not None and current.id not in seen:
        if current.code == "guitar-parts-accessories":
            return product.code, True
        seen.add(current.id)
        current = session.get(ProductCategory, current.parent_id) if current.parent_id else None
    return product.code, False
