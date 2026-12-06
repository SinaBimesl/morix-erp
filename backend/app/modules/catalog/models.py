"""Catalog tables. Each list's content is specified in docs/BUSINESS_REQUIREMENTS.md."""

import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.modules.catalog.reference import ReferenceMixin


class ProductCategory(ReferenceMixin, Base):
    """Production categories and variants (§1.4, BR-PRD-1..3)."""

    __tablename__ = "product_categories"


class RepairItemType(ReferenceMixin, Base):
    """What the workshop repairs (§1.1, BR-REP-1)."""

    __tablename__ = "repair_item_types"


class RepairServiceItemType(Base):
    """A repair service applies to a repair item type (BR-REP-2)."""

    __tablename__ = "repair_service_item_types"

    service_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repair_services.id", ondelete="CASCADE"), primary_key=True
    )
    # RESTRICT: an item type in use by a service cannot be deleted.
    item_type_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("repair_item_types.id", ondelete="RESTRICT"), primary_key=True, index=True
    )


class RepairService(ReferenceMixin, Base):
    """Services offered in Repair and Service (§1.1, BR-REP-2)."""

    __tablename__ = "repair_services"

    item_type_rows: Mapped[list[RepairServiceItemType]] = relationship(
        cascade="all, delete-orphan", lazy="selectin"
    )

    @property
    def item_type_ids(self) -> list[uuid.UUID]:
        return sorted(row.item_type_id for row in self.item_type_rows)


class EquipmentType(ReferenceMixin, Base):
    """Paint Department equipment (§1.2, BR-PNT-1)."""

    __tablename__ = "equipment_types"


class MaintenanceTask(ReferenceMixin, Base):
    """Maintenance task templates for an equipment type; may have sub-tasks (BR-PNT-1).

    A sub-task always belongs to the same equipment type as its parent.
    """

    __tablename__ = "maintenance_tasks"

    equipment_type_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("equipment_types.id", ondelete="RESTRICT"), index=True
    )


class Supply(ReferenceMixin, Base):
    """Paint Department supply categories (top level) and items (BR-PNT-2).

    An item that is also equipment links to its equipment type, so the spray
    gun is one thing in supply and in maintenance (BR-PNT-3).
    """

    __tablename__ = "supplies"

    equipment_type_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("equipment_types.id", ondelete="RESTRICT"), index=True
    )


class ContactChannel(ReferenceMixin, Base):
    """Customer contact channels (§1.3, BR-CUS-1). Not a way for customers to use
    the system (C7)."""

    __tablename__ = "contact_channels"
